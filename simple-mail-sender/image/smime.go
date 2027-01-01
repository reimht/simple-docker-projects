package main

import (
	"bytes"
	"crypto/rsa"
	"crypto/sha256"
	"crypto/x509"
	"encoding/hex"
	"encoding/json"
	"encoding/pem"
	"errors"
	"fmt"
	"log"
	"os"
	"path/filepath"
	"strings"
	"time"
)

type obj = map[string]any

func output(v any) { json.NewEncoder(os.Stdout).Encode(v) }
func env(key, d string) string {
	if v := os.Getenv(key); v != "" {
		return v
	}
	return d
}
func secret(key string) string {
	value := os.Getenv(key)
	if path := os.Getenv(key + "_FILE"); path != "" {
		b, e := os.ReadFile(path)
		if e != nil || value != "" || len(b) > 16384 {
			log.Fatal("INVALID_CONFIG ", key)
		}
		value = strings.TrimRight(string(b), "\r\n")
		if value == "" {
			log.Fatal("EMPTY_SECRET ", key)
		}
	}
	return value
}
func mode(key string) string {
	m := env(key, "off")
	if m != "off" && m != "optional" && m != "required" {
		log.Fatal("INVALID_CONFIG ", key)
	}
	return m
}
func admin(args []string) error {
	if args[0] == "certificate" {
		return certificate(args[1:])
	}
	if args[0] != "recipient" || len(args) < 3 || !validAddress(args[2]) {
		return errors.New("recipient import EMAIL DATEI | list EMAIL | remove EMAIL SHA256")
	}
	addr := args[2]
	dir := recipientDir(addr)
	switch args[1] {
	case "import":
		if len(args) != 4 {
			return errors.New("recipient import EMAIL DATEI")
		}
		b, e := os.ReadFile(args[3])
		if e != nil {
			return e
		}
		if block, _ := pem.Decode(b); block != nil {
			b = block.Bytes
		}
		c, e := x509.ParseCertificate(b)
		if e != nil || !usable(c, addr, false) {
			return errors.New("Empfängerzertifikat ungeeignet, abgelaufen oder Adresse abweichend")
		}
		if e = os.MkdirAll(dir, 0700); e != nil {
			return e
		}
		if e = atomic(filepath.Join(dir, certID(c)+".pem"), pem.EncodeToMemory(&pem.Block{Type: "CERTIFICATE", Bytes: c.Raw})); e != nil {
			return e
		}
		output(certificateInfo(c))
		return nil
	case "list":
		paths, e := filepath.Glob(filepath.Join(dir, "*.pem"))
		if e != nil {
			return e
		}
		for _, p := range paths {
			c, e := recipientCert(p)
			if e != nil {
				return e
			}
			output(obj{"sha256": certID(c), "expires": c.NotAfter, "usable": usable(c, addr, false)})
		}
		return nil
	case "remove":
		if len(args) == 4 {
			if b, e := hex.DecodeString(args[3]); e == nil && len(b) == 32 {
				return os.Remove(filepath.Join(dir, strings.ToLower(args[3])+".pem"))
			}
		}
	}
	return errors.New("Ungültiger Zertifikatsbefehl")
}
func recipientDir(address string) string {
	return filepath.Join(env("DATA_DIR", "/data"), "recipients", fmt.Sprintf("%x", sha256.Sum256([]byte(strings.ToLower(address)))))
}
func recipientCert(path string) (*x509.Certificate, error) {
	b, e := os.ReadFile(path)
	if e != nil {
		return nil, e
	}
	block, rest := pem.Decode(b)
	if block != nil && len(bytes.TrimSpace(rest)) == 0 {
		c, e := x509.ParseCertificate(block.Bytes)
		if e == nil && filepath.Base(path) == certID(c)+".pem" {
			return c, nil
		}
	}
	return nil, errors.New("ungültiges Empfängerzertifikat")
}
func usable(c *x509.Certificate, addr string, sign bool) bool {
	if c.IsCA || time.Now().Before(c.NotBefore) || time.Now().After(c.NotAfter) {
		return false
	}
	pub, rsaKey := c.PublicKey.(*rsa.PublicKey)
	if rsaKey && pub.N.BitLen() < 2048 {
		return false
	}
	usage := x509.KeyUsageKeyEncipherment
	if sign {
		usage = x509.KeyUsageDigitalSignature | x509.KeyUsageContentCommitment
	} else if !rsaKey {
		return false
	}
	if c.KeyUsage != 0 && c.KeyUsage&usage == 0 {
		return false
	}
	ok := len(c.ExtKeyUsage)+len(c.UnknownExtKeyUsage) == 0
	for _, u := range c.ExtKeyUsage {
		if u == x509.ExtKeyUsageEmailProtection || u == x509.ExtKeyUsageAny {
			ok = true
		}
	}
	for _, a := range c.EmailAddresses {
		if strings.EqualFold(a, addr) {
			return ok
		}
	}
	return false
}
func entity(der []byte, kind string) []byte {
	var b bytes.Buffer
	fmt.Fprintf(&b, "Content-Type: application/pkcs7-mime; smime-type=%s; name=smime.p7m\r\nContent-Transfer-Encoding: base64\r\nContent-Disposition: attachment; filename=smime.p7m\r\n\r\n", kind)
	encode(&b, der)
	return b.Bytes()
}

