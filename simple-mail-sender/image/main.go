package main

import (
	"bytes"
	"context"
	"crypto/subtle"
	"crypto/tls"
	"crypto/x509"
	_ "embed"
	"encoding/base64"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"log/slog"
	"mime"
	"mime/multipart"
	"net"
	"net/http"
	"net/mail"
	"net/smtp"
	"net/textproto"
	"os"
	"strconv"
	"strings"
	"sync"
	"time"
	"unicode"
)

//go:embed skill.md
var skill string

type config struct {
	trusted                                                                               map[string]map[string]string
	signMode, encryptMode                                                                 string
	public                                                                                bool
	host, security, user, password, from, fromName, token, port                           string
	smtpPort, timeout, recipients, attachments, individual, total, request, message, rate int
	allowed                                                                               []string
}

func number(name string, fallback int) int {
	value := os.Getenv(name)
	if value == "" {
		return fallback
	}
	n, err := strconv.Atoi(value)
	if err != nil || n <= 0 || n > 1000000 {
		slog.Error("INVALID_CONFIG", "parameter", name)
		os.Exit(1)
	}
	return n
}
func load() config {
	c := config{signMode: mode("SMIME_SIGN_MODE"), encryptMode: mode("SMIME_ENCRYPT_MODE"), public: os.Getenv("CERTIFICATE_ENDPOINT") == "true", host: os.Getenv("SMTP_HOST"), security: os.Getenv("SMTP_SECURITY"), user: os.Getenv("SMTP_USER"), password: secret("SMTP_PASSWORD"), from: os.Getenv("MAIL_FROM"), fromName: os.Getenv("MAIL_FROM_NAME"), token: secret("MCP_AUTH_TOKEN"), port: strconv.Itoa(number("MCP_PORT", 8000)), smtpPort: number("SMTP_PORT", 587), timeout: number("SMTP_TIMEOUT", 30), recipients: number("MAX_RECIPIENTS", 10), attachments: number("MAX_ATTACHMENTS", 10), individual: number("MAX_ATTACHMENT_SIZE_MB", 10) * 1048576, total: number("MAX_TOTAL_ATTACHMENT_SIZE_MB", 20) * 1048576, request: number("MAX_HTTP_REQUEST_SIZE_MB", 32) * 1048576, message: number("MAX_MESSAGE_SIZE_MB", 32) * 1048576, rate: number("MAX_MAILS_PER_HOUR", 20), allowed: strings.Split(os.Getenv("ALLOWED_TO"), ",")}
	if strings.TrimSpace(c.token) == "" || c.host == "" || !validAddress(c.from) || (c.security != "ssl" && c.security != "starttls") || unsafe(c.fromName) {
		slog.Error("INVALID_CONFIG")
		os.Exit(1)
	}
	return c
}
func unsafe(s string) bool { return strings.IndexFunc(s, unicode.IsControl) >= 0 }
func validAddress(s string) bool {
	a, e := mail.ParseAddress(s)
	return e == nil && a.Address == s && a.Name == "" && !unsafe(s) && strings.Count(s, "@") == 1
}
func (c config) permits(s string) bool {
	local, domain, _ := strings.Cut(s, "@")
	for _, rule := range c.allowed {
		l, d, ok := strings.Cut(strings.TrimSpace(rule), "@")
		if ok && strings.EqualFold(domain, d) && (l == "*" || l == local) {
			return true
		}
	}
	return false
}

type attachment struct {
	Filename string
	Content  *string
	MimeType string
	Inline   bool
}
type message struct {
	Sign, Encrypt  bool
	To, Cc, Bcc    []string
	Subject        *string
	FromName       *string
	Body, HtmlBody *string
	Attachments    []attachment
}
type server struct {
	c        config
	mu       sync.Mutex
	attempts []time.Time
}

