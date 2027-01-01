package main

import (
	"encoding/json"
	"errors"
	"fmt"
	bolt "go.etcd.io/bbolt"
	"io/fs"
	"os"
	"path/filepath"
	"strings"
	"time"
)

const mb = 1 << 20

var noSpace = errors.New("STORAGE_LIMIT")

func secret(key string) string {
	v := os.Getenv(key)
	if path := os.Getenv(key + "_FILE"); path != "" {
		check(v == "", key+" und "+key+"_FILE schließen sich aus")
		b, e := os.ReadFile(path)
		check(e == nil && len(b) > 0 && len(b) <= 16384, key+"_FILE")
		v = strings.TrimRight(string(b), "\r\n")
	}
	return v
}

func (r *receiver) disk() (free, used int64, err error) {
	if free, err = freeDisk(r.dir); err != nil {
		return
	}
	err = filepath.WalkDir(r.dir, func(path string, d fs.DirEntry, e error) error {
		if os.IsNotExist(e) {
			return nil
		}
		if e != nil {
			return e
		}
		if d.Type().IsRegular() {
			info, e := d.Info()
			if os.IsNotExist(e) {
				return nil
			}
			if e != nil {
				return e
			}
			used += info.Size()
		}
		return nil
	})
	return
}
func (c config) full(free, used, need int64) bool {
	return free-need < int64(c.minFree)*mb || c.maxStorage > 0 && used+need >= int64(c.maxStorage)*mb
}
func (r *receiver) space(need int64) bool {
	free, used, e := r.disk()
	return e == nil && !r.full(free, used, need)
}

func (r *receiver) status() obj {
	trust := r.config
	trustErr := trust.initTrusted()
	failed, pending, msgFailures := 0, 0, 0
	var last any
	expires := map[string]time.Time{}
	r.db.View(func(tx *bolt.Tx) error {
		return tx.Bucket([]byte("mail")).ForEach(func(k, b []byte) error {
			if k[0] == '_' {
				return nil
			}
			var i item
			if json.Unmarshal(b, &i) != nil {
				return nil
			}
			if i.ID == "imap" && i.LastFetch > 0 {
				last = time.Unix(i.LastFetch, 0).UTC()
			}
			if i.Failure != nil {
				failed++
				if i.UID != 0 {
					msgFailures++
				}
			}
			if i.Stage == "ready" {
				pending++
			}
			if i.Security != nil && i.SignerExpires != nil && trust.signers[i.Fingerprint] != "" {
				expires[i.Fingerprint] = *i.SignerExpires
			}
			return nil
		})
	})
	free, used, e := r.disk()
	state := "ok"
	if e != nil || r.full(free, used, 0) || failed > 0 {
		state = "degraded"
	}
	v := obj{"signature_mode": r.sigMode, "mode": r.mode, "errors": failed, "pending": pending, "pending_messages": pending, "idle_configured": r.idle, "interval_minutes": int(r.interval.Minutes()), "imap_connected": r.connections.Load() > 0, "last_successful_fetch": last, "disk_free_mb": free / mb, "storage_used_mb": used / mb, "storage_blocked": e != nil || r.full(free, used, 0), "certificate_expires_in_days": nil}
	v["failed_messages"] = msgFailures
	warnings := []string{}
	if c, err := loadCert(current()); err == nil {
		v["certificate_expires"] = c.NotAfter.UTC()
		v["expires_within_30_days"] = time.Until(c.NotAfter) < 30*24*time.Hour
		v["certificate_expires_in_days"] = int(time.Until(c.NotAfter).Hours() / 24)
		if time.Until(c.NotAfter) <= time.Duration(r.warning)*24*time.Hour {
			warnings = append(warnings, "receiver")
		}
	} else if !r.plain || r.public {
		warnings = append(warnings, "receiver_missing")
	}
	if trustErr != nil {
		warnings = append(warnings, "trusted_directory_invalid")
	}
	for id, t := range trust.trustedExpiry {
		expires[id] = t
	}
	for id, t := range expires {
		if time.Until(t) <= time.Duration(r.warning)*24*time.Hour {
			warnings = append(warnings, id)
		}
	}
	if len(warnings) > 0 {
		state = "degraded"
	}
	v["certificate_warnings"] = warnings
	v["signer_expirations"] = expires
	v["status"] = state
	return v
}

