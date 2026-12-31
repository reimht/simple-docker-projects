package main

import (
	"bufio"
	"bytes"
	"encoding/base64"
	"encoding/json"
	"fmt"
	"golang.org/x/net/html/charset"
	"io"
	"mime"
	"mime/multipart"
	"mime/quotedprintable"
	"net/mail"
	"net/textproto"
	"os"
	"path/filepath"
	"strings"
	"unicode"
)

type attachment struct {
	ID   string `json:"id"`
	Name string `json:"name"`
	Type string `json:"content_type"`
	Size int    `json:"size"`
	Data string `json:"base64,omitempty"`
	raw  []byte
}
type message struct {
	ID       string `json:"id"`
	From     string `json:"from"`
	Subject  string `json:"subject"`
	Received string `json:"received_at"`
	Security
	Text        string       `json:"text,omitempty"`
	HTML        string       `json:"html,omitempty"`
	Attachments []attachment `json:"attachments"`
}

func header(raw []byte) (textproto.MIMEHeader, *bufio.Reader, error) {
	r := bufio.NewReader(bytes.NewReader(raw))
	h, e := textproto.NewReader(r).ReadMIMEHeader()
	return h, r, e
}
func sender(raw []byte) string {
	h, _, e := header(raw)
	if e != nil || len(h.Values("From")) != 1 {
		return ""
	}
	a, e := mail.ParseAddress(h.Get("From"))
	if e != nil || !valid(a.Address) {
		return ""
	}
	return a.Address
}
func clean(s string) string {
	var b strings.Builder
	for _, c := range s {
		if b.Len() > 115 {
			break
		}
		if unicode.IsLetter(c) || unicode.IsDigit(c) || strings.ContainsRune("._-", c) {
			b.WriteRune(c)
		} else {
			b.WriteByte('_')
		}
	}
	name := strings.Trim(b.String(), ".")
	if name == "" {
		return "attachment.bin"
	}
	return name
}
func (c config) parse(id, received string, raw []byte) (*message, string) {
	h, r, e := header(raw)
	if e != nil {
		return nil, "MIME_INVALID"
	}
	m := &message{ID: id, From: sender(raw), Received: received, Security: Security{Signature: "unsigned", Trust: "none"}, Attachments: []attachment{}}
	dec := mime.WordDecoder{CharsetReader: charset.NewReaderLabel}
	m.Subject, _ = dec.DecodeHeader(h.Get("Subject"))
	count, total := 0, 0
	entity := raw
	var part func(textproto.MIMEHeader, io.Reader, int) string
	part = func(h textproto.MIMEHeader, r io.Reader, depth int) string {
		count++
		if depth > 20 || count > 500 {
			return "MIME_INVALID"
		}
		ct := h.Get("Content-Type")
		if ct == "" {
			ct = "text/plain"
		}
		typ, params, err := mime.ParseMediaType(ct)
		if err != nil {
			return "MIME_INVALID"
		}
		disp, dp, _ := mime.ParseMediaType(h.Get("Content-Disposition"))
		name := dp["filename"]
		if name == "" {
			name = params["name"]
		}
		switch strings.ToLower(h.Get("Content-Transfer-Encoding")) {
		case "base64":
			r = base64.NewDecoder(base64.StdEncoding, r)
		case "quoted-printable":
			r = quotedprintable.NewReader(r)
		case "", "8bit", "7bit", "binary":
		default:
			return "MIME_INVALID"
		}
		if typ == "multipart/signed" && (strings.EqualFold(params["protocol"], "application/pkcs7-signature") || strings.EqualFold(params["protocol"], "application/x-pkcs7-signature")) && depth == 0 {
			if !c.smime {
				return "SMIME_DISABLED"
			}
			inner, code := c.verify(m, entity, true)
			if code != "" {
				return code
			}
			sub, b, e := header(inner)
			if e != nil {
				return "MIME_INVALID"
			}
			return part(sub, b, depth+1)
		}
		if strings.HasPrefix(typ, "multipart/") {
			mr := multipart.NewReader(r, params["boundary"])
			for {
				p, e := mr.NextRawPart()
				if e == io.EOF {
					return ""
				}
				if e != nil {
					return "MIME_INVALID"
				}
				if code := part(p.Header, p, depth+1); code != "" {
					return code
				}
			}
		}
		body, e := io.ReadAll(io.LimitReader(r, int64(c.maxSize)+1))
		if e != nil {
			return "MIME_INVALID"
		}
		if len(body) > c.maxSize {
			return "MESSAGE_TOO_LARGE"
		}
		if typ == "application/pkcs7-mime" || typ == "application/x-pkcs7-mime" {
			if !c.smime {
				return "SMIME_DISABLED"
			}
			var inner []byte
			if strings.EqualFold(params["smime-type"], "signed-data") {
				if depth != 0 {
					return "SMIME_NESTED"
				}
				var code string
				inner, code = c.verify(m, body, false)
				if code != "" {
					return code
				}
			} else {
				if depth != 0 || m.Encrypted {
					return "SMIME_NESTED"
				}
				var code string
				inner, code = decrypt(body)
				if code != "" {
					return code
				}
				m.Encrypted = true
				entity = inner
				sub, b, err := header(inner)
				if err != nil {
					return "MIME_INVALID"
				}
				return part(sub, b, 0)
			}
			sub, b, e := header(inner)
			if e != nil {
				return "MIME_INVALID"
			}
			return part(sub, b, depth+1)
		}
		if typ == "application/pkcs7-signature" || typ == "application/x-pkcs7-signature" {
			return ""
		}
		if name == "" && disp != "attachment" && (typ == "text/plain" || typ == "text/html") {
			if cs := params["charset"]; cs != "" && !strings.EqualFold(cs, "utf-8") && !strings.EqualFold(cs, "us-ascii") {
				d, e := charset.NewReaderLabel(cs, bytes.NewReader(body))
				if e != nil {
					return "MIME_INVALID"
				}
				body, e = io.ReadAll(io.LimitReader(d, int64(c.maxSize)+1))
				if e != nil {
					return "MIME_INVALID"
				}
			}
			total += len(body)
			if total > c.maxSize {
				return "MESSAGE_TOO_LARGE"
			}
			if typ == "text/plain" {
				m.Text += string(body)
			} else {
				m.HTML += string(body)
			}
			return ""
		}
		if len(body) > c.maxAttach {
			return "ATTACHMENT_TOO_LARGE"
		}
		if len(m.Attachments) >= c.maxParts {
			return "ATTACHMENT_LIMIT_EXCEEDED"
		}
		i := fmt.Sprintf("%03d", len(m.Attachments)+1)
		m.Attachments = append(m.Attachments, attachment{ID: i, Name: i + "-" + clean(name), Type: typ, Size: len(body), raw: body})
		return ""
	}
	if code := part(h, r, 0); code != "" {
		return nil, code
	}
	if c.sigMode == "require" && m.Signature != "valid" {
		return nil, "SMIME_UNSIGNED"
	}
	if !m.Encrypted && !c.plain {
		return nil, "UNENCRYPTED"
	}
	return m, ""
}
func (r *receiver) folderOf(id string) string { return filepath.Join(r.dir, "messages", id) }
func (r *receiver) save(m *message, raw []byte) error {
	parent := filepath.Join(r.dir, "messages")
	tmp, e := os.MkdirTemp(parent, ".incoming-")
	if e != nil {
		return e
	}
	defer os.RemoveAll(tmp)
	files := map[string][]byte{}
	if r.original {
		files["original.eml"] = raw
	}
	if m.Text != "" {
		files["message.txt"] = []byte(m.Text)
	}
	if m.HTML != "" {
		files["message.html"] = []byte(m.HTML)
	}
	if len(m.Attachments) > 0 {
		if e = os.Mkdir(filepath.Join(tmp, "attachments"), 0700); e != nil {
			return e
		}
		for _, a := range m.Attachments {
			files[filepath.Join("attachments", a.Name)] = a.raw
		}
	}
	meta := *m
	meta.Text = ""
	meta.HTML = ""
	b, e := json.MarshalIndent(meta, "", "  ")
	if e != nil {
		return e
	}
	files["metadata.json"] = b
	var need int64
	for _, v := range files {
		need += int64(len(v))
	}
	if !r.space(need) {
		return noSpace
	}
	for k, v := range files {
		if e = atomic(filepath.Join(tmp, k), v); e != nil {
			return e
		}
	}
	if e = os.Rename(tmp, r.folderOf(m.ID)); e != nil {
		return e
	}
	return syncDir(parent)
}
func (r *receiver) load(id string, all bool, part ...string) (message, error) {
	var m message
	root, e := os.OpenRoot(r.folderOf(id))
	if e != nil {
		return m, e
	}
	defer root.Close()
	b, e := root.ReadFile("metadata.json")
	if e != nil {
		return m, e
	}
	if e = json.Unmarshal(b, &m); e != nil {
		return m, e
	}
	if len(part) == 0 {
		for name, ptr := range map[string]*string{"message.txt": &m.Text, "message.html": &m.HTML} {
			b, e = root.ReadFile(name)
			if e != nil && !os.IsNotExist(e) {
				return m, e
			}
			*ptr = string(b)
		}
	}
	if all {
		for i, a := range m.Attachments {
			if len(part) > 0 && a.ID != part[0] {
				continue
			}
			data, e := root.ReadFile(filepath.Join("attachments", a.Name))
			if e != nil {
				return m, e
			}
			m.Attachments[i].Data = base64.StdEncoding.EncodeToString(data)
		}
	}
	return m, nil
}