func (s *server) reserve() bool {
	s.mu.Lock()
	defer s.mu.Unlock()
	now := time.Now()
	for len(s.attempts) > 0 && now.Sub(s.attempts[0]) >= time.Hour {
		s.attempts = s.attempts[1:]
	}
	if len(s.attempts) >= s.c.rate {
		return false
	}
	s.attempts = append(s.attempts, now)
	return true
}
func strict(raw json.RawMessage, dst any) error {
	d := json.NewDecoder(bytes.NewReader(raw))
	d.DisallowUnknownFields()
	if err := d.Decode(dst); err != nil {
		return err
	}
	if d.Decode(new(any)) != io.EOF {
		return fmt.Errorf("trailing JSON")
	}
	return nil
}
func (s *server) prepare(m message) ([]byte, []string, string) {
	c := s.c
	recipients := append(append(append([]string{}, m.To...), m.Cc...), m.Bcc...)
	if len(m.To) == 0 || m.Subject == nil || unsafe(*m.Subject) || (m.Body == nil && m.HtmlBody == nil) || (m.FromName != nil && unsafe(*m.FromName)) {
		return nil, nil, "INVALID_MESSAGE"
	}
	if len(recipients) > c.recipients {
		return nil, nil, "TOO_MANY_RECIPIENTS"
	}
	for _, r := range recipients {
		if !validAddress(r) {
			return nil, nil, "INVALID_RECIPIENT"
		}
		if !c.permits(r) {
			return nil, nil, "RECIPIENT_NOT_ALLOWED"
		}
	}
	if len(m.Attachments) > c.attachments {
		return nil, nil, "ATTACHMENTS_LIMIT_EXCEEDED"
	}
	fromName := c.fromName
	if m.FromName != nil {
		fromName = *m.FromName
	}
	var out bytes.Buffer
	fmt.Fprintf(&out, "From: %s\r\nTo: %s\r\nSubject: %s\r\nDate: %s\r\nMIME-Version: 1.0\r\n", (&mail.Address{Name: fromName, Address: c.from}).String(), strings.Join(m.To, ", "), mime.QEncoding.Encode("UTF-8", *m.Subject), time.Now().Format(time.RFC1123Z))
	if len(m.Cc) > 0 {
		fmt.Fprintf(&out, "Cc: %s\r\n", strings.Join(m.Cc, ", "))
	}
	var content bytes.Buffer
	mixed := multipart.NewWriter(&content)
	fmt.Fprintf(&out, "Content-Type: multipart/mixed; boundary=%q\r\n\r\n", mixed.Boundary())
	writePart := func(w *multipart.Writer, kind, value string) {
		h := textproto.MIMEHeader{"Content-Type": {kind + "; charset=utf-8"}, "Content-Transfer-Encoding": {"base64"}}
		p, _ := w.CreatePart(h)
		encode(p, []byte(value))
	}
	if m.Body != nil && m.HtmlBody != nil {
		var alt bytes.Buffer
		w := multipart.NewWriter(&alt)
		writePart(w, "text/plain", *m.Body)
		writePart(w, "text/html", *m.HtmlBody)
		w.Close()
		p, _ := mixed.CreatePart(textproto.MIMEHeader{"Content-Type": {"multipart/alternative; boundary=" + w.Boundary()}})
		p.Write(alt.Bytes())
	} else if m.Body != nil {
		writePart(mixed, "text/plain", *m.Body)
	} else {
		writePart(mixed, "text/html", *m.HtmlBody)
	}
	total := 0
	for i, a := range m.Attachments {
		if a.Content == nil || a.Filename == "" || unsafe(a.Filename) || strings.ContainsAny(a.Filename, "/\\") || a.Filename == "." || a.Filename == ".." {
			return nil, nil, "INVALID_ATTACHMENT"
		}
		if strings.ContainsAny(*a.Content, "\r\n") {
			return nil, nil, "INVALID_BASE64"
		}
		if base64.StdEncoding.DecodedLen(len(*a.Content)) > c.individual+2 {
			return nil, nil, "ATTACHMENT_TOO_LARGE"
		}
		data, err := base64.StdEncoding.Strict().DecodeString(*a.Content)
		if err != nil {
			return nil, nil, "INVALID_BASE64"
		}
		if len(data) > c.individual {
			return nil, nil, "ATTACHMENT_TOO_LARGE"
		}
		total += len(data)
		if total > c.total {
			return nil, nil, "ATTACHMENTS_LIMIT_EXCEEDED"
		}
		kind := a.MimeType
		if kind == "" {
			if dot := strings.LastIndex(a.Filename, "."); dot >= 0 {
				kind = mime.TypeByExtension(a.Filename[dot:])
			}
			if kind == "" {
				kind = "application/octet-stream"
			}
		}
		media, _, err := mime.ParseMediaType(kind)
		if err != nil || !strings.Contains(media, "/") || unsafe(kind) {
			return nil, nil, "INVALID_ATTACHMENT"
		}
		disposition := "attachment"
		if a.Inline {
			disposition = "inline"
		}
		h := textproto.MIMEHeader{"Content-Type": {kind}, "Content-Disposition": {mime.FormatMediaType(disposition, map[string]string{"filename": a.Filename})}, "Content-Transfer-Encoding": {"base64"}}
		if a.Inline {
			h.Set("Content-ID", fmt.Sprintf("<att%d>", i))
		}
		p, _ := mixed.CreatePart(h)
		encode(p, data)
	}
	mixed.Close()
	out.Write(content.Bytes())
	if out.Len() > c.message {
		return nil, nil, "MESSAGE_TOO_LARGE"
	}
	return out.Bytes(), recipients, ""
}
func encode(w io.Writer, b []byte) {
	v := base64.StdEncoding.EncodeToString(b)
	for len(v) > 76 {
		fmt.Fprint(w, v[:76], "\r\n")
		v = v[76:]
	}
	fmt.Fprint(w, v, "\r\n")
}
func smtpFailure(code, stage string, err error) string {
	var response *textproto.Error
	if errors.As(err, &response) {
		slog.Warn(code, "stage", stage, "smtp_status", response.Code)
	} else {
		slog.Warn(code, "stage", stage)
	}
	return code
}

