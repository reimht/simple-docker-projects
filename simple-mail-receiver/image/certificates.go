package main

import (
	"bytes"
	"context"
	"crypto/rand"
	"crypto/rsa"
	"crypto/sha256"
	"crypto/tls"
	"crypto/x509"
	"crypto/x509/pkix"

	"encoding/hex"
	"encoding/pem"
	"errors"
	"flag"
	"fmt"
	"math/big"
	"os"
	"path/filepath"
	"strings"
	"time"
)

func certdir() string { return filepath.Join(env("DATA_DIR", "/data"), "certificates") }
func ssl(input []byte, args ...string) ([]byte, error) {
	ctx, cancel := context.WithTimeout(context.Background(), 45*time.Second)
	defer cancel()
	cmd := openssl(ctx, args...)
	cmd.Stdin = bytes.NewReader(input)
	out, e := cmd.Output()
	if e != nil {
		return nil, errors.New("OpenSSL fehlgeschlagen. Format, Schlüssel und Passwortdatei prüfen")
	}
	return out, nil
}
func atomic(path string, b []byte) error {
	f, e := os.CreateTemp(filepath.Dir(path), ".tmp-")
	if e != nil {
		return e
	}
	defer os.Remove(f.Name())
	_, e = f.Write(b)
	if e == nil {
		e = f.Sync()
	}
	ce := f.Close()
	if e != nil {
		return e
	}
	if ce != nil {
		return ce
	}
	if e = os.Rename(f.Name(), path); e != nil {
		return e
	}
	return syncDir(filepath.Dir(path))
}

func certID(cert *x509.Certificate) string { return fmt.Sprintf("%x", sha256.Sum256(cert.Raw)) }
func current() string {
	b, _ := os.ReadFile(filepath.Join(certdir(), "current"))
	return strings.TrimSpace(string(b))
}
func certPath(id string) string { return filepath.Join(certdir(), id+".pem") }
func loadCert(id string) (*x509.Certificate, error) {
	if b, e := hex.DecodeString(id); e != nil || len(b) != 32 {
		return nil, errors.New("Zertifikat fehlt")
	}
	data, e := os.ReadFile(certPath(id))
	if e != nil {
		return nil, e
	}
	block, _ := pem.Decode(data)
	if block == nil || block.Type != "CERTIFICATE" {
		return nil, errors.New("Zertifikat ungültig")
	}
	c, e := x509.ParseCertificate(block.Bytes)
	if e != nil || certID(c) != id {
		return nil, errors.New("Zertifikat stimmt nicht mit Fingerabdruck überein")
	}
	return c, nil
}
func certificateInfo(c *x509.Certificate) obj {
	return obj{"sha256": certID(c), "email": c.EmailAddresses, "expires": c.NotAfter.UTC(), "expired": time.Now().After(c.NotAfter), "active": current() == certID(c)}
}
func keyfiles() []string {
	files, _ := filepath.Glob(filepath.Join(certdir(), "*.pem"))
	return files
}
func syncPublic() error {
	id := current()
	if id == "" {
		return nil
	}
	cert, err := loadCert(id)
	if err != nil {
		return err
	}
	dir := filepath.Join(certdir(), "public")
	if err = os.MkdirAll(dir, 0700); err != nil {
		return err
	}
	info, err := os.Lstat(dir)
	if err != nil || !info.IsDir() {
		return errors.New("public muss ein Verzeichnis sein")
	}
	path := filepath.Join(dir, "certificate.cer")
	if info, err := os.Lstat(path); err == nil && info.Mode().IsRegular() && info.Size() == int64(len(cert.Raw)) {
		if data, err := os.ReadFile(path); err == nil && bytes.Equal(data, cert.Raw) {
			return nil
		}
	}
	return atomic(path, cert.Raw)
}

func activate(id string) error {
	if err := atomic(filepath.Join(certdir(), "current"), []byte(id)); err != nil {
		return err
	}
	return syncPublic()
}

