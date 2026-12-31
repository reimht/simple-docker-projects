package main

import (
	"archive/tar"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"strings"
	"time"

	"filippo.io/age"
	bolt "go.etcd.io/bbolt"
)

func archive(args []string) error {
	dir := env("DATA_DIR", "/data")
	file := env("BACKUP_PATH", "/backup/receiver.tar.age")
	if len(args) > 2 || len(args) == 2 && (args[0] != "backup" || args[1] != "--with-messages") {
		return errors.New("backup [--with-messages] oder restore")
	}
	b, e := os.ReadFile(os.Getenv("BACKUP_PASSWORD_FILE"))
	pass := strings.TrimRight(string(b), "\r\n")
	if e != nil || len(pass) < 16 {
		return errors.New("BACKUP_PASSWORD_FILE mit mindestens 16 Zeichen erforderlich")
	}
	if args[0] == "restore" {
		return restore(dir, file, pass)
	}
	return backup(dir, file, pass, len(args) == 2)
}

func checkDB(path string, with bool) (*bolt.DB, error) {
	db, e := bolt.Open(path, 0600, &bolt.Options{ReadOnly: true, Timeout: time.Second})
	if e != nil {
		return nil, e
	}
	e = db.View(func(tx *bolt.Tx) error {
		var problem error
		for err := range tx.Check() {
			problem = err
		}
		if problem != nil {
			return problem
		}
		bucket := tx.Bucket([]byte("mail"))
		if bucket == nil || bucket.Get([]byte("_instance")) == nil {
			return errors.New("state.db unvollständig")
		}
		return bucket.ForEach(func(k, b []byte) error {
			if k[0] == '_' {
				return nil
			}
			var i item
			if err := json.Unmarshal(b, &i); err != nil {
				return err
			}
			if !with && (i.Stage == "ready" || i.Stage == "stored") {
				return errors.New("offene Übergaben benötigen --with-messages")
			}
			return nil
		})
	})
	if e != nil {
		db.Close()
		return nil, e
	}
	return db, nil
}

// Hold the database lock until the encrypted stream is complete.
func backup(dir, file, pass string, with bool) error {
	db, e := checkDB(filepath.Join(dir, "state.db"), with)
	if e != nil {
		return e
	}
	defer db.Close()
	f, e := os.CreateTemp(filepath.Dir(file), ".backup-")
	if e != nil {
		return e
	}
	defer os.Remove(f.Name())
	defer f.Close()
	rec, e := age.NewScryptRecipient(pass)
	if e != nil {
		return e
	}
	rec.SetWorkFactor(17)
	enc, e := age.Encrypt(f, rec)
	if e != nil {
		return e
	}
	tw := tar.NewWriter(enc)
	names := []string{"state.db", "certificates"}
	if with {
		names = append(names, "messages")
	}
	for _, name := range names {
		base := filepath.Join(dir, name)
		e = filepath.WalkDir(base, func(path string, d os.DirEntry, e error) error {
			if path == base && name != "state.db" && os.IsNotExist(e) {
				return nil
			}
			if e != nil {
				return e
			}
			if d.IsDir() {
				return nil
			}
			if !d.Type().IsRegular() {
				return errors.New("nur reguläre Dateien im Backup erlaubt")
			}
			src, e := os.Open(path)
			if e != nil {
				return e
			}
			defer src.Close()
			info, e := src.Stat()
			if e != nil {
				return e
			}
			rel, e := filepath.Rel(dir, path)
			if e != nil {
				return e
			}
			if e = tw.WriteHeader(&tar.Header{Name: filepath.ToSlash(rel), Mode: 0600, Size: info.Size()}); e != nil {
				return e
			}
			_, e = io.Copy(tw, src)
			return e
		})
		if e != nil {
			return e
		}
	}
	for _, finish := range []func() error{tw.Close, enc.Close, f.Sync, f.Close} {
		if e = finish(); e != nil {
			return e
		}
	}
	if e = os.Link(f.Name(), file); e != nil {
		return e
	}
	return syncDir(filepath.Dir(file))
}

func restore(dir, file, pass string) error {
	if !emptyDirectory(dir) {
		return errors.New("restore benötigt ein leeres Datenverzeichnis")
	}
	src, e := os.Open(file)
	if e != nil {
		return e
	}
	defer src.Close()
	id, e := age.NewScryptIdentity(pass)
	if e != nil {
		return e
	}
	id.SetMaxWorkFactor(17)
	dec, e := age.Decrypt(src, id)
	if e != nil {
		return e
	}
	tmp, e := os.MkdirTemp(dir, ".restore-")
	if e != nil {
		return e
	}
	defer os.RemoveAll(tmp)
	tr := tar.NewReader(dec)
	for {
		h, e := tr.Next()
		if e == io.EOF {
			break
		}
		if e != nil {
			return e
		}
		n := h.Name
		if h.Typeflag != tar.TypeReg || !filepath.IsLocal(n) || filepath.ToSlash(filepath.Clean(n)) != n || strings.ContainsAny(n, "\\:") || !(n == "state.db" || strings.HasPrefix(n, "messages/") || strings.HasPrefix(n, "certificates/")) {
			return fmt.Errorf("unzulässiger Archiveintrag")
		}
		dst := filepath.Join(tmp, n)
		if e = os.MkdirAll(filepath.Dir(dst), 0700); e != nil {
			return e
		}
		out, e := os.OpenFile(dst, os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
		if e != nil {
			return e
		}
		_, e = io.Copy(out, tr)
		if e == nil {
			e = out.Sync()
		}
		ce := out.Close()
		if e != nil {
			return e
		}
		if ce != nil {
			return ce
		}
	}
	if n, e := io.Copy(io.Discard, dec); e != nil || n != 0 {
		return errors.New("unvollständige oder unerwartete Backupdaten")
	}
	db, e := checkDB(filepath.Join(tmp, "state.db"), true)
	if e != nil {
		return e
	}
	db.Close()
	if e = atomic(filepath.Join(dir, ".initialized"), []byte("1")); e != nil {
		return e
	}
	for _, n := range []string{"messages", "certificates", "state.db"} {
		e = os.Rename(filepath.Join(tmp, n), filepath.Join(dir, n))
		if e != nil && !(n != "state.db" && os.IsNotExist(e)) {
			return e
		}
	}
	return syncDir(dir)
}
