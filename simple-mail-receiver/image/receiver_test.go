package main

import (
	"bytes"
	"crypto/tls"
	"encoding/base64"
	"encoding/json"
	"encoding/pem"
	"github.com/emersion/go-imap/v2"
	"github.com/emersion/go-imap/v2/imapserver"
	"github.com/emersion/go-imap/v2/imapserver/imapmemserver"
	"net"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

func must(t *testing.T, e error) {
	t.Helper()
	if e != nil {
		t.Fatal(e)
	}
}
func setup(t *testing.T) (*receiver, *imapmemserver.User) {
	t.Helper()
	dir := t.TempDir()
	t.Setenv("DATA_DIR", dir)
	user := imapmemserver.NewUser("test", "dummy")
	must(t, user.Create("INBOX", nil))
	s := imapmemserver.New()
	s.AddUser(user)
	srv := imapserver.New(&imapserver.Options{NewSession: func(*imapserver.Conn) (imapserver.Session, *imapserver.GreetingData, error) {
		return s.NewSession(), nil, nil
	}, Caps: imap.CapSet{imap.CapIMAP4rev1: {}, imap.CapUIDPlus: {}, imap.CapIdle: {}}})
	holder := httptest.NewTLSServer(http.NotFoundHandler())
	defer holder.Close()
	ca := filepath.Join(dir, "ca.crt")
	must(t, os.WriteFile(ca, pem.EncodeToMemory(&pem.Block{Type: "CERTIFICATE", Bytes: holder.Certificate().Raw}), 0600))
	l, e := tls.Listen("tcp", "127.0.0.1:0", &tls.Config{Certificates: holder.TLS.Certificates, NextProtos: []string{"imap"}})
	must(t, e)
	_, p, _ := net.SplitHostPort(l.Addr().String())
	t.Setenv("IMAP_PORT", p)
	go srv.Serve(l)
	t.Cleanup(func() { srv.Close() })
	c := config{dir: dir, host: "127.0.0.1", ca: ca, user: "test", pass: "dummy", folder: "INBOX", mode: "local", list: "*@example.org", token: strings.Repeat("x", 32), remote: -1, local: -1, maxSize: 1 << 20, maxAttach: 512, maxParts: 4, maxCount: 50, plain: true, smime: true, original: true, tries: 1, retry: time.Hour}
	r, e := openReceiver(c)
	must(t, e)
	t.Cleanup(func() { r.db.Close() })
	return r, user
}

const prefix = "From: Alice <alice@example.org>\r\nTo: bob@example.com\r\nSubject: =?UTF-8?Q?Gr=C3=BC=C3=9Fe?=\r\nMIME-Version: 1.0\r\n"
const content = "Content-Type: multipart/mixed; boundary=mailpart\r\n\r\n--mailpart\r\nContent-Type: text/plain; charset=utf-8\r\n\r\nHallo\r\n--mailpart\r\nContent-Type: application/octet-stream\r\nContent-Disposition: attachment; filename=\"../../abc.txt\"\r\nContent-Transfer-Encoding: base64\r\n\r\nQUJD\r\n--mailpart--\r\n"

func add(t *testing.T, u *imapmemserver.User, raw string, when time.Time, flags ...imap.Flag) *imap.AppendData {
	a, e := u.Append("INBOX", strings.NewReader(raw), &imap.AppendOptions{Time: when, Flags: flags})
	must(t, e)
	return a
}
func exists(t *testing.T, r *receiver, uid uint32) bool {
	c, code := r.connect(nil)
	if code != "" {
		t.Fatal(code)
	}
	defer c.Close()
	return c.get(uid, 1<<20, true) != nil
}
func TestFilter(t *testing.T) {
	for _, x := range []struct {
		list string
		want bool
	}{{"", false}, {"*", true}, {"a@example.org", true}, {"*@EXAMPLE.org", true}, {"*@example.com", false}, {"*@org", false}} {
		if allowed("a@example.org", x.list) != x.want {
			t.Fatal(x)
		}
	}
	if allowed("a@example.org.evil", "*@example.org") || sender([]byte("From: a@example.org\r\nFrom: b@example.org\r\n\r\n")) != "" {
		t.Fatal("spoof")
	}
}
func TestLocal(t *testing.T) {
	r, u := setup(t)
	r.date = time.Now().Add(-time.Hour)
	r.db.Close()
	reopened, err := openReceiver(r.config)
	must(t, err)
	r = reopened
	defer r.db.Close()
	add(t, u, strings.Replace(prefix, "example.org", "example.com", 1)+content, time.Now())
	add(t, u, prefix+content, time.Now().Add(-48*time.Hour))
	a := add(t, u, prefix+content, time.Now(), imap.FlagSeen)
	s := r.fetch()
	if !s.Success {
		t.Fatalf("%+v %+v", s, s.Errors[0].Failure)
	}
	done := r.records(func(i item) bool { return i.Stage == "done" })
	if len(done) != 1 || done[0].UID != uint32(a.UID) {
		t.Fatal(done)
	}
	m, e := r.load(done[0].ID, true)
	must(t, e)
	if m.Text != "Hallo" || m.Subject != "Grüße" || len(m.Attachments) != 1 || m.Attachments[0].Data != "QUJD" || strings.Contains(m.Attachments[0].Name, "/") {
		t.Fatal(m)
	}
	if !exists(t, r, 1) || !exists(t, r, 3) {
		t.Fatal("deleted")
	}
	r.db.Close()
	again, e := openReceiver(r.config)
	must(t, e)
	defer again.db.Close()
	if s = again.fetch(); !s.Success || s.Processed != 0 {
		t.Fatal(s)
	}
}
func TestImmediate(t *testing.T) {
	r, u := setup(t)
	r.remote = 0
	r.read = true
	add(t, u, prefix+content, time.Now(), imap.FlagDeleted)
	add(t, u, prefix+content, time.Now())
	if s := r.fetch(); !s.Success || exists(t, r, 2) || !exists(t, r, 1) {
		t.Fatal(s)
	}
}
func TestDelayed(t *testing.T) {
	r, u := setup(t)
	r.remote = time.Hour
	r.local = time.Hour
	add(t, u, prefix+content, time.Now())
	s := r.fetch()
	if !s.Success || !exists(t, r, 1) {
		t.Fatal(s)
	}
	i := r.records(func(i item) bool { return i.Stage == "done" })[0]
	i.LocalDeleteAt -= 3601
	i.RemoteDeleteAt -= 3601
	r.put(i)
	if s = r.run(false); !s.Success || exists(t, r, 1) {
		t.Fatal(s)
	}
	if _, e := os.Stat(r.folderOf(i.ID)); !os.IsNotExist(e) {
		t.Fatal("still present")
	}
}
func TestSMIME(t *testing.T) {
	r, _ := setup(t)
	must(t, certificate([]string{"create", "--email", "receiver@example.org", "--days", "365"}))
	first := current()
	enc, e := ssl([]byte(content), "cms", "-encrypt", "-aes256", "-binary", "-outform", "DER", certPath(first))
	must(t, e)
	raw := []byte(prefix + "Content-Type: application/pkcs7-mime; smime-type=enveloped-data\r\nContent-Transfer-Encoding: base64\r\n\r\n" + base64.StdEncoding.EncodeToString(enc))
	password := r.dir + "/secret"
	must(t, os.WriteFile(password, []byte(strings.Repeat("z", 25)), 0600))
	t.Setenv("SMIME_PASSWORD_FILE", password)
	must(t, certificate([]string{"backup", r.dir + "/backup.pfx"}))
	must(t, os.Remove(certPath(first)))
	if _, code := r.parse("", "", raw); code != "SMIME_NO_KEY" {
		t.Fatal(code)
	}
	must(t, certificate([]string{"create", "--email", "receiver@example.org", "--days", "365"}))
	if _, code := r.parse("", "", raw); code != "SMIME_DECRYPTION_FAILED" {
		t.Fatal(code)
	}
	second := current()
	must(t, certificate([]string{"import", r.dir + "/backup.pfx"}))
	must(t, certificate([]string{"activate", second}))
	m, code := r.parse("", "", raw)
	if code != "" || !m.Encrypted || m.Text != "Hallo" || len(m.Attachments) != 1 {
		t.Fatal(code, m)
	}
	r.public = true
	res := request(r, "GET", "/certificate.cer", "")
	c, _ := loadCert(second)
	if !bytes.Equal(res.Body.Bytes(), c.Raw) {
		t.Fatal("certificate")
	}
	res = request(r, "POST", "/mcp", rpc("certificate", ""))
	if strings.Contains(res.Body.String(), second) || strings.Contains(res.Body.String(), base64.StdEncoding.EncodeToString(c.Raw)) || r.ops(true)["certificate"] != "" {
		t.Fatal("public cert")
	}
}
func request(r *receiver, method, url, body string) *httptest.ResponseRecorder {
	q := httptest.NewRequest(method, url, strings.NewReader(body))
	q.Header.Set("Authorization", "Bearer "+r.token)
	q.Header.Set("Content-Type", "application/json")
	w := httptest.NewRecorder()
	r.handler().ServeHTTP(w, q)
	return w
}
func rpc(name, id string) string {
	data, _ := json.Marshal(obj{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": obj{"name": name, "arguments": obj{"id": id}}})
	return string(data)
}
func TestPull(t *testing.T) {
	for _, mode := range []string{"http", "mcp"} {
		t.Run(mode, func(t *testing.T) {
			r, u := setup(t)
			r.mode = mode
			r.remote = 0
			add(t, u, prefix+content, time.Now())
			if s := r.fetch(); !s.Success {
				t.Fatal(s)
			}
			id := r.records(func(i item) bool { return i.Stage == "ready" })[0].ID
			if !exists(t, r, 1) {
				t.Fatal("premature deletion")
			}
			if mode == "http" {
				w := request(r, "GET", "/messages/"+id+"/attachments/001", "")
				if !strings.Contains(w.Body.String(), "QUJD") {
					t.Fatal(w.Body)
				}
				if request(r, "POST", "/messages/"+id+"/ack", "").Code != 200 {
					t.Fatal("ack")
				}
			} else {
				if request(r, "GET", "/messages", "").Code != 404 {
					t.Fatal("unexpected access")
				}
				if !strings.Contains(request(r, "POST", "/mcp", rpc("message", id)).Body.String(), "Hallo") {
					t.Fatal("message")
				}
				if request(r, "POST", "/mcp", rpc("ack", id)).Code != 200 {
					t.Fatal("ack")
				}
			}
			if s := r.run(false); !s.Success || exists(t, r, 1) {
				t.Fatal(s)
			}
		})
	}
}
func TestWebhook(t *testing.T) {
	r, u := setup(t)
	r.remote = 0
	r.mode = "webhook"
	key := ""
	calls := 0
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, q *http.Request) {
		calls++
		k := q.Header.Get("Idempotency-Key")
		if k == "" || key != "" && k != key {
			t.Error("idempotency")
		}
		key = k
		var m message
		json.NewDecoder(q.Body).Decode(&m)
		if m.Text != "Hallo" || m.Attachments[0].Data != "QUJD" {
			t.Error("payload")
		}
		if calls == 1 {
			w.WriteHeader(503)
		}
	}))
	defer server.Close()
	r.webhook = server.URL
	add(t, u, prefix+content, time.Now())
	s := r.fetch()
	if s.Success || !exists(t, r, 1) || s.Errors[0].Failure.Code != "WEBHOOK_REJECTED" {
		t.Fatal(s)
	}
	if !r.retryOne(s.Errors[0].ID) {
		t.Fatal("retry")
	}
	if s = r.fetch(); !s.Success || exists(t, r, 1) || calls != 2 {
		t.Fatal(s)
	}
}
func TestLimit(t *testing.T) {
	r, u := setup(t)
	r.maxAttach = 2
	r.remote = 0
	r.tries = 0
	add(t, u, prefix+content, time.Now())
	s := r.fetch()
	if s.Success || s.Errors[0].Failure.Code != "ATTACHMENT_TOO_LARGE" || !exists(t, r, 1) || r.fetch().Processed != 0 {
		t.Fatal(s)
	}
}
func TestCredentials(t *testing.T) {
	r, _ := setup(t)
	r.pass = "wrong"
	if s := r.fetch(); s.Success || s.Errors[0].Failure.Code != "IMAP_AUTH_FAILED" {
		t.Fatal(s)
	}
	for _, url := range []string{"/messages", "/status", "/certificate.cer", "/mcp"} {
		w := httptest.NewRecorder()
		r.handler().ServeHTTP(w, httptest.NewRequest("GET", url, nil))
		if w.Code != 401 {
			t.Fatal(url)
		}
	}
}

