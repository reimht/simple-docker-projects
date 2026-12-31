package main

import (
	"context"
	"crypto/rand"
	_ "embed"
	"encoding/hex"
	"fmt"
	"log"
	"net"
	"net/http"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"syscall"
	"time"
	winptr "unsafe"
)

//go:embed template.env
var template string
var exe, _ = os.Executable()
var root = filepath.Dir(exe)
var title = strings.TrimSuffix(filepath.Base(exe), ".exe")

func fail(msg string) {
	dialog(msg)
	os.Exit(1)
}

func preparePlatform() {
	if !filepath.IsAbs(root) || os.Chdir(root) != nil {
		fail("Programmordner nicht erreichbar.")
	}
	raw, err := os.ReadFile(".env")
	if os.IsNotExist(err) {
		token := make([]byte, 32)
		if _, err = rand.Read(token); err != nil {
			fail("Token konnte nicht erzeugt werden.")
		}
		f, e := os.OpenFile(".env", os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
		if e != nil {
			fail("Bitte in einen eigenen beschreibbaren Ordner entpacken.")
		}
		_, err = f.WriteString(strings.Replace(template, "GENERATE_TOKEN", hex.EncodeToString(token), 1))
		if f.Close() != nil || err != nil {
			fail(".env unvollständig. Bitte prüfen.")
		}
		dialog("Eine .env mit privatem API-Token wurde erstellt. Bitte Mailkonto und erlaubte Adressen eintragen, speichern und das Programm erneut starten.")
		edit()
		os.Exit(0)
	}
	if err != nil {
		fail(".env nicht lesbar.")
	}
	keys := map[string]bool{}
	for _, line := range strings.Split(template, "\n") {
		if k, _, ok := strings.Cut(line, "="); ok && !strings.HasPrefix(k, "#") {
			keys[k] = true
			os.Unsetenv(k)
		}
	}
	for i, line := range strings.Split(strings.TrimPrefix(string(raw), "\ufeff"), "\n") {
		line = strings.TrimSuffix(line, "\r")
		if strings.TrimSpace(line) == "" || strings.HasPrefix(strings.TrimSpace(line), "#") {
			continue
		}
		k, v, ok := strings.Cut(line, "=")
		if !ok || !keys[k] || v == "GENERATE_TOKEN" || os.Setenv(k, v) != nil {
			fail(fmt.Sprintf(".env Zeile %d prüfen (Name, Wert oder doppelter Eintrag).", i+1))
		}
		delete(keys, k)
	}
	os.Setenv("DATA_DIR", filepath.Join(root, "data"))
	if len(os.Args) == 1 {
		f, e := os.OpenFile("service.log", os.O_CREATE|os.O_APPEND|os.O_WRONLY, 0600)
		if e != nil {
			fail("service.log nicht beschreibbar.")
		}
		log.SetOutput(startLog{f})
		if os.Getenv("SMTP_HOST") == "smtp.example.invalid" || os.Getenv("SMTP_PASSWORD") == "REPLACE_ME" {
			fail("SMTP-Einstellungen in .env ergänzen.")
		}
	}
}
func edit() {
	if exec.Command(filepath.Join(os.Getenv("SystemRoot"), "System32", "notepad.exe"), filepath.Join(root, ".env")).Start() != nil {
		dialog("Bitte .env mit einem Texteditor öffnen.")
	}
}
func openssl(ctx context.Context, args ...string) *exec.Cmd {
	dir := filepath.Join(root, "openssl")
	cmd := exec.CommandContext(ctx, filepath.Join(dir, "openssl.exe"), args...)
	cmd.SysProcAttr = &syscall.SysProcAttr{HideWindow: true}
	cmd.Env = []string{"SystemRoot=" + os.Getenv("SystemRoot"), "OPENSSL_CONF=" + filepath.Join(dir, "openssl.cnf"), "OPENSSL_MODULES=" + dir}
	return cmd
}

// Windows unterstützt fsync auf Verzeichnissen nicht. Dateisynchronisation bleibt aktiv.
func syncDir(string) error { return nil }
func freeDisk(dir string) (int64, error) {
	p, e := syscall.UTF16PtrFromString(dir)
	if e != nil {
		return 0, e
	}
	var n int64
	ok, _, e := syscall.NewLazyDLL("kernel32.dll").NewProc("GetDiskFreeSpaceExW").Call(uintptr(winptr.Pointer(p)), uintptr(winptr.Pointer(&n)), 0, 0)
	if ok == 0 {
		return 0, e
	}
	return n, nil
}

func serveHTTP(s *http.Server, status func() string, start, stop func()) error {
	if w, ok := log.Writer().(startLog); ok {
		log.SetOutput(w.File)
	}
	s.Addr = "127.0.0.1" + s.Addr
	l, e := net.Listen("tcp4", s.Addr)
	if e != nil {
		fail("Port belegt oder ungültig. Bitte .env und laufende Instanzen prüfen.")
	}
	go func() {
		if err := s.Serve(l); err != http.ErrServerClosed {
			fail("HTTP-Server beendet. Bitte neu starten.")
		}
	}()
	tray(func() string { return "HTTP aktiv   " + s.Addr + "\n" + status() }, start)
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Minute)
	defer cancel()
	if s.Shutdown(ctx) != nil {
		log.Print("Zeitlimit beim Beenden erreicht")
	}
	if stop != nil {
		stop()
	}
	os.Exit(0)
	return nil
}

// Beim Doppelklick ist keine Konsole für Konfigurationsfehler sichtbar.
type startLog struct{ *os.File }

func (w startLog) Write(p []byte) (int, error) {
	n, e := w.File.Write(p)
	if !strings.Contains(string(p), "SERVER_STARTED") {
		dialog("Startmeldung – bitte service.log und .env prüfen.")
	}
	return n, e
}
