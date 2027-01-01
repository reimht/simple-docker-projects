package main

import (
	"crypto/sha256"
	"crypto/tls"
	"crypto/x509"
	"encoding/json"
	"fmt"
	bolt "go.etcd.io/bbolt"
	"io/fs"
	"log"
	"net/mail"
	"net/url"
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"sync"
	syncatomic "sync/atomic"
	"time"
)

type obj = map[string]any

func env(k, d string) string {
	if s := os.Getenv(k); s != "" {
		return s
	}
	return d
}
func number(k string, d, min, max int) int {
	n, e := strconv.Atoi(env(k, strconv.Itoa(d)))
	if e != nil || n < min || n > max {
		log.Fatal("Ungültige Zahl: ", k)
	}
	return n
}
func flagval(k string, d bool) bool {
	v, e := strconv.ParseBool(env(k, strconv.FormatBool(d)))
	if e != nil {
		log.Fatal("Ungültiger Schalter: ", k)
	}
	return v
}
func check(ok bool, key string) {
	if !ok {
		log.Fatal("Konfiguration prüfen: ", key)
	}
}
func hash(s string) string { return fmt.Sprintf("%x", sha256.Sum256([]byte(s))) }
func valid(addr string) bool {
	a, e := mail.ParseAddress(addr)
	return e == nil && a.Address == addr && strings.Count(addr, "@") == 1 && !strings.ContainsAny(addr, "* \r\n\t")
}
func allowed(s, list string) bool {
	if !valid(s) {
		return false
	}
	s = strings.ToLower(s)
	for _, v := range strings.Split(strings.ToLower(list), ",") {
		v = strings.TrimSpace(v)
		if v == "*" || v == s || strings.HasPrefix(v, "*@") && strings.HasSuffix(s, v[1:]) {
			return true
		}
	}
	return false
}

type config struct {
	trustedExpiry                                                                                            map[string]time.Time
	rpm, burst, slots, minFree, maxStorage, warning                                                          int
	sigMode                                                                                                  string
	signers                                                                                                  map[string]string
	roots                                                                                                    *x509.CertPool
	dir, host, user, pass, folder, list, mode, token, port, webhook, webtoken, mailURL, mailToken, admin, ca string
	start, idle, read, smime, plain, public, notify, original                                                bool
	date                                                                                                     time.Time
	interval, renew, retry, remote, local                                                                    time.Duration
	tries, maxCount, maxSize, maxAttach, maxParts                                                            int
}