func (s *server) send(data []byte, recipients []string) string {
	c := s.c
	addr := net.JoinHostPort(c.host, strconv.Itoa(c.smtpPort))
	tlsConfig := &tls.Config{ServerName: c.host, MinVersion: tls.VersionTLS12}
	if caPath := os.Getenv("SMTP_CA_FILE"); caPath != "" {
		pem, err := os.ReadFile(caPath)
		if err != nil {
			return "SMTP_CONNECTION_FAILED"
		}
		roots, err := x509.SystemCertPool()
		if err != nil {
			return "SMTP_CONNECTION_FAILED"
		}
		if !roots.AppendCertsFromPEM(pem) {
			return "SMTP_CONNECTION_FAILED"
		}
		tlsConfig.RootCAs = roots
	}
	d := &net.Dialer{Timeout: time.Duration(c.timeout) * time.Second}
	ctx, cancel := context.WithTimeout(context.Background(), time.Duration(c.timeout)*time.Second)
	defer cancel()
	conn, err := d.DialContext(ctx, "tcp", addr)
	if err != nil {
		return "SMTP_CONNECTION_FAILED"
	}
	defer conn.Close()
	conn.SetDeadline(time.Now().Add(time.Duration(c.timeout) * time.Second))
	if c.security == "ssl" {
		t := tls.Client(conn, tlsConfig)
		if t.HandshakeContext(ctx) != nil {
			return "SMTP_CONNECTION_FAILED"
		}
		conn = t
	}
	client, err := smtp.NewClient(conn, c.host)
	if err != nil {
		return "SMTP_CONNECTION_FAILED"
	}
	defer client.Close()
	if c.security == "starttls" {
		if err = client.StartTLS(tlsConfig); err != nil {
			return smtpFailure("SMTP_CONNECTION_FAILED", "starttls", err)
		}
	}
	if c.user != "" {
		if err = client.Auth(smtp.PlainAuth("", c.user, c.password, c.host)); err != nil {
			return smtpFailure("SMTP_AUTH_FAILED", "authentication", err)
		}
	}
	if ok, size := client.Extension("SIZE"); ok {
		if n, e := strconv.Atoi(size); e == nil && n > 0 && len(data) > n {
			return "MESSAGE_TOO_LARGE"
		}
	}
	if err = client.Mail(c.from); err != nil {
		return smtpFailure("SMTP_REJECTED", "mail_from", err)
	}
	accepted := 0
	for _, r := range recipients {
		if err = client.Rcpt(r); err == nil {
			accepted++
		} else {
			smtpFailure("SMTP_RECIPIENT_REJECTED", "rcpt_to", err)
		}
	}
	if accepted == 0 {
		return "SMTP_REJECTED"
	}
	if accepted != len(recipients) {
		return "SMTP_PARTIAL_ACCEPTANCE"
	}
	w, err := client.Data()
	if err != nil {
		return smtpFailure("SMTP_REJECTED", "data", err)
	}
	if _, err = w.Write(data); err != nil {
		return "SMTP_DELIVERY_UNKNOWN"
	}
	if err = w.Close(); err != nil {
		if _, ok := err.(*textproto.Error); ok {
			return "SMTP_REJECTED"
		}
		return "SMTP_DELIVERY_UNKNOWN"
	}
	return ""
}

