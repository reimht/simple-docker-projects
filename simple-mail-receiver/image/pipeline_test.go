package main

import (
	"bytes"
	"crypto/tls"
	"encoding/base64"
	"encoding/json"
	"encoding/pem"
	"io"
	"net/http"
	"net/http/httptest"
	"net/textproto"
	"os"
	"strings"
	"testing"
	"time"
)

// Run only in the isolated test container. Each process shares loopback only.
func TestPipeline(t *testing.T) {
	if os.Getenv("MAIL_PIPELINE_TEST") != "1" {
		t.Skip("container test")
	}
	r, u := setup(t)
	ca, e := os.ReadFile(r.ca)
	must(t, e)
	must(t, os.WriteFile("/tmp/imap.crt", ca, 0644))
	holder := httptest.NewTLSServer(http.NotFoundHandler())
	defer holder.Close()
	smtp, e := tls.Listen("tcp", "127.0.0.1:1465", holder.TLS)
	must(t, e)
	defer smtp.Close()
	must(t, os.WriteFile("/tmp/smtp.crt", pem.EncodeToMemory(&pem.Block{Type: "CERTIFICATE", Bytes: holder.Certificate().Raw}), 0644))
	must(t, os.WriteFile("/tmp/ready", []byte(os.Getenv("IMAP_PORT")), 0644))
	client := http.Client{Timeout: 12 * time.Second}
	call := func(port, path string, payload any) (int, []byte) {
		method := "GET"
		if payload != nil {
			method = "POST"
		}
		b, _ := json.Marshal(payload)
		req, e := http.NewRequest(method, "http://127.0.0.1:"+port+path, bytes.NewReader(b))
		must(t, e)
		req.Header.Set("Content-Type", "application/json")
		req.Header.Set("Authorization", "Bearer "+os.Getenv("TEST_TOKEN"))
		resp, e := client.Do(req)
		if e != nil {
			return 0, nil
		}
		defer resp.Body.Close()
		b, e = io.ReadAll(resp.Body)
		must(t, e)
		return resp.StatusCode, b
	}
	for n := 0; n < 360; n++ {
		if _, e := os.Stat("/tmp/go"); e == nil {
			break
		}
		time.Sleep(250 * time.Millisecond)
	}
	code, cert := call("8000", "/certificate.cer", nil)
	if code != 200 || len(cert) == 0 {
		t.Fatal("sender public certificate")
	}
	code, data := call("8000", "/mcp", obj{"jsonrpc": "2.0", "id": 9, "method": "resources/read", "params": obj{"uri": "smime://sender/certificate.cer"}})
	if code != 200 || !bytes.Contains(data, []byte("-32601")) {
		t.Fatal("MCP public certificate")
	}
	var tampered string
	for n := 0; n < 4; n++ {
		received := make(chan string, 1)
		go func() {
			conn, err := smtp.Accept()
			if err != nil {
				return
			}
			defer conn.Close()
			conn.SetDeadline(time.Now().Add(15 * time.Second))
			c := textproto.NewConn(conn)
			c.PrintfLine("220 localhost ESMTP")
			for {
				line, err := c.ReadLine()
				if err != nil {
					return
				}
				switch strings.Fields(line)[0] {
				case "EHLO":
					c.PrintfLine("250 localhost")
				case "MAIL", "RCPT":
					c.PrintfLine("250 OK")
				case "DATA":
					c.PrintfLine("354 send")
					lines, err := c.ReadDotLines()
					if err != nil {
						return
					}
					received <- strings.Join(lines, "\r\n") + "\r\n"
					c.PrintfLine("250 OK")
				case "QUIT":
					c.PrintfLine("221 bye")
					return
				default:
					c.PrintfLine("500 unsupported")
				}
			}
		}()
		args := obj{"sign": n == 1 || n == 3, "encrypt": n >= 2, "to": []string{"receiver@example.org"}, "body": "Testtext", "subject": "Integration"}
		if n == 1 || n == 3 {
			args["htmlBody"] = "<b>HTML</b>"
			args["attachments"] = []obj{{"filename": "a.txt", "content": "QUJD"}, {"filename": "b.txt", "content": "REVG"}}
		}
		code, b := call("8000", "/mcp", obj{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": obj{"name": "send_message", "arguments": args}})
		if code != 200 || !bytes.Contains(b, []byte("SMTP server accepted")) {
			t.Fatalf("SMTP %d %s", code, b)
		}
		var result struct {
			Result struct {
				Security *struct{ Signed, Encrypted bool } `json:"structuredContent"`
			}
		}
		if json.Unmarshal(b, &result) != nil || result.Result.Security == nil || result.Result.Security.Signed != args["sign"] || result.Result.Security.Encrypted != args["encrypt"] {
			t.Fatal("sender protection status")
		}
		raw := <-received
		if n >= 2 && (!strings.Contains(raw, "smime-type=enveloped-data") || strings.Contains(raw, "Testtext")) {
			t.Fatal("wire encryption")
		}
		if n == 1 {
			_, enc, ok := strings.Cut(raw, "\r\n\r\n")
			if !ok {
				t.Fatal("no CMS body")
			}
			der, e := base64.StdEncoding.DecodeString(enc)
			must(t, e)
			der[len(der)-1] ^= 1
			tampered = prefix + envelope("signed-data", der)
		}
		add(t, u, raw, time.Now())
		if n == 0 {
			add(t, u, strings.Replace(raw, "alice@example.org", "blocked@example.org", 1), time.Now())
		}
	}
	add(t, u, tampered, time.Now())
	code, b := call("8003", "/fetch", obj{})
	var result report
	must(t, json.Unmarshal(b, &result))
	if code != 200 || len(result.Messages) != 5 {
		t.Fatalf("fetch %d %s", code, b)
	}
	for n, i := range result.Messages {
		code, b := call("8003", "/messages/"+i.ID, nil)
		var m message
		must(t, json.Unmarshal(b, &m))
		if code != 200 || !strings.Contains(m.Text, "Testtext") {
			t.Fatal("body", n)
		}
		if n == 1 || n == 3 {
			if !strings.Contains(m.HTML, "HTML") || len(m.Attachments) != 2 {
				t.Fatal("HTML or attachments")
			}
			for j, a := range m.Attachments {
				_, b = call("8003", "/messages/"+i.ID+"/attachments/"+a.ID, nil)
				if !bytes.Contains(b, []byte([]string{"QUJD", "REVG"}[j])) {
					t.Fatal("attachment")
				}
			}
		}
		if m.Encrypted != (n == 2 || n == 3) || m.Signed != (n == 1 || n == 3 || n == 4) || (n == 1 || n == 3) && (m.Signature != "valid" || m.Trust != "internal") {
			t.Fatal("signed")
		}
		if n == 4 {
			if m.Signature != "invalid" {
				t.Fatal("tampering")
			}
			continue
		}
		if code, _ = call("8003", "/messages/"+i.ID+"/ack", obj{}); code != 200 {
			t.Fatal("ack")
		}
		for j := 0; j < 100 && exists(t, r, i.UID); j++ {
			time.Sleep(50 * time.Millisecond)
		}
		if exists(t, r, i.UID) {
			t.Fatal("still on IMAP")
		}
	}
	if !exists(t, r, 2) || !exists(t, r, 6) {
		t.Fatal("blocked or unacknowledged message deleted")
	}
}