func deletion(key string) time.Duration {
	switch env(key+"_DELETE_MODE", "never") {
	case "never":
		return -1
	case "immediate":
		return 0
	case "delayed":
		return time.Duration(number(key+"_DELETE_AFTER_HOURS", 48, 1, 87600)) * time.Hour
	default:
		log.Fatal("Ungültiger Löschmodus: ", key)
		return -1
	}
}
func endpoint(s string) bool {
	u, e := url.Parse(s)
	return e == nil && u.User == nil && u.Hostname() != "" && (u.Scheme == "https" || u.Scheme == "http" && (u.Hostname() == "127.0.0.1" || u.Hostname() == "localhost" || flagval("ALLOW_INTERNAL_HTTP", false)))
}
func settings() config {
	c := config{
		rpm:        number("RATE_LIMIT_REQUESTS_PER_MINUTE", 60, 1, 100000),
		burst:      number("RATE_LIMIT_BURST", 10, 1, 10000),
		slots:      number("MAX_CONCURRENT_REQUESTS", 4, 1, 64),
		minFree:    number("MIN_FREE_DISK_MB", 500, 0, 100000000),
		maxStorage: number("MAX_STORAGE_MB", 5000, 0, 100000000),
		warning:    number("CERTIFICATE_WARNING_DAYS", 30, 0, 3650),
		sigMode:    env("SMIME_SIGNATURE_MODE", "off"),
		dir:        env("DATA_DIR", "/data"),
		host:       os.Getenv("IMAP_HOST"),
		user:       os.Getenv("IMAP_USER"),
		pass:       secret("IMAP_PASSWORD"),
		folder:     env("IMAP_FOLDER", "INBOX"),
		list:       os.Getenv("ALLOWED_FROM"),
		mode:       env("OUTPUT_MODE", "local"),
		token:      secret("API_TOKEN"),
		port:       strconv.Itoa(number("API_PORT", 8003, 1024, 65535)),
		ca:         os.Getenv("IMAP_CA_FILE"),
		start:      flagval("FETCH_ON_START", false),
		idle:       flagval("IMAP_IDLE", false),
		read:       flagval("MARK_AS_READ", false),
		smime:      flagval("SMIME_ENABLED", true),
		plain:      flagval("ALLOW_UNENCRYPTED", true),
		public:     flagval("CERTIFICATE_ENDPOINT", false),
		original:   flagval("SAVE_ORIGINAL", true),
		interval:   time.Minute * time.Duration(number("FETCH_INTERVAL_MINUTES", 0, 0, 525600)),
		renew:      time.Minute * time.Duration(number("IMAP_IDLE_RENEW_MINUTES", 25, 1, 28)),
		retry:      time.Minute * time.Duration(number("RETRY_INTERVAL_MINUTES", 15, 1, 10080)),
		tries:      number("RETRY_MAX", 5, 0, 100),
		remote:     deletion("IMAP"),
		local:      deletion("LOCAL"),
		maxCount:   number("MAX_MESSAGES_PER_FETCH", 50, 1, 1000),
		maxSize:    number("MAX_MESSAGE_SIZE_MB", 30, 1, 100) << 20,
		maxAttach:  number("MAX_ATTACHMENT_SIZE_MB", 20, 1, 100) << 20,
		maxParts:   number("MAX_ATTACHMENTS", 20, 0, 100),
		webhook:    os.Getenv("WEBHOOK_URL"),
		webtoken:   secret("WEBHOOK_TOKEN"),
		notify:     env("WEBHOOK_MODE", "full") == "notification",
	}
	var ok bool
	c.signers, ok = pins(os.Getenv("SMIME_TRUSTED_SIGNERS"))
	check(ok, "SMIME_TRUSTED_SIGNERS")
	validation := c
	if err := validation.initTrusted(); err != nil {
		log.Fatal("SMIME_TRUSTED_DIR: ", err)
	}
	check(c.sigMode == "off" || c.smime && (c.sigMode == "report" || c.sigMode == "require"), "SMIME_SIGNATURE_MODE / SMIME_ENABLED")
	check(c.host != "" && c.user != "" && c.pass != "", "IMAP_HOST, IMAP_USER, IMAP_PASSWORD")
	if d := os.Getenv("FETCH_FROM_DATE"); d != "" {
		var e error
		c.date, e = time.Parse("2006-01-02", d)
		check(e == nil, "FETCH_FROM_DATE")
	}
	for _, rule := range strings.Split(c.list, ",") {
		r := strings.TrimSpace(rule)
		check(r == "" || r == "*" || valid(strings.Replace(r, "*@", "x@", 1)) && !strings.Contains(strings.TrimPrefix(r, "*@"), "*"), "ALLOWED_FROM")
	}
	switch c.mode {
	case "local", "http", "mcp":
	case "webhook":
		check(endpoint(c.webhook) && len(c.webtoken) >= 24 && (c.notify || env("WEBHOOK_MODE", "full") == "full"), "WEBHOOK_URL, WEBHOOK_TOKEN, WEBHOOK_MODE")
	default:
		check(false, "OUTPUT_MODE")
	}
	check(!(c.mode == "local" && c.local == 0), "local ist selbst das Ziel, Aufbewahrung never oder delayed wählen")
	if flagval("ERROR_NOTIFICATION_ENABLED", false) {
		c.mailURL = os.Getenv("MAIL_MCP_URL")
		c.mailToken = secret("MAIL_MCP_TOKEN")
		c.admin = os.Getenv("ERROR_RECIPIENT")
		check(endpoint(c.mailURL) && len(c.mailToken) >= 24 && valid(c.admin) && !strings.EqualFold(c.admin, c.user), "MAIL_MCP_URL, MAIL_MCP_TOKEN, ERROR_RECIPIENT")
	}
	return c
}
func (c config) tlsConfig() (*tls.Config, error) {
	t := &tls.Config{MinVersion: tls.VersionTLS12, ServerName: c.host}
	if c.ca != "" {
		b, e := os.ReadFile(c.ca)
		t.RootCAs = x509.NewCertPool()
		if e != nil || !t.RootCAs.AppendCertsFromPEM(b) {
			return nil, fmt.Errorf("IMAP_TLS_FAILED")
		}
	}
	return t, nil
}

type receiver struct {
	connections syncatomic.Int32
	config
	db            *bolt.DB
	lock          sync.Mutex
	wake, cleanup chan struct{}
}

