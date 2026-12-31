package main

import (
	"bytes"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

func TestRateAndSecret(t *testing.T) {
	r, _ := setup(t)
	f := filepath.Join(r.dir, "pw")
	must(t, os.WriteFile(f, []byte(r.token+"\n"), 0600))
	t.Setenv("API_TOKEN", "")
	t.Setenv("API_TOKEN_FILE", f)
	if secret("API_TOKEN") != r.token {
		t.Fatal("secret file")
	}
	r.rpm = 600
	r.burst = 1
	h := r.handler()
	for _, tc := range []struct {
		path string
		code int
	}{{"/capabilities", 200}, {"/capabilities", 429}, {"/health", 200}} {
		q := httptest.NewRequest(http.MethodGet, tc.path, nil)
		q.Header.Set("Authorization", "Bearer "+r.token)
		w := httptest.NewRecorder()
		h.ServeHTTP(w, q)
		if w.Code != tc.code || tc.code == 429 && w.Header().Get("Retry-After") == "" {
			t.Fatal(w.Code)
		}
	}
	time.Sleep(150 * time.Millisecond)
	q := httptest.NewRequest(http.MethodGet, "/status", nil)
	q.Header.Set("Authorization", "Bearer "+r.token)
	w := httptest.NewRecorder()
	h.ServeHTTP(w, q)
	if w.Code != 200 {
		t.Fatal("quota did not refill")
	}
}

func TestStorageHealth(t *testing.T) {
	r, u := setup(t)
	r.mode = "http"
	r.remote = 0
	r.minFree = 100000000
	add(t, u, prefix+content, time.Now())
	s := r.fetch()
	if s.Success || s.Errors[0].Failure.Code != "STORAGE_LIMIT" || !exists(t, r, 1) || r.status()["status"] != "degraded" {
		t.Fatal(s)
	}
	r.minFree = 0
	r.maxStorage = 1
	if r.space(mb) {
		t.Fatal("volume quota")
	}
	r.retryOne(s.Errors[0].ID)
	if !r.fetch().Success {
		t.Fatal("recovery")
	}
	v := r.status()
	if v["pending_messages"] != 1 || v["last_successful_fetch"] == nil || v["status"] != "ok" {
		t.Fatal(v)
	}
	must(t, certificate([]string{"create", "--email", "test@example.org", "--days", "2"}))
	r.warning = 30
	if r.status()["status"] != "degraded" {
		t.Fatal("expiry warning")
	}
	r.warning = 1
	i := r.records(func(i item) bool { return i.Stage == "ready" })[0]
	expires := time.Now().Add(time.Hour)
	i.Fingerprint = "test"
	r.signers = map[string]string{"test": "test@example.org"}
	i.SignerExpires = &expires
	r.put(i)
	if r.status()["status"] != "degraded" {
		t.Fatal("sender expiry")
	}
}
func TestPages(t *testing.T) {
	r, u := setup(t)
	r.mode = "http"
	for n := 0; n < 3; n++ {
		add(t, u, prefix+content, time.Now())
	}
	if !r.fetch().Success {
		t.Fatal("fetch")
	}
	path := "/messages?limit=1&offset=1&from=alice@example.org&encrypted=false&signed=false&trusted=false&has_attachments=true&since=2010-01-01"
	w := request(r, "GET", path, "")
	var rows []item
	must(t, json.Unmarshal(w.Body.Bytes(), &rows))
	if len(rows) != 1 || rows[0].UID != 2 {
		t.Fatal(rows)
	}
	if request(r, "GET", "/messages?limit=101", "").Code != 400 {
		t.Fatal("limit")
	}
	if request(r, "GET", "/messages?trusted=true", "").Body.String() != "[]\n" {
		t.Fatal("filter")
	}
	r.mode = "mcp"
	b := request(r, "POST", "/mcp", strings.Replace(rpc("messages", ""), `"id":""`, `"limit":1,"offset":1`, 1)).Body.String()
	if strings.Count(b, "alice@example.org") != 1 || !strings.Contains(b, rows[0].ID) {
		t.Fatal(b)
	}
}
func TestBackupAndRecovery(t *testing.T) {
	r, u := setup(t)
	r.mode = "http"
	must(t, certificate([]string{"create", "--email", "test@example.org"}))
	cert := current()
	add(t, u, prefix+content, time.Now())
	if !r.fetch().Success {
		t.Fatal("fetch")
	}
	id := r.records(func(i item) bool { return i.Stage == "ready" })[0].ID
	must(t, r.db.Close())
	dir := t.TempDir()
	dest := t.TempDir()
	file := filepath.Join(dir, "archive.age")
	pass := "test-only-credential"
	if backup(r.dir, file, pass, false) == nil {
		t.Fatal("pending messages missing")
	}
	must(t, backup(r.dir, file, pass, true))
	b, e := os.ReadFile(file)
	must(t, e)
	if bytes.Contains(b, []byte("PRIVATE KEY")) || bytes.Contains(b, []byte("Hallo")) {
		t.Fatal("plaintext")
	}
	if restore(dest, file, "wrong password") == nil {
		t.Fatal("wrong password")
	}
	must(t, restore(dest, file, pass))
	if restore(dest, file, pass) == nil {
		t.Fatal("overwrite")
	}
	t.Setenv("DATA_DIR", dest)
	if current() != cert {
		t.Fatal("cert")
	}
	r.config.dir = dest
	r.config.mode = "local"
	rr, e := openReceiver(r.config)
	must(t, e)
	m, e := rr.load(id, true)
	must(t, e)
	if rr.get(id).Stage != "ready" || m.Attachments[0].Data != "QUJD" {
		t.Fatal("lost data")
	}
	rr.db.Close()
	must(t, os.Remove(filepath.Join(dest, "state.db")))
	if _, e = openReceiver(r.config); e == nil {
		t.Fatal("lost state went unnoticed")
	}
}

func TestOnlyRequestedAttachment(t *testing.T) {
	r, u := setup(t)
	r.mode = "http"
	two := strings.Replace(content, "--mailpart--", "--mailpart\r\nContent-Type: application/octet-stream\r\nContent-Disposition: attachment; filename=second.txt\r\n\r\nsecond\r\n--mailpart--", 1)
	add(t, u, prefix+two, time.Now())
	s := r.fetch()
	if !s.Success || len(s.Messages) != 1 {
		t.Fatal(s)
	}
	id := s.Messages[0].ID
	m, e := r.metadata(id)
	must(t, e)
	if len(m.Attachments) != 2 {
		t.Fatal("attachments")
	}
	must(t, os.Remove(filepath.Join(r.folderOf(id), "attachments", m.Attachments[1].Name)))
	w := request(r, "GET", "/messages/"+id+"/attachments/001", "")
	if w.Code != 200 || !strings.Contains(w.Body.String(), "QUJD") {
		t.Fatal(w.Code)
	}
}

func TestUnauthenticatedRateLimit(t *testing.T) {
	r, _ := setup(t)
	r.rpm, r.burst = 1, 1
	h := r.handler()
	for _, tc := range []struct {
		path string
		want int
	}{{"/status", 401}, {"/status", 429}, {"/health", 200}} {
		q := httptest.NewRequest("GET", tc.path, nil)
		w := httptest.NewRecorder()
		h.ServeHTTP(w, q)
		if w.Code != tc.want || (w.Code == 429 && w.Header().Get("Retry-After") == "") {
			t.Fatal(tc, w.Code)
		}
	}
}
