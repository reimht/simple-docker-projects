package main

import (
	"bytes"
	"encoding/base64"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

func TestProtection(t *testing.T) {
	dir := t.TempDir()
	t.Setenv("DATA_DIR", dir)
	const from = "alice@example.org"
	const target = "bob@example.org"
	const blind = "blind@example.org"
	create := func(addr string) string {
		t.Helper()
		if e := certificate([]string{"create", "--email", addr}); e != nil {
			t.Fatal(e)
		}
		id := current()
		c, e := loadCert(id)
		if e != nil {
			t.Fatal(e)
		}
		if addr != from {
			p := filepath.Join(dir, "cert.cer")
			if e = os.WriteFile(p, c.Raw, 0600); e != nil {
				t.Fatal(e)
			}
			if e = admin([]string{"recipient", "import", addr, p}); e != nil {
				t.Fatal(e)
			}
		}
		return id
	}
	raw := []byte("From: alice@example.org\r\nContent-Type: text/plain\r\n\r\nhello\r\n")
	c := config{from: from, message: 1 << 20}
	msg := message{Sign: true, Encrypt: true, Bcc: []string{blind}}
	to := []string{target, blind}
	check := func(code string) {
		t.Helper()
		if _, got := c.protect(msg, raw, to); got != code {
			t.Fatalf("%s != %s", got, code)
		}
	}
	check("SMIME_DISABLED")
	c.signMode = "required"
	c.encryptMode = "required"
	msg.Sign = false
	msg.Encrypt = false
	check("SMIME_SIGNER_INVALID")
	k1, k2 := create(target), create(target)
	// Use two independent directory certificates and a legacy BCC import.
	directory := filepath.Join(certdir(), "trusted", target)
	if e := os.MkdirAll(directory, 0700); e != nil {
		t.Fatal(e)
	}
	for _, id := range []string{k1, k2} {
		leaf, err := loadCert(id)
		if err != nil {
			t.Fatal(err)
		}
		if err = os.WriteFile(filepath.Join(directory, id+".cer"), leaf.Raw, 0600); err != nil {
			t.Fatal(err)
		}
		if err = os.Remove(filepath.Join(recipientDir(target), id+".pem")); err != nil {
			t.Fatal(err)
		}
	}

	signer := create(from)
	check("SMIME_RECIPIENT_MISSING")
	k3 := create(blind)
	if e := certificate([]string{"activate", signer}); e != nil {
		t.Fatal(e)
	}
	batch, code := c.protect(msg, raw, to)
	if code != "" || len(batch) != 2 {
		t.Fatal(code)
	}
	for n, d := range batch {
		if len(d.recipients) != 1 || d.recipients[0] != to[n] || bytes.Contains(d.raw, []byte(blind)) {
			t.Fatal("bcc")
		}
		_, enc, _ := strings.Cut(string(d.raw), "\r\n\r\n")
		der, e := base64.StdEncoding.DecodeString(enc)
		if e != nil {
			t.Fatal(e)
		}
		for j, k := range []string{k1, k2, k3} {
			body, e := ssl(der, "cms", "-decrypt", "-binary", "-inform", "DER", "-recip", certPath(k), "-inkey", certPath(k))
			if (e == nil) != ((j == 2) == (n == 1)) {
				t.Fatal("wrong recipient", j, n)
			}
			if e == nil && !bytes.Contains(body, []byte("smime-type=signed-data")) {
				t.Fatal("missing inner signature")
			}
		}
	}
	if err := os.Rename(directory, filepath.Join(dir, "removed")); err != nil {
		t.Fatal(err)
	}
	check("SMIME_RECIPIENT_MISSING")
	if err := os.Rename(filepath.Join(dir, "removed"), directory); err != nil {
		t.Fatal(err)
	}
	leaf, e := loadCert(k1)
	if e != nil {
		t.Fatal(e)
	}
	if usable(leaf, blind, false) {
		t.Fatal("address mismatch")
	}
	leaf.NotAfter = time.Now().Add(-time.Hour)
	if usable(leaf, target, false) {
		t.Fatal("expired")
	}
	if e = os.WriteFile(filepath.Join(recipientDir(blind), k3+".pem"), []byte("invalid"), 0600); e != nil {
		t.Fatal(e)
	}
	check("SMIME_RECIPIENT_INVALID")
}
func TestCertificateBackup(t *testing.T) {
	dir := t.TempDir()
	t.Setenv("DATA_DIR", dir)
	path := filepath.Join(dir, "secret")
	if e := os.WriteFile(path, []byte(strings.Repeat("x", 24)), 0600); e != nil {
		t.Fatal(e)
	}
	t.Setenv("SMIME_PASSWORD_FILE", path)
	t.Setenv("MCP_AUTH_TOKEN", "")
	t.Setenv("MCP_AUTH_TOKEN_FILE", path)
	if len(secret("MCP_AUTH_TOKEN")) != 24 {
		t.Fatal("secret")
	}
	if e := certificate([]string{"create", "--email", "test@example.org"}); e != nil {
		t.Fatal(e)
	}
	id := current()
	file := filepath.Join(dir, "key.p12")
	if e := certificate([]string{"backup", file}); e != nil {
		t.Fatal(e)
	}
	t.Setenv("DATA_DIR", t.TempDir())
	if e := certificate([]string{"import", file}); e != nil || current() != id {
		t.Fatal(e)
	}
}