func openReceiver(c config) (*receiver, error) {
	if e := os.MkdirAll(filepath.Join(c.dir, "messages"), 0700); e != nil {
		return nil, e
	}
	if e := (&receiver{config: c}).guardState(); e != nil {
		return nil, e
	}
	db, e := bolt.Open(filepath.Join(c.dir, "state.db"), 0600, &bolt.Options{Timeout: time.Second})
	if e != nil {
		return nil, e
	}
	// Atomic directory renames only leave these staging folders after a crash.
	parent := filepath.Join(c.dir, "messages")
	entries, err := fs.Glob(os.DirFS(parent), ".incoming-*")
	if err != nil {
		db.Close()
		return nil, err
	}
	for _, name := range entries {
		if err = os.RemoveAll(filepath.Join(parent, name)); err != nil {
			db.Close()
			return nil, err
		}
	}
	r := &receiver{config: c, db: db, wake: make(chan struct{}, 1), cleanup: make(chan struct{}, 1)}
	e = db.Update(func(tx *bolt.Tx) error {
		b, e := tx.CreateBucketIfNotExists([]byte("mail"))
		if e != nil {
			return e
		}
		id := hash(strings.Join([]string{c.host, env("IMAP_PORT", "993"), c.user, c.folder, c.mode, c.webhook, strconv.FormatBool(c.notify)}, "\x00"))
		if v := b.Get([]byte("_instance")); v != nil && string(v) != id {
			return fmt.Errorf("Postfach oder Ziel geändert. Separaten Datenordner verwenden")
		}
		// Never expose a previously queued message under a new verification policy.
		pinsJSON, _ := json.Marshal(c.signers)
		policy := hash(c.sigMode + "|" + string(pinsJSON))
		if c.sigMode == "require" && string(b.Get([]byte("_signature"))) != policy {
			if err := b.ForEach(func(k, v []byte) error {
				if k[0] == '_' {
					return nil
				}
				var i item
				if err := json.Unmarshal(v, &i); err != nil {
					return err
				}
				if i.Stage == "ready" || i.Stage == "stored" {
					return fmt.Errorf("Vor Wechsel der Signaturpflicht ausstehende Nachrichten unter der bisherigen Konfiguration abschließen")
				}
				return nil
			}); err != nil {
				return err
			}
		}
		if err := b.Put([]byte("_signature"), []byte(policy)); err != nil {
			return err
		}
		filter := hash(c.list + "|" + c.date.String())
		if prev := b.Get([]byte("_filter")); prev != nil && string(prev) != filter {
			var ignored []string
			if e := b.ForEach(func(k, v []byte) error {
				if k[0] == '_' {
					return nil
				}
				var msg item
				if err := json.Unmarshal(v, &msg); err != nil {
					return err
				}
				if msg.Stage == "ignored" {
					ignored = append(ignored, string(k))
				}
				return nil
			}); e != nil {
				return e
			}
			for _, key := range ignored {
				if e := b.Delete([]byte(key)); e != nil {
					return e
				}
			}
		}
		if e := b.Put([]byte("_filter"), []byte(filter)); e != nil {
			return e
		}
		if err := c.cancelDeadlines(b); err != nil {
			return err
		}
		return b.Put([]byte("_instance"), []byte(id))
	})
	if e != nil {
		db.Close()
		return nil, e
	}
	if e = atomic(filepath.Join(c.dir, ".initialized"), []byte("1")); e != nil {
		db.Close()
		return nil, e
	}
	return r, nil
}
func output(x any) { json.NewEncoder(os.Stdout).Encode(x) }
func main() {
	preparePlatform()
	log.SetFlags(log.LstdFlags | log.LUTC)
	args := os.Args[1:]
	if len(args) == 0 {
		args = []string{"serve"}
	}
	if args[0] == "backup" || args[0] == "restore" {
		if e := archive(args); e != nil {
			log.Fatal(e)
		}
		return
	}
	if args[0] == "certificate" {
		if err := certificate(args[1:]); err != nil {
			log.Fatal(err)
		}
		return
	}
	c := settings()
	if args[0] == "serve" {
		check(len(c.token) >= 24, "API_TOKEN (mindestens 24 Zeichen)")
	}
	if args[0] == "fetch" && (c.mode == "http" || c.mode == "mcp" || c.mode == "webhook" && c.notify) {
		log.Fatal("Für diese Ausgabe serve und POST /fetch verwenden")
	}
	r, e := openReceiver(c)
	if e != nil {
		log.Fatal("Datenordner prüfen. Bei laufendem Dienst POST /fetch verwenden. ", e)
	}
	defer r.db.Close()
	switch args[0] {
	case "serve":
		if err := ensureIdentity(env("SMIME_CERTIFICATE_EMAIL", c.user)); err != nil {
			log.Fatal(err)
		}
		if err := syncPublic(); err != nil {
			log.Print("Öffentliche Zertifikatskopie prüfen: ", err)
		}
		r.serve()
	case "fetch":
		s := r.fetch()
		output(s)
		if !s.Success {
			os.Exit(1)
		}
	case "errors":
		output(r.errors())
	case "retry":
		if len(args) != 2 || !r.retryOne(args[1]) {
			log.Fatal("retry <id> fehlgeschlagen")
		}
		output(obj{"retry": args[1]})
	default:
		log.Fatal("serve | fetch | errors | retry ID | certificate create/list/import/export/backup")
	}
}
