package main

import (
	"crypto/rand"
	_ "embed"
	"fmt"
	"net/http"
	"os"
	"os/exec"
	"path/filepath"
	"syscall"
	"time"
)

//go:embed template.env
var template string

const title = "NDS-Recht MCP"
const config = "data/config/.env"

func fail(msg string) { dialog(msg); os.Exit(1) }
func edit() {
	path, _ := filepath.Abs(config)
	if exec.Command(filepath.Join(os.Getenv("SystemRoot"), "System32", "notepad.exe"), path).Start() != nil {
		dialog("Bitte data/config/.env öffnen.")
	}
}
func main() {
	exe, e := os.Executable()
	if e != nil || os.Chdir(filepath.Dir(exe)) != nil || os.MkdirAll("data/config", 0700) != nil {
		fail("Bitte in einen eigenen beschreibbaren Ordner entpacken.")
	}
	if _, e = os.Stat(config); os.IsNotExist(e) {
		var token [32]byte
		if _, e = rand.Read(token[:]); e != nil {
			fail("Token-Erzeugung fehlgeschlagen.")
		}
		f, err := os.OpenFile(config, os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
		if err != nil {
			fail("Konfiguration konnte nicht angelegt werden.")
		}
		_, err = fmt.Fprintf(f, "TOKEN=%x\nMCP_PORT=8004\n%s", token, template)
		if f.Close() != nil || err != nil {
			fail("Konfiguration unvollständig.")
		}
		dialog("Das private Token wurde erzeugt. Bitte NI_RECHT_BASIS_URL eintragen, speichern und das Programm erneut starten.")
		edit()
		return
	}
	log, e := os.OpenFile("data/service.log", os.O_APPEND|os.O_CREATE|os.O_WRONLY, 0600)
	if e != nil {
		fail("data/service.log ist nicht beschreibbar.")
	}
	defer log.Close()
	cmd := exec.Command(filepath.Join(filepath.Dir(exe), "runtime", "python.exe"), "-X", "utf8", "-B", "app/start.py")
	cmd.SysProcAttr = &syscall.SysProcAttr{HideWindow: true}
	cmd.Stderr = log
	in, e := cmd.StdinPipe()
	if e != nil {
		fail("Steuerkanal fehlt.")
	}
	out, e := cmd.StdoutPipe()
	if e != nil || cmd.Start() != nil {
		fail("Python fehlt. Bitte ZIP vollständig entpacken.")
	}
	var port, count int
	if _, e = fmt.Fscanln(out, &port, &count); e != nil {
		fail("Start fehlgeschlagen. Bitte data/config/.env und data/service.log prüfen.")
	}
	done := make(chan struct{})
	go func() { cmd.Wait(); close(done) }()
	url := fmt.Sprintf("http://127.0.0.1:%d", port)
	client := http.Client{Timeout: time.Second, Transport: &http.Transport{}}
	status := func() string {
		select {
		case <-done:
			return "Server beendet. Bitte data/service.log prüfen."
		default:
		}
		res, err := client.Get(url + "/gesund")
		if err != nil {
			return "Server noch nicht erreichbar."
		}
		res.Body.Close()
		return fmt.Sprintf("%s/mcp\nHTTP %d   |   %d Vorschriften konfiguriert", url, res.StatusCode, count)
	}
	tray(status, nil)
	in.Close()
	<-done
}
