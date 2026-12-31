package main

import (
	"bytes"
	"testing"
	winptr "unsafe"
)

func TestWindows(t *testing.T) {
	if winptr.Sizeof(iconData{}) != 976 || winptr.Sizeof(windowClass{}) != 72 || winptr.Sizeof(winMessage{}) != 48 {
		t.Fatal("Win32 layout")
	}
	if e := notify.Find(); e != nil {
		t.Fatal(e)
	}
	if n, e := freeDisk(t.TempDir()); n <= 0 || e != nil {
		t.Fatal(n, e)
	}
	out, e := ssl(nil, "version")
	if e != nil || !bytes.HasPrefix(out, []byte("OpenSSL 4.1.1 ")) {
		t.Fatal(string(out), e)
	}
}
