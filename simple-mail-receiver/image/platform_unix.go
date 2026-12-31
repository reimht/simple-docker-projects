//go:build !windows

package main

import (
	"context"
	"net/http"
	"os"
	"os/exec"
	"syscall"
)

func preparePlatform() { syscall.Umask(0077) }
func serveHTTP(s *http.Server, status func() string, start func(), stop func()) error {
	if start != nil {
		go start()
	}
	return s.ListenAndServe()
}
func openssl(ctx context.Context, args ...string) *exec.Cmd {
	cmd := exec.CommandContext(ctx, "openssl", args...)
	cmd.Env = []string{"PATH=/usr/bin:/bin"}
	return cmd
}
func syncDir(p string) error {
	f, e := os.Open(p)
	if e != nil {
		return e
	}
	defer f.Close()
	return f.Sync()
}
func freeDisk(dir string) (int64, error) {
	var st syscall.Statfs_t
	err := syscall.Statfs(dir, &st)
	return int64(st.Bavail) * int64(st.Bsize), err
}
