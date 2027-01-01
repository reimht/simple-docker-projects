package main

import (
	"bytes"
	"crypto/tls"
	"crypto/x509"
	"encoding/pem"
	"errors"
	"fmt"
	"maps"
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"time"
)

// Only inspect direct children. Nested directories are validated separately.
func directoryEntries(root string) ([]os.DirEntry, error) {
	var entries []os.DirEntry
	err := filepath.WalkDir(root, func(path string, entry os.DirEntry, err error) error {
		if err != nil {
			return err
		}
		if path == root {
			if !entry.IsDir() {
				return errors.New("Zertifikatsverzeichnis erwartet")
			}
			return nil
		}
		entries = append(entries, entry)
		if entry.IsDir() {
			return filepath.SkipDir
		}
		return nil
	})
	return entries, err
}

// A missing selector with existing keys is a recovery case, never a first run.
func ensureIdentity(address string) error {
	switch env("SMIME_AUTO_CREATE_CERTIFICATE", "false") {
	case "false":
		return nil
	case "true":
	default:
		return errors.New("SMIME_AUTO_CREATE_CERTIFICATE: true/false")
	}
	days, err := strconv.Atoi(env("SMIME_CERTIFICATE_VALIDITY_DAYS", "730"))
	if err != nil || days < 1 || days > 3650 {
		return errors.New("SMIME_CERTIFICATE_VALIDITY_DAYS: 1..3650")
	}
	if err = os.MkdirAll(certdir(), 0700); err != nil {
		return err
	}
	if _, err = os.Lstat(filepath.Join(certdir(), "current")); err == nil {
		id := current()
		cert, err := loadCert(id)
		if err != nil {
			return err
		}
		if _, err = tls.LoadX509KeyPair(certPath(id), certPath(id)); err != nil {
			return err
		}
		for _, a := range cert.EmailAddresses {
			if strings.EqualFold(a, address) {
				return nil
			}
		}
		return errors.New("Aktives Zertifikat passt nicht zur eigenen Adresse")
	} else if !os.IsNotExist(err) {
		return err
	}
	// Exclusive marker also prevents replacement on concurrent first starts.
	f, err := os.OpenFile(filepath.Join(certdir(), ".initializing"), os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
	if err != nil {
		return err
	}
	f.Close()
	defer os.Remove(f.Name())
	entries, err := directoryEntries(certdir())
	if err != nil {
		return err
	}
	for _, entry := range entries {
		if entry.Name() != ".initializing" && !entry.IsDir() {
			return errors.New("Zertifikatsbestand ohne current: manuell prüfen")
		}
	}
	return createCert(address, days)
}

func readPublic(path string) (*x509.Certificate, error) {
	info, err := os.Lstat(path)
	if err != nil || !info.Mode().IsRegular() || info.Size() > 1<<20 {
		return nil, errors.New("ungültige Zertifikatsdatei")
	}
	data, err := os.ReadFile(path)
	if err != nil {
		return nil, err
	}
	if bytes.HasPrefix(bytes.TrimSpace(data), []byte("-----BEGIN")) {
		block, rest := pem.Decode(data)
		if block == nil || block.Type != "CERTIFICATE" || len(bytes.TrimSpace(rest)) != 0 || bytes.Count(data, []byte("-----BEGIN")) != 1 {
			return nil, errors.New("genau ein öffentliches Zertifikat erwartet")
		}
		data = block.Bytes
	}
	return x509.ParseCertificate(data)
}

func loadTrusted(add func(string, string, *x509.Certificate) error) error {
	root := env("SMIME_TRUSTED_DIR", filepath.Join(certdir(), "trusted"))
	dirs, err := directoryEntries(root)
	if os.IsNotExist(err) && os.Getenv("SMIME_TRUSTED_DIR") == "" {
		return nil
	}
	if err != nil {
		return err
	}
	for _, dir := range dirs {
		addr := strings.ToLower(dir.Name())
		if !dir.IsDir() || !valid(addr) {
			return errors.New("SMIME_TRUSTED_DIR: Adressordner erwartet")
		}
		folder := filepath.Join(root, dir.Name())
		files, err := directoryEntries(folder)
		if err != nil {
			return err
		}
		for _, file := range files {
			path := filepath.Join(folder, file.Name())
			c, err := readPublic(path)
			if err != nil {
				return fmt.Errorf("%s: %w", path, err)
			}
			match := false
			for _, a := range c.EmailAddresses {
				if strings.EqualFold(a, addr) {
					match = true
				}
			}
			if !match || c.IsCA || time.Now().Before(c.NotBefore) || time.Now().After(c.NotAfter) {
				return fmt.Errorf("%s: Adresse, Typ oder Gültigkeit prüfen", path)
			}
			if err = add(addr, path, c); err != nil {
				return fmt.Errorf("%s: %w", path, err)
			}
		}
	}
	return nil
}

func (c *config) initTrusted() error {
	// Each check gets a private snapshot based on the configured pins.
	base := c.signers
	c.signers = make(map[string]string)
	maps.Copy(c.signers, base)
	c.trustedExpiry = map[string]time.Time{}
	return loadTrusted(func(addr, path string, cert *x509.Certificate) error {
		id := certID(cert)
		if prior := c.signers[id]; prior != "" && prior != addr {
			return errors.New("widersprüchliche Zuordnung")
		}
		if cert.KeyUsage != 0 && cert.KeyUsage&(x509.KeyUsageDigitalSignature|x509.KeyUsageContentCommitment) == 0 {
			return errors.New("keine Signatur zulässig")
		}
		roots := x509.NewCertPool()
		roots.AddCert(cert)
		if _, err := cert.Verify(x509.VerifyOptions{Roots: roots, KeyUsages: []x509.ExtKeyUsage{x509.ExtKeyUsageEmailProtection}}); err != nil {
			return err
		}
		c.signers[id] = addr
		c.trustedExpiry[id] = cert.NotAfter
		return nil
	})
}