type delivery struct {
	raw        []byte
	recipients []string
}

func (c config) protect(m message, raw []byte, to []string) ([]delivery, string) {
	if m.Sign && c.signMode != "optional" && c.signMode != "required" || m.Encrypt && c.encryptMode != "optional" && c.encryptMode != "required" {
		return nil, "SMIME_DISABLED"
	}
	sign, encrypt := m.Sign || c.signMode == "required", m.Encrypt || c.encryptMode == "required"
	if !sign && !encrypt {
		return []delivery{{raw, to}}, ""
	}
	// Preserve routing headers. Only the complete MIME entity is protected.
	if encrypt && c.initTrusted() != nil {
		return nil, "SMIME_RECIPIENT_INVALID"
	}
	pos := bytes.Index(raw, []byte("\r\nContent-Type:"))
	if pos < 0 {
		return nil, "INVALID_MESSAGE"
	}
	headers, body := raw[:pos+2], raw[pos+2:]
	if sign {
		id := current()
		cert, e := loadCert(id)
		if e != nil || !usable(cert, c.from, true) {
			return nil, "SMIME_SIGNER_INVALID"
		}
		der, e := ssl(body, "cms", "-sign", "-binary", "-nodetach", "-md", "sha256", "-signer", certPath(id), "-inkey", certPath(id), "-outform", "DER")
		if e != nil {
			return nil, "SMIME_SIGN_FAILED"
		}
		body = entity(der, "signed-data")
	}
	// Blind recipients must not appear in the visible group's CMS recipient identifiers.
	groups := [][]string{to}
	if encrypt && len(m.Bcc) > 0 {
		groups[0] = to[:len(to)-len(m.Bcc)]
		for _, a := range m.Bcc {
			groups = append(groups, []string{a})
		}
	}
	var deliveries []delivery
	total := 0
	for _, group := range groups {
		part := body
		if encrypt {
			args := []string{"cms", "-encrypt", "-binary", "-aes256", "-outform", "DER"}
			for _, addr := range group {
				paths, e := filepath.Glob(filepath.Join(recipientDir(addr), "*.pem"))
				extra := c.trusted[strings.ToLower(addr)]
				if e != nil || len(paths)+len(extra) == 0 {
					return nil, "SMIME_RECIPIENT_MISSING"
				}
				seen := map[string]bool{}
				for _, path := range paths {
					cert, e := recipientCert(path)
					if e != nil || !usable(cert, addr, false) {
						return nil, "SMIME_RECIPIENT_INVALID"
					}
					seen[certID(cert)] = true
					args = append(args, path)
				}
				for id, path := range extra {
					if seen[id] {
						continue
					}
					cert, err := readPublic(path)
					if err != nil || certID(cert) != id || !usable(cert, addr, false) {
						return nil, "SMIME_RECIPIENT_INVALID"
					}
					args = append(args, path)
				}
			}
			der, e := ssl(body, args...)
			if e != nil {
				return nil, "SMIME_ENCRYPT_FAILED"
			}
			part = entity(der, "enveloped-data")
		}
		size := len(headers) + len(part)
		total += size
		if size > c.message || total > 64<<20 {
			return nil, "MESSAGE_TOO_LARGE"
		}
		deliveries = append(deliveries, delivery{bytes.Join([][]byte{headers, part}, nil), group})
	}
	return deliveries, ""
}

func (c config) publicDER() []byte {
	cert, e := loadCert(current())
	if e != nil || !usable(cert, c.from, true) {
		return nil
	}
	return cert.Raw
}

func (c *config) initTrusted() error {
	c.trusted = make(map[string]map[string]string)
	return loadTrusted(func(addr, path string, cert *x509.Certificate) error {
		if !usable(cert, addr, false) {
			return errors.New("kein gültiges Verschlüsselungszertifikat")
		}
		if c.trusted[addr] == nil {
			c.trusted[addr] = make(map[string]string)
		}
		c.trusted[addr][certID(cert)] = path
		return nil
	})
}
