package main

import (
	"encoding/json"
	"net/http/httptest"
	"strings"
	"sync"
	"testing"
)

func TestAllowlist(t *testing.T) {
	c := config{allowed: []string{"person@example.test", "*@allowed.test"}}
	for _, tc := range []struct {
		address string
		allowed bool
	}{
		{"person@example.test", true}, {"Person@example.test", false}, {"x@ALLOWED.test", true}, {"x@sub.allowed.test", false}, {"x@allowed.test.evil", false},
	} {
		if got := c.permits(tc.address); got != tc.allowed {
			t.Errorf("permits(%q) = %v", tc.address, got)
		}
	}
}

func TestConcurrentRateLimit(t *testing.T) {
	s := server{c: config{rate: 10}}
	var wg sync.WaitGroup
	var mu sync.Mutex
	accepted := 0
	for i := 0; i < 100; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			if s.reserve() {
				mu.Lock()
				accepted++
				mu.Unlock()
			}
		}()
	}
	wg.Wait()
	if accepted != 10 {
		t.Fatalf("accepted %d", accepted)
	}
}

func TestMissingAttachmentContent(t *testing.T) {
	var m message
	if err := json.Unmarshal([]byte(`{"to":["test@example.test"],"subject":"s","body":"b","attachments":[{"filename":"a"}]}`), &m); err != nil {
		t.Fatal(err)
	}
	s := server{c: config{allowed: []string{"*@example.test"}, recipients: 5, attachments: 5, individual: 1024, total: 1024, message: 4096}}
	if _, _, code := s.prepare(m); code != "INVALID_ATTACHMENT" {
		t.Fatalf("got %s", code)
	}
}

func TestMessageLimits(t *testing.T) {
	subject, body, content := "s", "b", "YWFhYQ=="
	base := message{To: []string{"test@example.test"}, Subject: &subject, Body: &body}
	c := config{allowed: []string{"*@example.test"}, recipients: 1, attachments: 1, individual: 3, total: 3, message: 4096}
	tests := []struct {
		name    string
		message message
		config  config
		want    string
	}{
		{"too many recipients", message{To: []string{"test@example.test", "other@example.test"}, Subject: &subject, Body: &body}, c, "TOO_MANY_RECIPIENTS"},
		{"large attachment", message{To: base.To, Subject: &subject, Body: &body, Attachments: []attachment{{Filename: "a", Content: &content}}}, c, "ATTACHMENT_TOO_LARGE"},
		{"too many attachments", message{To: base.To, Subject: &subject, Body: &body, Attachments: []attachment{{Filename: "a", Content: &content}, {Filename: "b", Content: &content}}}, c, "ATTACHMENTS_LIMIT_EXCEEDED"},
	}
	for _, test := range tests {
		t.Run(test.name, func(t *testing.T) {
			s := server{c: test.config}
			_, _, got := s.prepare(test.message)
			if got != test.want {
				t.Fatalf("got %s, want %s", got, test.want)
			}
		})
	}
}

func TestRateBeforeSMIME(t *testing.T) {
	t.Setenv("DATA_DIR", t.TempDir())
	s := server{c: config{token: "test", rate: 1, signMode: "required", allowed: []string{"ok@example.test"}, recipients: 1, message: 4096, request: 4096}}
	for _, want := range []string{"SMIME_SIGNER_INVALID", "RATE_LIMIT_EXCEEDED"} {
		q := httptest.NewRequest("POST", "/mcp", strings.NewReader(`{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"send_message","arguments":{"to":["ok@example.test"],"subject":"test","body":"test"}}}`))
		q.Header.Set("Authorization", "Bearer test")
		q.Header.Set("Content-Type", "application/json")
		w := httptest.NewRecorder()
		s.http(w, q)
		if !strings.Contains(w.Body.String(), want) {
			t.Fatalf("expected %s, got %s", want, w.Body.String())
		}
	}
}
