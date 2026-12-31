package main

import (
	"crypto/tls"
	"errors"
	"github.com/emersion/go-imap/v2"
	"github.com/emersion/go-imap/v2/imapclient"
	"net"
	"os"
	"path/filepath"
	"sync"
	"time"
)

type mailbox struct {
	*imapclient.Client
	validity uint32
	closed   func()
	once     sync.Once
}

func (m *mailbox) Close() error { m.once.Do(m.closed); return m.Client.Close() }
func (r *receiver) connect(events chan struct{}) (*mailbox, string) {
	cfg, e := r.tlsConfig()
	if e != nil {
		return nil, "IMAP_TLS_FAILED"
	}
	opts := &imapclient.Options{TLSConfig: cfg, Dialer: &net.Dialer{Timeout: 20 * time.Second}}
	if events != nil {
		opts.UnilateralDataHandler = &imapclient.UnilateralDataHandler{Mailbox: func(m *imapclient.UnilateralDataMailbox) {
			if m.NumMessages != nil {
				select {
				case events <- struct{}{}:
				default:
				}
			}
		}}
	}
	c, e := imapclient.DialTLS(net.JoinHostPort(r.host, env("IMAP_PORT", "993")), opts)
	if e != nil {
		var cert *tls.CertificateVerificationError
		if errors.As(e, &cert) {
			return nil, "IMAP_TLS_FAILED"
		}
		return nil, "IMAP_CONNECTION_FAILED"
	}
	if e = c.Login(r.user, r.pass).Wait(); e != nil {
		c.Close()
		return nil, "IMAP_AUTH_FAILED"
	}
	writable := events == nil && (r.read || r.remote >= 0 || len(r.records(func(i item) bool { return i.Stage == "done" && !i.Deleted && due(i.RemoteDeleteAt) })) > 0)
	box, e := c.Select(r.folder, &imap.SelectOptions{ReadOnly: !writable}).Wait()
	if e != nil || box.UIDValidity == 0 {
		c.Close()
		return nil, "IMAP_FOLDER_FAILED"
	}
	r.connections.Add(1)
	return &mailbox{Client: c, validity: box.UIDValidity, closed: func() { r.connections.Add(-1) }}, ""
}
func (m *mailbox) mark(uid uint32, del bool) bool {
	set := imap.UIDSetNum(imap.UID(uid))
	flag := imap.FlagSeen
	if del {
		if !m.Caps().Has(imap.CapUIDPlus) {
			return false
		}
		flag = imap.FlagDeleted
	}
	if e := m.Store(set, &imap.StoreFlags{Op: imap.StoreFlagsAdd, Silent: true, Flags: []imap.Flag{flag}}, nil).Close(); e != nil {
		return false
	}
	return !del || m.UIDExpunge(set).Close() == nil
}
func (m *mailbox) get(uid uint32, limit int, head bool) *imapclient.FetchMessageBuffer {
	sect := &imap.FetchItemBodySection{Peek: true}
	if head {
		sect.Specifier = imap.PartSpecifierHeader
		sect.HeaderFields = []string{"From"}
		sect.Partial = &imap.SectionPartial{Size: 65536}
	} else {
		sect.Partial = &imap.SectionPartial{Size: int64(limit) + 1}
	}
	items, e := m.Fetch(imap.UIDSetNum(imap.UID(uid)), &imap.FetchOptions{UID: true, RFC822Size: true, InternalDate: true, BodySection: []*imap.FetchItemBodySection{sect}}).Collect()
	if e == nil {
		for _, v := range items {
			if uint32(v.UID) == uid && len(v.BodySection) == 1 {
				return v
			}
		}
	}
	return nil
}
func (r *receiver) process(c *mailbox, i *item) string {
	if i.Stage == "done" {
		return r.maintenance(i, c)
	}
	if c.validity != i.Validity {
		return "UIDVALIDITY_CHANGED"
	}
	if i.Stage == "new" || i.Stage == "stored" {
		h := c.get(i.UID, r.maxSize, true)
		if h == nil || h.InternalDate.IsZero() {
			return "IMAP_FETCH_FAILED"
		}
		from := sender(h.BodySection[0].Bytes)
		if !allowed(from, r.list) || h.InternalDate.Before(r.date) {
			i.Stage = "ignored"
			i.Failure = nil
			r.put(*i)
			return ""
		}
		if h.RFC822Size > int64(r.maxSize) {
			return "MESSAGE_TOO_LARGE"
		}
		if _, e := os.Stat(filepath.Join(r.folderOf(i.ID), "metadata.json")); os.IsNotExist(e) {
			if !r.space(h.RFC822Size) {
				return "STORAGE_LIMIT"
			}
			full := c.get(i.UID, r.maxSize, false)
			if full == nil {
				return "IMAP_FETCH_FAILED"
			}
			raw := full.BodySection[0].Bytes
			if len(raw) > r.maxSize {
				return "MESSAGE_TOO_LARGE"
			}
			if int64(len(raw)) != h.RFC822Size || sender(raw) != from {
				return "IMAP_FETCH_FAILED"
			}
			msg, code := r.parse(i.ID, h.InternalDate.UTC().Format(time.RFC3339), raw)
			if code != "" {
				return code
			}
			i.describe(msg)
			if e := r.save(msg, raw); e != nil {
				if errors.Is(e, noSpace) {
					return "STORAGE_LIMIT"
				}
				return "STORAGE_WRITE_FAILED"
			}
		} else if e != nil {
			return "STORAGE_WRITE_FAILED"
		} else {
			m, e := r.load(i.ID, true)
			if e != nil || m.ID != i.ID || m.From != from || m.Received != h.InternalDate.UTC().Format(time.RFC3339) || syncDir(filepath.Dir(r.folderOf(i.ID))) != nil {
				return "STORAGE_WRITE_FAILED"
			}
			i.describe(&m)
			if r.sigMode == "require" && m.Signature != "valid" {
				return "SMIME_UNTRUSTED"
			}
		}
		if i.Stage == "new" {
			i.Failure = nil
		}
		i.Stage = "stored"
		r.put(*i)
	}
	if i.Stage == "stored" {
		if r.mode == "webhook" {
			if code := r.sendWebhook(i.ID); code != "" {
				return code
			}
		}
		if r.mode == "http" || r.mode == "mcp" || r.mode == "webhook" && r.notify {
			i.Stage = "ready"
			i.Failure = nil
			r.put(*i)
			return ""
		}
		r.delivered(i)
		return r.maintenance(i, c)
	}
	return ""
}