type filters struct {
	Limit       *int   `json:"limit"`
	Offset      int    `json:"offset"`
	From        string `json:"from"`
	Since       string `json:"since"`
	Until       string `json:"until"`
	Encrypted   *bool  `json:"encrypted"`
	Signed      *bool  `json:"signed"`
	Trusted     *bool  `json:"trusted"`
	Attachments *bool  `json:"has_attachments"`
}

func (r *receiver) listPage(f filters) (any, int) {
	limit := 20
	if f.Limit != nil {
		limit = *f.Limit
	}
	bad := obj{"error": "INVALID_FILTER", "hint": "limit 1–100, offset >= 0, from als Adresse, since/until YYYY-MM-DD UTC inklusiv"}
	if limit < 1 || limit > 100 || f.Offset < 0 || f.From != "" && !valid(f.From) {
		return bad, 400
	}
	for _, d := range []string{f.Since, f.Until} {
		if _, e := time.Parse(time.DateOnly, d); d != "" && e != nil {
			return bad, 400
		}
	}
	if f.Until != "" && f.Until < f.Since {
		return bad, 400
	}
	rows := []item{}
	err := r.db.View(func(tx *bolt.Tx) error {
		cur := tx.Bucket([]byte("mail")).Cursor()
		for k, b := cur.First(); k != nil && len(rows) < limit; k, b = cur.Next() {
			if k[0] == '_' {
				continue
			}
			var i item
			if e := json.Unmarshal(b, &i); e != nil {
				return e
			}
			if i.Stage != "ready" {
				continue
			}
			if i.From == "" {
				m, e := r.metadata(i.ID)
				if e != nil {
					return e
				}
				i.describe(&m)
			}
			date := strings.SplitN(i.Received, "T", 2)[0]
			if f.From != "" && !strings.EqualFold(i.From, f.From) || date < f.Since || f.Until != "" && date > f.Until || f.Attachments != nil && *f.Attachments != i.HasAttachments {
				continue
			}
			if f.Encrypted != nil && *f.Encrypted != i.Encrypted || f.Signed != nil && *f.Signed != i.Signed || f.Trusted != nil && *f.Trusted != (i.Signature == "valid") {
				continue
			}
			if f.Offset > 0 {
				f.Offset--
				continue
			}
			rows = append(rows, i)
		}
		return nil
	})
	if err != nil {
		return obj{"error": "STORAGE_READ_FAILED"}, 500
	}
	return rows, 200
}
func (i *item) describe(m *message) {
	i.From = m.From
	i.Received = m.Received
	i.HasAttachments = len(m.Attachments) > 0
	i.Security = &m.Security
}
func (r *receiver) metadata(id string) (message, error) {
	var m message
	b, e := os.ReadFile(filepath.Join(r.folderOf(id), "metadata.json"))
	if e == nil {
		e = json.Unmarshal(b, &m)
	}
	return m, e
}
func (r *receiver) guardState() error {
	path := filepath.Join(r.dir, "state.db")
	if s, e := os.Stat(path); e == nil && s.Size() > 0 {
		return nil
	}

	_, flag := os.Stat(filepath.Join(r.dir, ".initialized"))
	if !os.IsNotExist(flag) || !emptyDirectory(filepath.Join(r.dir, "messages")) {
		return fmt.Errorf("state.db fehlt oder ist leer. Sicherung in ein neues Verzeichnis wiederherstellen")
	}
	return nil
}

// Missing, unreadable and non-directory paths must fail closed.
func emptyDirectory(path string) bool {
	path = filepath.Clean(path)
	return filepath.WalkDir(path, func(p string, d fs.DirEntry, e error) error {
		if e != nil {
			return e
		}
		if p != path || !d.IsDir() {
			return errors.New("kein leeres Verzeichnis")
		}
		return nil
	}) == nil
}