const schema = `{"type":"object","properties":{"sign":{"type":"boolean"},"encrypt":{"type":"boolean"},"to":{"type":"array","items":{"type":"string"},"minItems":1},"cc":{"type":"array","items":{"type":"string"}},"bcc":{"type":"array","items":{"type":"string"}},"subject":{"type":"string"},"fromName":{"type":"string","description":"Optional sender display name."},"body":{"type":"string"},"htmlBody":{"type":"string"},"attachments":{"type":"array","items":{"type":"object","properties":{"filename":{"type":"string"},"content":{"type":"string","description":"Base64-encoded file content."},"mimeType":{"type":"string"},"inline":{"type":"boolean","default":false}},"required":["filename","content"],"additionalProperties":false}}},"required":["to","subject"],"anyOf":[{"required":["body"]},{"required":["htmlBody"]}],"additionalProperties":false}`

type rpcRequest struct {
	JSONRPC string
	ID      json.RawMessage
	Method  string
	Params  json.RawMessage
}

func (s *server) http(w http.ResponseWriter, r *http.Request) {
	if r.Method == http.MethodGet && r.URL.Path == "/skill.md" {
		w.Header().Set("Content-Type", "text/markdown; charset=utf-8")
		io.WriteString(w, skill)
		return
	}
	certRequest := s.c.public && r.URL.Path == "/certificate.cer" && r.Method == "GET"
	if r.URL.Path != "/mcp" && !certRequest {
		http.NotFound(w, r)
		return
	}
	openCert := certRequest && os.Getenv("CERTIFICATE_REQUIRE_AUTH") == "false"
	if !openCert && subtle.ConstantTimeCompare([]byte(r.Header.Get("Authorization")), []byte("Bearer "+s.c.token)) != 1 {
		w.Header().Set("WWW-Authenticate", "Bearer")
		http.Error(w, "Unauthorized", 401)
		return
	}
	if r.Header.Get("Origin") != "" {
		http.Error(w, "Forbidden", 403)
		return
	}
	if certRequest {
		w.Header().Set("Cache-Control", "no-store")
		b := s.c.publicDER()
		if b == nil {
			http.NotFound(w, r)
			return
		}
		w.Header().Set("Content-Type", "application/pkix-cert")
		w.Write(b)
		return
	}
	if r.Method != http.MethodPost {
		w.Header().Set("Allow", "POST")
		http.Error(w, "Method not allowed", 405)
		return
	}
	if mt, _, _ := mime.ParseMediaType(r.Header.Get("Content-Type")); mt != "application/json" {
		http.Error(w, "Unsupported media type", 415)
		return
	}
	body, err := io.ReadAll(http.MaxBytesReader(w, r.Body, int64(s.c.request)))
	if err != nil {
		http.Error(w, "Request too large", 413)
		return
	}
	var req rpcRequest
	w.Header().Set("Content-Type", "application/json")
	reply := func(result any, code int, msg string) {
		response := map[string]any{"jsonrpc": "2.0", "id": req.ID}
		if code != 0 {
			response["error"] = map[string]any{"code": code, "message": msg}
		} else {
			response["result"] = result
		}
		json.NewEncoder(w).Encode(response)
	}
	if json.Unmarshal(body, &req) != nil {
		reply(nil, -32700, "Parse error")
		return
	}
	if req.JSONRPC != "2.0" || req.Method == "" {
		reply(nil, -32600, "Invalid request")
		return
	}
	if version := r.Header.Get("Mcp-Protocol-Version"); version == "2026-07-28" {
		var p struct {
			Meta map[string]any `json:"_meta"`
		}
		if r.Header.Get("Mcp-Method") != req.Method || json.Unmarshal(req.Params, &p) != nil || p.Meta["io.modelcontextprotocol/protocolVersion"] != version {
			reply(nil, -32600, "Invalid protocol metadata")
			return
		}
	}
	if req.Method == "notifications/initialized" {
		w.WriteHeader(202)
		return
	}
	if len(req.ID) == 0 {
		w.WriteHeader(202)
		return
	}
	switch req.Method {
	case "initialize":
		caps := obj{"tools": obj{}}
		reply(map[string]any{"protocolVersion": "2025-11-25", "capabilities": caps, "serverInfo": map[string]string{"name": "smtp-mcp", "version": "0.1.0"}}, 0, "")
	case "ping":
		reply(map[string]any{}, 0, "")
	case "tools/list":
		reply(map[string]any{"tools": []any{map[string]any{"name": "send_message", "description": "Send an email via SMTP with optional attachments to allowed recipients.", "inputSchema": json.RawMessage(schema)}}}, 0, "")
	case "tools/call":
		var p struct {
			Name      string
			Arguments json.RawMessage
			Meta      json.RawMessage `json:"_meta"`
		}
		if strict(req.Params, &p) != nil || p.Name != "send_message" || (r.Header.Get("Mcp-Protocol-Version") == "2026-07-28" && r.Header.Get("Mcp-Name") != p.Name) {
			reply(nil, -32602, "Invalid tool parameters")
			return
		}
		var msg message
		code := ""
		if strict(p.Arguments, &msg) != nil {
			code = "INVALID_MESSAGE"
		} else {
			data, recipients, problem := s.prepare(msg)
			code = problem
			// Reserve before S/MIME so failed protection attempts also consume quota.
			if code == "" && !s.reserve() {
				code = "RATE_LIMIT_EXCEEDED"
			}
			if code == "" {
				batch, problem := s.c.protect(msg, data, recipients)
				code = problem
				if code == "" {
					for n, d := range batch {
						if code = s.send(d.raw, d.recipients); code != "" {
							if n > 0 {
								code = "SMTP_PARTIAL_ACCEPTANCE"
							}
							break
						}
					}
				}
			}
		}
		result := "SMTP server accepted message."
		if code != "" {
			slog.Warn(code)
			descriptions := map[string]string{
				"SMIME_DISABLED":          "Requested S/MIME function disabled. Nothing sent.",
				"SMIME_SIGNER_INVALID":    "Check sender certificate, address, validity and signing usage.",
				"SMIME_RECIPIENT_MISSING": "Import a certificate for every To, Cc and Bcc address. Nothing sent.",
				"SMIME_RECIPIENT_INVALID": "Check all recipient certificates, their usage, expiry and addresses.",
				"SMIME_SIGN_FAILED":       "Check signing key. Nothing sent.",
				"SMIME_ENCRYPT_FAILED":    "Encryption failed. Nothing sent.",
				"INVALID_MESSAGE":         "The message is invalid.", "INVALID_RECIPIENT": "A recipient address is invalid.",
				"RECIPIENT_NOT_ALLOWED": "A recipient is not permitted by the server policy.",
				"TOO_MANY_RECIPIENTS":   "The recipient limit was exceeded.", "INVALID_BASE64": "An attachment is not valid Base64.",
				"INVALID_ATTACHMENT": "An attachment is invalid.", "ATTACHMENT_TOO_LARGE": "An attachment exceeds the size limit.",
				"ATTACHMENTS_LIMIT_EXCEEDED": "The attachment count or total size limit was exceeded.",
				"MESSAGE_TOO_LARGE":          "The message exceeds the size limit.", "RATE_LIMIT_EXCEEDED": "The hourly sending limit was reached.",
				"SMTP_CONNECTION_FAILED": "The SMTP connection or TLS verification failed.",
				"SMTP_AUTH_FAILED":       "SMTP authentication failed.", "SMTP_REJECTED": "The SMTP server rejected the message.",
				"SMTP_PARTIAL_ACCEPTANCE": "The SMTP server accepted only some recipients.",
				"SMTP_DELIVERY_UNKNOWN":   "The SMTP acceptance status is unknown.",
			}
			description := descriptions[code]
			if description == "" {
				description = "The request failed."
			}
			result = code + ": " + description
			if code == "SMTP_PARTIAL_ACCEPTANCE" || code == "SMTP_DELIVERY_UNKNOWN" {
				result += " Do not automatically retry."
			}
		} else {
			slog.Info("MAIL_ACCEPTED")
		}
		response := obj{"isError": code != "", "content": []any{obj{"type": "text", "text": result}}}
		if code == "" {
			response["structuredContent"] = obj{"signed": msg.Sign || s.c.signMode == "required", "encrypted": msg.Encrypt || s.c.encryptMode == "required"}
		}
		reply(response, 0, "")
	default:
		reply(nil, -32601, "Method not found")
	}
}
func main() {
	preparePlatform()
	if len(os.Args) > 1 {
		if e := admin(os.Args[1:]); e != nil {
			fmt.Fprintln(os.Stderr, e)
			os.Exit(1)
		}
		return
	}
	c := load()
	if err := c.initTrusted(); err != nil {
		slog.Error("SMIME_TRUSTED_DIR", "error", err)
		os.Exit(1)
	}
	if err := ensureIdentity(c.from); err != nil {
		slog.Error("S/MIME", "error", err)
		os.Exit(1)
	}
	if err := syncPublic(); err != nil {
		slog.Warn("Öffentliche Zertifikatskopie prüfen", "error", err)
	}
	s := &server{c: c}
	server := &http.Server{Addr: ":" + c.port, Handler: http.HandlerFunc(s.http), ReadHeaderTimeout: 5 * time.Second, ReadTimeout: 60 * time.Second, WriteTimeout: time.Duration(c.timeout+90) * time.Second, IdleTimeout: 30 * time.Second}
	slog.Info("SERVER_STARTED")
	if err := serveHTTP(server, func() string {
		return fmt.Sprintf("SMTP %s   |   Port %d\nVerbindung erst beim Versand\nSignatur %s   |   Verschlüsselung %s", c.security, c.smtpPort, c.signMode, c.encryptMode)
	}, nil, nil); err != nil {
		slog.Error("SERVER_FAILED")
		os.Exit(1)
	}
}
