package main

import (
	"crypto/x509"
	"encoding/hex"
	"encoding/pem"
	"os"
	"path/filepath"
	"strings"
	"time"
)

type Security struct {
	SignerExpires *time.Time `json:"signer_expires,omitempty"`
	Encrypted     bool       `json:"encrypted"`
	Signed        bool       `json:"signed"`
	Signature     string     `json:"signature"`
	Trust         string     `json:"signature_trust"`
	Fingerprint   string     `json:"signer_sha256,omitempty"`
}

func pins(raw string) (map[string]string, bool) {
	p := map[string]string{}
	if raw == "" {
		return p, true
	}
	for _, entry := range strings.Split(raw, ",") {
		a, f, _ := strings.Cut(strings.ToLower(strings.TrimSpace(entry)), "=")
		b, e := hex.DecodeString(f)
		if !valid(a) || e != nil || len(b) != 32 || p[f] != "" {
			return nil, false
		}
		p[f] = a
	}
	return p, true
}

func (c config) classify(m *message, signer, chain []byte) {
	m.Signature = "invalid"
	b, rest := pem.Decode(signer)
	if b == nil || strings.TrimSpace(string(rest)) != "" {
		return
	}
	leaf, e := x509.ParseCertificate(b.Bytes)
	if e != nil {
		return
	}
	m.Fingerprint = certID(leaf)
	m.SignerExpires = &leaf.NotAfter
	m.Signature = "sender_mismatch"
	matched := false
	for _, a := range leaf.EmailAddresses {
		if strings.EqualFold(a, m.From) {
			matched = true
		}
	}
	if !matched {
		return
	}
	m.Signature = "untrusted"
	if leaf.KeyUsage != 0 && leaf.KeyUsage&(x509.KeyUsageDigitalSignature|x509.KeyUsageContentCommitment) == 0 {
		return
	}
	opts := x509.VerifyOptions{KeyUsages: []x509.ExtKeyUsage{x509.ExtKeyUsageEmailProtection}, Intermediates: x509.NewCertPool(), Roots: c.roots}
	opts.Intermediates.AppendCertsFromPEM(chain)
	if _, e = leaf.Verify(opts); e == nil {
		m.Signature = "valid"
		m.Trust = "system"
		return
	}
	if c.initTrusted() != nil || !strings.EqualFold(c.signers[m.Fingerprint], m.From) || m.From == "" {
		return
	}
	opts.Roots = x509.NewCertPool()
	opts.Roots.AddCert(leaf)
	if _, e = leaf.Verify(opts); e == nil {
		m.Signature = "valid"
		m.Trust = "internal"
	}
}

// Only the content emitted by CMS verification is parsed as the signed message.
func (c config) verify(m *message, input []byte, detached bool) ([]byte, string) {
	m.Signed = true
	m.Signature = "not_checked"
	args := []string{"cms", "-verify", "-noverify", "-inform", "DER"}
	if detached {
		args[4] = "SMIME"
	} else {
		args = append(args, "-binary")
	}
	if c.sigMode == "require" || c.sigMode == "report" {
		dir, e := os.MkdirTemp("", "verify-")
		if e != nil {
			return nil, "SMIME_VERIFY_FAILED"
		}
		defer os.RemoveAll(dir)
		signer, chain := filepath.Join(dir, "signer"), filepath.Join(dir, "chain")
		out, e := ssl(input, append(args, "-signer", signer, "-certsout", chain, "-verify_retcode")...)
		if e == nil {
			s, err := os.ReadFile(signer)
			if err != nil {
				return nil, "SMIME_VERIFY_FAILED"
			}
			certs, _ := os.ReadFile(chain)
			c.classify(m, s, certs)
			if c.sigMode == "require" && m.Signature != "valid" {
				return nil, "SMIME_" + strings.ToUpper(m.Signature)
			}
			return out, ""
		}
		m.Signature = "invalid"
		if c.sigMode == "require" {
			return nil, "SMIME_INVALID"
		}
	}
	out, e := ssl(input, append(args, "-nosigs")...)
	if e != nil {
		return nil, "SMIME_VERIFY_FAILED"
	}
	return out, ""
}