func installKey(data []byte) error {
	pair, e := tls.X509KeyPair(data, data)
	if e != nil {
		return errors.New("Passendes PEM-Zertifikat und privater Schlüssel erforderlich")
	}
	c, e := x509.ParseCertificate(pair.Certificate[0])
	if e != nil {
		return e
	}
	key, e := x509.MarshalPKCS8PrivateKey(pair.PrivateKey)
	if e != nil {
		return e
	}
	b := pem.EncodeToMemory(&pem.Block{Type: "CERTIFICATE", Bytes: c.Raw})
	b = append(b, pem.EncodeToMemory(&pem.Block{Type: "PRIVATE KEY", Bytes: key})...)
	id := certID(c)
	if e = atomic(certPath(id), b); e != nil {
		return e
	}
	if e = activate(id); e == nil {
		output(certificateInfo(c))
	}
	return e
}
func createCert(address string, days int) error {
	if !valid(address) || days < 1 || days > 3650 {
		return errors.New("E-Mail-Adresse oder Laufzeit ungültig")
	}
	k, e := rsa.GenerateKey(rand.Reader, 3072)
	if e != nil {
		return e
	}
	serial, e := rand.Int(rand.Reader, new(big.Int).Lsh(big.NewInt(1), 128))
	if e != nil {
		return e
	}
	c := &x509.Certificate{SerialNumber: serial, Subject: pkix.Name{CommonName: address}, EmailAddresses: []string{address}, NotBefore: time.Now().Add(-5 * time.Minute), NotAfter: time.Now().AddDate(0, 0, days), KeyUsage: x509.KeyUsageKeyEncipherment | x509.KeyUsageDigitalSignature, ExtKeyUsage: []x509.ExtKeyUsage{x509.ExtKeyUsageEmailProtection}, BasicConstraintsValid: true}
	der, e := x509.CreateCertificate(rand.Reader, c, c, &k.PublicKey, k)
	if e != nil {
		return e
	}
	return installKey(append(pem.EncodeToMemory(&pem.Block{Type: "CERTIFICATE", Bytes: der}), pem.EncodeToMemory(&pem.Block{Type: "RSA PRIVATE KEY", Bytes: x509.MarshalPKCS1PrivateKey(k)})...))
}
func certificate(args []string) error {
	usage := errors.New("certificate create --email ADRESSE [--days 1095] | list | export [--format cer|pem] | import DATEI [SCHLÜSSEL] | backup DATEI | activate SHA256")
	if len(args) == 0 {
		return usage
	}
	if e := os.MkdirAll(certdir(), 0700); e != nil {
		return e
	}
	fs := flag.NewFlagSet("certificate", flag.ContinueOnError)
	addr := fs.String("email", os.Getenv("IMAP_USER"), "Adresse")
	days := fs.Int("days", 1095, "Tage")
	format := fs.String("format", "cer", "cer|pem")
	if e := fs.Parse(args[1:]); e != nil {
		return e
	}
	pass := os.Getenv("SMIME_PASSWORD_FILE")
	switch args[0] {
	case "create":
		return createCert(*addr, *days)
	case "list":
		for _, p := range keyfiles() {
			c, e := loadCert(strings.TrimSuffix(filepath.Base(p), ".pem"))
			if e != nil {
				return e
			}
			output(certificateInfo(c))
		}
		return nil
	case "activate":
		if _, e := loadCert(fs.Arg(0)); e != nil {
			return e
		}
		return activate(fs.Arg(0))
	case "export":
		c, e := loadCert(current())
		if e != nil {
			return e
		}
		if *format == "pem" {
			return pem.Encode(os.Stdout, &pem.Block{Type: "CERTIFICATE", Bytes: c.Raw})
		}
		if *format != "cer" {
			return usage
		}
		_, e = os.Stdout.Write(c.Raw)
		return e
	case "import":
		if fs.NArg() < 1 {
			return usage
		}
		b, e := os.ReadFile(fs.Arg(0))
		if e != nil {
			return e
		}
		switch strings.ToLower(filepath.Ext(fs.Arg(0))) {
		case ".pfx", ".p12":
			if pass == "" {
				return errors.New("SMIME_PASSWORD_FILE fehlt")
			}
			b, e = ssl(b, "pkcs12", "-nodes", "-clcerts", "-passin", "file:"+pass)
		default:
			if fs.NArg() > 1 {
				k, err := os.ReadFile(fs.Arg(1))
				if err != nil {
					return err
				}
				b = append(append(b, '\n'), k...)
			}
		}
		if e != nil {
			return e
		}
		return installKey(b)
	case "backup":
		if fs.NArg() != 1 {
			return usage
		}
		pw, e := os.ReadFile(pass)
		if e != nil || len(bytes.TrimSpace(bytes.SplitN(pw, []byte("\n"), 2)[0])) < 16 {
			return errors.New("SMIME_PASSWORD_FILE mit mindestens 16 Zeichen erforderlich")
		}
		if _, e = loadCert(current()); e != nil {
			return e
		}
		out, e := ssl(nil, "pkcs12", "-export", "-in", certPath(current()), "-passout", "file:"+pass)
		if e != nil {
			return e
		}
		f, e := os.OpenFile(fs.Arg(0), os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
		if e != nil {
			return e
		}
		defer f.Close()
		if _, e = f.Write(out); e != nil {
			return e
		}
		return f.Sync()
	}
	return usage
}
func decrypt(der []byte) ([]byte, string) {
	files := keyfiles()
	if len(files) == 0 {
		return nil, "SMIME_NO_KEY"
	}
	for _, p := range files {
		b, e := ssl(der, "cms", "-decrypt", "-inform", "DER", "-recip", p, "-inkey", p, "-binary")
		if e == nil && len(b) > 0 {
			return b, ""
		}
	}
	return nil, "SMIME_DECRYPTION_FAILED"
}