func TestIDLE(t *testing.T) {
	r, u := setup(t)
	events := make(chan struct{}, 1)
	c, code := r.connect(events)
	if code != "" {
		t.Fatal(code)
	}
	defer c.Close()
	select {
	case <-events:
	default:
	}
	cmd, e := c.Idle()
	must(t, e)
	defer cmd.Close()
	// The in-memory server sends the IDLE greeting before its event
	// channel is registered. Simulate a burst rather than relying on timing.
	for n := 1; n <= 10; n++ {
		add(t, u, prefix+content, time.Now())
		select {
		case <-events:
			if s := r.fetch(); !s.Success || s.Processed != n {
				t.Fatal(s)
			}
			if s := r.fetch(); s.Processed != 0 {
				t.Fatal("duplicate after IDLE")
			}
			return
		case <-time.After(100 * time.Millisecond):
		}
	}
	t.Fatal("no IDLE event")
}
func TestNotification(t *testing.T) {
	r, u := setup(t)
	r.mode = "webhook"
	r.notify = true
	r.remote = 0
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, q *http.Request) {
		var data map[string]any
		json.NewDecoder(q.Body).Decode(&data)
		if data["signature"] != "unsigned" || data["event"] != "mail.received" {
			t.Error("unexpected notification")
		}
		w.WriteHeader(204)
	}))
	defer server.Close()
	r.webhook = server.URL
	add(t, u, prefix+content, time.Now())
	s := r.fetch()
	if !s.Success || !exists(t, r, 1) {
		t.Fatal(s)
	}
	id := r.records(func(i item) bool { return i.Stage == "ready" })[0].ID
	if request(r, "GET", "/messages/"+id, "").Code != 200 {
		t.Fatal("pull")
	}
}
func TestLimitsAndPolicies(t *testing.T) {
	r, _ := setup(t)
	r.plain = false
	if _, code := r.parse("", "", []byte(prefix+content)); code != "UNENCRYPTED" {
		t.Fatal(code)
	}
	r.plain = true
	r.maxParts = 0
	if _, code := r.parse("", "", []byte(prefix+content)); code != "ATTACHMENT_LIMIT_EXCEEDED" {
		t.Fatal(code)
	}
	if request(r, "GET", "/certificate.cer", "").Code != 404 {
		t.Fatal("unexpected cert")
	}
	if request(r, "GET", "/messages", "").Code != 404 {
		t.Fatal("unexpected pull")
	}
}
func TestErrorNotice(t *testing.T) {
	r, u := setup(t)
	r.maxAttach = 1
	r.tries = 0
	calls := 0
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, q *http.Request) {
		calls++
		var v json.RawMessage
		json.NewDecoder(q.Body).Decode(&v)
		if !bytes.Contains(v, []byte("admin@example.invalid")) || bytes.Contains(v, []byte("alice@")) || bytes.Contains(v, []byte("Hallo")) {
			t.Error("notice data")
		}
		json.NewEncoder(w).Encode(obj{"result": obj{"isError": false}})
	}))
	defer server.Close()
	r.mailURL = server.URL
	r.admin = "admin@example.invalid"
	add(t, u, prefix+content, time.Now())
	r.fetch()
	s := r.fetch()
	if calls != 1 || s.Errors[0].Failure.Notification != "accepted" {
		t.Fatal(calls, s)
	}
}
func TestTLS(t *testing.T) {
	r, _ := setup(t)
	r.ca = ""
	if s := r.fetch(); s.Success || s.Errors[0].Failure.Code != "IMAP_TLS_FAILED" {
		t.Fatal(s)
	}
}
func TestChangedAllowlist(t *testing.T) {
	r, u := setup(t)
	add(t, u, strings.Replace(prefix, "example.org", "example.net", 1)+content, time.Now())
	if !r.fetch().Success {
		t.Fatal("fetch")
	}
	r.db.Close()
	r.config.list = "*"
	fresh, e := openReceiver(r.config)
	must(t, e)
	defer fresh.db.Close()
	if s := fresh.fetch(); s.Processed != 1 || !s.Success {
		t.Fatal(s)
	}
}
func TestAutomaticRetryLimit(t *testing.T) {
	r, u := setup(t)
	r.maxAttach = 1
	r.retry = 0
	add(t, u, prefix+content, time.Now())
	if r.fetch().Success || r.fetch().Success {
		t.Fatal("errors lost")
	}
	s := r.fetch()
	if s.Processed != 0 || s.Errors[0].Failure.Attempts != 2 {
		t.Fatal("retry cap")
	}
	r.maxAttach = 100
	if !r.retryOne(s.Errors[0].ID) || !r.fetch().Success {
		t.Fatal("manual retry")
	}
}
func TestEmptyAllowlistAndBusy(t *testing.T) {
	r, u := setup(t)
	r.list = ""
	add(t, u, prefix+content, time.Now())
	if s := r.fetch(); s.Processed != 0 || !s.Success {
		t.Fatal("empty list")
	}
	r.lock.Lock()
	defer r.lock.Unlock()
	if request(r, "POST", "/fetch", "").Code != 409 {
		t.Fatal("locking")
	}
}
