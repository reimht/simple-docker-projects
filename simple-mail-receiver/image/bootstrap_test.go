package main

import (
	"net/http/httptest"
	"os"
	"path/filepath"
	"testing"
	"time"
)

func TestBootstrapTrust(t *testing.T) {
	t.Setenv("DATA_DIR", t.TempDir())
	t.Setenv("SMIME_TRUSTED_DIR", "")
	t.Setenv("SMIME_AUTO_CREATE_CERTIFICATE", "false")
	const addr = "a@example.org"
	if ensureIdentity(addr) != nil || current() != "" {
		t.Fatal("disabled")
	}
	t.Setenv("SMIME_AUTO_CREATE_CERTIFICATE", "true")
	t.Setenv("SMIME_CERTIFICATE_VALIDITY_DAYS", "730")
	if e := ensureIdentity(addr); e != nil {
		t.Fatal(e)
	}
	id := current()
	cert, e := loadCert(id)
	if e != nil || time.Until(cert.NotAfter) < 729*24*time.Hour || time.Until(cert.NotAfter) > 731*24*time.Hour {
		t.Fatal(e)
	}
	if ensureIdentity(addr) != nil || current() != id || ensureIdentity("wrong@example.org") == nil {
		t.Fatal("identity")
	}
	public := filepath.Join(certdir(), "public", "certificate.cer")
	for i := 0; i < 2; i++ {
		data, err := os.ReadFile(public)
		if err != nil || string(data) != string(cert.Raw) {
			t.Fatal("DER export", err)
		}
		if err = os.Remove(public); err != nil {
			t.Fatal(err)
		}
		if err = syncPublic(); err != nil {
			t.Fatal(err)
		}
	}
	r := receiver{config: config{public: true, token: "test"}}
	serve := r.handler().ServeHTTP
	for _, auth := range []string{"", "true", "false"} {
		t.Setenv("CERTIFICATE_REQUIRE_AUTH", auth)
		for _, path := range []string{"/certificate.cer", "/mcp"} {
			w := httptest.NewRecorder()
			serve(w, httptest.NewRequest("GET", path, nil))
			if auth == "false" && path == "/certificate.cer" {
				if w.Code != 200 || w.Body.String() != string(cert.Raw) {
					t.Fatal("public certificate", w.Code)
				}
			} else if w.Code != 401 {
				t.Fatal("authentication", path, w.Code)
			}
		}
	}
	dir := filepath.Join(certdir(), "trusted", addr)
	if e = os.MkdirAll(dir, 0700); e != nil {
		t.Fatal(e)
	}
	if e = os.WriteFile(filepath.Join(dir, "Phone.cer"), cert.Raw, 0600); e != nil {
		t.Fatal(e)
	}
	c := config{signers: map[string]string{}}
	if e = c.initTrusted(); e != nil {
		t.Fatal(e)
	}
	if c.signers[id] != addr {
		t.Fatal("missing")
	}
	if e = os.Rename(dir, dir+".wrong"); e != nil {
		t.Fatal(e)
	}
	if c.initTrusted() == nil {
		t.Fatal("wrong address")
	}
	if e = os.Remove(filepath.Join(certdir(), "current")); e != nil {
		t.Fatal(e)
	}
	if ensureIdentity(addr) == nil || current() != "" {
		t.Fatal("orphaned key replaced")
	}
}
