package main

import (
	"crypto/x509"
	"encoding/base64"
	"encoding/json"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

func envelope(kind string, b []byte) string {
	return "Content-Type: application/pkcs7-mime; smime-type=" + kind + "\r\nContent-Transfer-Encoding: base64\r\n\r\n" + base64.StdEncoding.EncodeToString(b)
}

func TestSignaturePolicy(t *testing.T) {
	r, u := setup(t)
	must(t, certificate([]string{"create", "--email", "alice@example.org"}))
	id := current()
	cert := certPath(id)
	leaf, e := loadCert(id)
	must(t, e)
	args := []string{"cms", "-sign", "-signer", cert, "-inkey", cert, "-md", "sha256"}
	der, e := ssl([]byte(content), append(args, "-outform", "DER", "-nodetach", "-binary")...)
	must(t, e)
	opaque := envelope("signed-data", der)
	detached, e := ssl([]byte(content), args...)
	must(t, e)
	signed := strings.ReplaceAll(strings.ReplaceAll(string(detached), "\r\n", "\n"), "\n", "\r\n")
	wrap := func(s string) string {
		b, e := ssl([]byte(s), "cms", "-encrypt", "-aes256", "-binary", "-outform", "DER", cert)
		must(t, e)
		return envelope("enveloped-data", b)
	}
	check := func(raw string, want, trust string, encrypted bool) {
		t.Helper()
		m, code := r.parse("", "", []byte(prefix+raw))
		if code != "" || m.Signature != want || m.Trust != trust || !m.Signed || m.Encrypted != encrypted || m.Text != "Hallo" || len(m.Attachments) != 1 {
			t.Fatalf("%s %+v want %s %s", code, m, want, trust)
		}
	}
	check(opaque, "not_checked", "none", false)
	r.sigMode = "report"
	check(opaque, "untrusted", "none", false)
	check(signed, "untrusted", "none", false)
	r.roots = x509.NewCertPool()
	r.roots.AddCert(leaf)
	check(opaque, "valid", "system", false)
	r.roots = x509.NewCertPool()
	dir := filepath.Join(certdir(), "trusted", "alice@example.org")
	must(t, os.MkdirAll(dir, 0700))
	path := filepath.Join(dir, "client.cer")
	must(t, os.WriteFile(path, leaf.Raw, 0600))
	check(opaque, "valid", "internal", false)
	must(t, os.Remove(path))
	check(opaque, "untrusted", "none", false)
	r.signers, _ = pins("alice@example.org=" + id)
	check(signed, "valid", "internal", false)
	r.sigMode = "require"
	check(wrap(opaque), "valid", "internal", true)
	check(wrap(signed), "valid", "internal", true)
	bad := strings.Replace(signed, "Hallo", "Falsch", 1)
	r.sigMode = "report"
	if m, code := r.parse("", "", []byte(prefix+bad)); code != "" || m.Signature != "invalid" || m.Trust != "none" {
		t.Fatal(code, m)
	}
	r.sigMode = "require"
	for raw, want := range map[string]string{prefix + content: "SMIME_UNSIGNED", prefix + bad: "SMIME_INVALID", strings.Replace(prefix, "alice@", "bob@", 1) + opaque: "SMIME_SENDER_MISMATCH"} {
		if _, code := r.parse("", "", []byte(raw)); code != want {
			t.Fatalf("got %s want %s", code, want)
		}
	}
	r.remote = 0
	r.mode = "mcp"
	add(t, u, prefix+bad, time.Now())
	add(t, u, prefix+wrap(signed), time.Now())
	s := r.fetch()
	if len(s.Messages) != 1 || !s.Messages[0].Signed || len(s.Errors) != 1 || !exists(t, r, 1) {
		t.Fatal(s)
	}
	ready := r.records(func(i item) bool { return i.Stage == "ready" })
	if len(ready) != 1 || ready[0].Trust != "internal" {
		t.Fatal(ready)
	}
	for _, name := range []string{"messages", "message"} {
		w := request(r, "POST", "/mcp", rpc(name, ready[0].ID))
		if !strings.Contains(w.Body.String(), "internal") {
			t.Fatal(w.Body)
		}
	}
	r.mode = "http"
	w := request(r, "GET", "/messages/"+ready[0].ID, "")
	var v Security
	must(t, json.Unmarshal(w.Body.Bytes(), &v))
	if !v.Signed || !v.Encrypted || v.Fingerprint != id || v.Signature != "valid" {
		t.Fatal(v)
	}
}

func TestDeadlinesAcrossRestart(t *testing.T) {
	r, u := setup(t)
	add(t, u, prefix+content, time.Now())
	if !r.fetch().Success {
		t.Fatal("fetch")
	}
	old := r.records(func(i item) bool { return i.Stage == "done" })[0]
	restart := func(remote, local time.Duration) {
		c := r.config
		must(t, r.db.Close())
		c.remote = remote
		c.local = local
		var e error
		r, e = openReceiver(c)
		must(t, e)
	}
	defer func() { r.db.Close() }()
	restart(0, 0)
	add(t, u, prefix+content, time.Now())
	if !r.fetch().Success || !exists(t, r, 1) || exists(t, r, 2) {
		t.Fatal("retroactive deletion")
	}
	if _, e := os.Stat(r.folderOf(old.ID)); e != nil {
		t.Fatal(e)
	}
	restart(time.Hour, time.Hour)
	add(t, u, prefix+content, time.Now())
	if !r.fetch().Success {
		t.Fatal("fetch")
	}
	i := r.records(func(i item) bool { return i.UID == 3 })[0]
	i.RemoteDeleteAt -= 3601
	r.put(i)
	restart(-1, time.Hour)
	saved := r.get(i.ID)
	if saved.RemoteDeleteAt != 0 || saved.LocalDeleteAt != i.LocalDeleteAt {
		t.Fatal("remote cancellation changed local deadline")
	}
	if !r.run(false).Success || !exists(t, r, 3) {
		t.Fatal("never deleted original")
	}
	saved.LocalDeleteAt -= 3601
	r.put(saved)
	restart(time.Hour, -1)
	if r.get(i.ID).LocalDeleteAt != 0 {
		t.Fatal("local deadline retained")
	}
	restart(0, 0)
	if !r.run(false).Success || !exists(t, r, 3) || !exists(t, r, 1) {
		t.Fatal("cancelled deadline was reactivated")
	}
	if _, e := os.Stat(r.folderOf(i.ID)); e != nil {
		t.Fatal(e)
	}
}