type report struct {
	Messages  []item `json:"messages,omitempty"`
	Success   bool   `json:"success"`
	Processed int    `json:"processed"`
	More      bool   `json:"more"`
	Errors    []item `json:"errors"`
}

func (r *receiver) fetch() report { return r.run(true) }
func retryDue(i item) bool {
	return i.Failure == nil || i.Failure.Next > 0 && i.Failure.Next <= time.Now().Unix()
}
func (r *receiver) pending(i item) bool {
	return i.Stage == "done" && (!i.Removed && due(i.LocalDeleteAt) || !i.Deleted && (r.read && !i.Read || due(i.RemoteDeleteAt)))
}
func (r *receiver) run(scan bool) (out report) {
	if !r.lock.TryLock() {
		return report{Errors: []item{{Failure: issue("BUSY")}}}
	}
	defer r.lock.Unlock()
	defer func() { out.Errors = r.errors(); out.Success = len(out.Errors) == 0 }()
	global := r.get("imap")
	global.ID = "imap"
	c, code := r.connect(nil)
	if code != "" {
		r.fail(&global, code)
		return
	}
	defer c.Close()
	for _, i := range r.records(func(i item) bool { return r.pending(i) && retryDue(i) }) {
		if code = r.maintenance(&i, c); code != "" {
			r.fail(&i, code)
		}
	}
	if !scan {
		if global.Failure != nil && global.Failure.Code != "IMAP_SEARCH_FAILED" {
			r.put(item{ID: "imap", LastFetch: global.LastFetch})
		}
		return
	}
	// Skip the rest of the mailbox entirely when the allowlist is empty.
	if r.list == "" {
		r.put(item{ID: "imap", LastFetch: global.LastFetch})
		return
	}
	criteria := &imap.SearchCriteria{NotFlag: []imap.Flag{imap.FlagDeleted}}
	if !r.date.IsZero() {
		criteria.Since = r.date.AddDate(0, 0, -1)
	}
	result, e := c.UIDSearch(criteria, nil).Wait()
	if e != nil {
		r.fail(&global, "IMAP_SEARCH_FAILED")
		return
	}
	r.put(item{ID: "imap", LastFetch: global.LastFetch})
	defer func() {
		if len(r.errors()) == 0 {
			r.put(item{ID: "imap", LastFetch: time.Now().Unix()})
		}
	}()
	for _, uid := range result.AllUIDs() {
		id := mid(c.validity, uint32(uid))
		i := r.get(id)
		if i.Stage == "done" || i.Stage == "ready" || i.Stage == "ignored" || !retryDue(i) {
			continue
		}
		if out.Processed >= r.maxCount {
			out.More = true
			break
		}
		if i.ID == "" {
			i = item{ID: id, UID: uint32(uid), Validity: c.validity, Stage: "new"}
		}
		code = r.process(c, &i)
		if code != "" {
			r.fail(&i, code)
			if code == "STORAGE_LIMIT" {
				break
			}
		}
		if i.Security != nil {
			out.Messages = append(out.Messages, i)
		}
		out.Processed++
	}
	return
}
func (r *receiver) watch() {
	reconnect := false
	for {
		events := make(chan struct{}, 1)
		c, code := r.connect(events)
		if c != nil {
			// Discard the SELECT snapshot. Only subsequent EXISTS events trigger retrieval.
			select {
			case <-events:
			default:
			}
			if c.Caps().Has(imap.CapIdle) {
				for {
					cmd, e := c.Idle()
					if e != nil {
						break
					}
					if reconnect {
						r.trigger()
						reconnect = false
					}
					r.put(item{ID: "idle"})
					select {
					case <-c.Closed():
					case <-events:
						r.trigger()
					case <-time.After(r.renew):
					}
					if cmd.Close() != nil || cmd.Wait() != nil {
						break
					}
				}
			}
			c.Close()
			code = "IMAP_IDLE_FAILED"
		}
		i := r.get("idle")
		i.ID = "idle"
		r.fail(&i, code)
		reconnect = true
		time.Sleep(time.Minute)
	}
}
func (r *receiver) background() {
	if r.idle {
		go r.watch()
	}
	if r.start {
		r.trigger()
	}
	var interval <-chan time.Time
	if r.interval > 0 {
		interval = time.Tick(r.interval)
	}
	timer := time.NewTicker(30 * time.Second)
	defer timer.Stop()
	for {
		select {
		case <-r.wake:
			s := r.fetch()
			if s.More {
				r.trigger()
			} else if len(s.Errors) > 0 && s.Errors[0].Failure.Code == "BUSY" {
				time.Sleep(time.Second)
				r.trigger()
			}
		case <-interval:
			r.trigger()
		case <-r.cleanup:
			r.run(false)
		case <-timer.C:
			for _, i := range r.records(func(i item) bool { return i.ID != "idle" && retryDue(i) && (i.Failure != nil || r.pending(i)) }) {
				if i.Stage == "done" {
					r.run(false)
				} else {
					r.trigger()
				}
				break
			}
		}
	}
}
