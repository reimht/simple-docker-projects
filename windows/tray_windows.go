package main

import (
	"os"
	"path/filepath"
	"runtime"
	"syscall"
	winptr "unsafe"
)

var user = syscall.NewLazyDLL(filepath.Join(os.Getenv("SystemRoot"), "System32", "user32.dll"))
var notify = syscall.NewLazyDLL(filepath.Join(os.Getenv("SystemRoot"), "System32", "shell32.dll")).NewProc("Shell_NotifyIconW")

func call(name string, args ...uintptr) uintptr {
	r, _, _ := user.NewProc(name).Call(args...)
	return r
}
func wide(s string) *uint16 { p, _ := syscall.UTF16PtrFromString(s); return p }
func dialog(s string) {
	user.NewProc("MessageBoxW").Call(0, uintptr(winptr.Pointer(wide(s))), uintptr(winptr.Pointer(wide(title))), 0x10040)
}

// Win32 WNDCLASSW, NOTIFYICONDATAW und MSG (x64).
type windowClass struct {
	style                                    uint32
	callback                                 uintptr
	classExtra, windowExtra                  int32
	instance, icon, cursor, background, menu uintptr
	name                                     *uint16
}
type iconData struct {
	size               uint32
	window             uintptr
	id, flags, message uint32
	icon               uintptr
	tip                [128]uint16
	state, mask        uint32
	info               [256]uint16
	version            uint32
	caption            [64]uint16
	infoFlags          uint32
	guid               [16]byte
	balloon            uintptr
}
type winMessage struct {
	window    uintptr
	code      uint32
	w, l      uintptr
	timestamp uint32
	x, y      int32
	private   uint32
}

func menu(h uintptr) uintptr {
	m := call("CreatePopupMenu")
	defer call("DestroyMenu", m)
	for i, label := range []string{"Status", "Konfiguration öffnen", "Beenden"} {
		user.NewProc("AppendMenuW").Call(m, 0, uintptr(i+1), uintptr(winptr.Pointer(wide(label))))
	}
	var pt [2]int32
	user.NewProc("GetCursorPos").Call(uintptr(winptr.Pointer(&pt)))
	call("SetForegroundWindow", h)
	choice := call("TrackPopupMenu", m, 0x102, uintptr(pt[0]), uintptr(pt[1]), 0, h, 0)
	call("PostMessageW", h, 0, 0, 0)
	return choice
}

func tray(status func() string, start func()) {
	runtime.LockOSThread()
	defer runtime.UnlockOSThread()
	const callback = 0x8001
	restart, _, _ := user.NewProc("RegisterWindowMessageW").Call(uintptr(winptr.Pointer(wide("TaskbarCreated"))))
	data := &iconData{id: 1, flags: 7, message: callback, icon: call("LoadIconW", 0, 32516)}
	data.size = uint32(winptr.Sizeof(*data))
	tip, _ := syscall.UTF16FromString(title)
	copy(data.tip[:127], tip)
	icon := func(action uintptr) bool {
		ok, _, _ := notify.Call(action, uintptr(winptr.Pointer(data)))
		return ok != 0
	}
	active := false
	proc := func(h, msg, w, l uintptr) uintptr {
		if restart != 0 && msg == restart {
			icon(0)
			return 0
		}
		if msg == 0x10 {
			call("PostQuitMessage", 0)
			return 0
		}
		if msg != callback {
			return call("DefWindowProcW", h, msg, w, l)
		}
		if active {
			return 0
		}
		active = true
		defer func() { active = false }()
		var choice uintptr
		switch l {
		case 0x202:
			choice = 1 // WM_LBUTTONUP
		case 0x205:
			choice = menu(h) // WM_RBUTTONUP
		}
		switch choice {
		case 1:
			dialog(status())
		case 2:
			edit()
		case 3:
			call("PostQuitMessage", 0)
		}
		return 0
	}
	instance, _, _ := syscall.NewLazyDLL("kernel32.dll").NewProc("GetModuleHandleW").Call(0)
	wc := windowClass{callback: syscall.NewCallback(proc), instance: instance, name: wide(title)}
	atom, _, _ := user.NewProc("RegisterClassW").Call(uintptr(winptr.Pointer(&wc)))
	if atom == 0 {
		fail("Fensterklasse nicht verfügbar.")
	}
	data.window = call("CreateWindowExW", 0, atom, 0, 0, 0, 0, 0, 0, 0, 0, instance, 0)
	if data.window == 0 || !icon(0) {
		fail("Windows-Infobereich nicht erreichbar.")
	}
	defer call("DestroyWindow", data.window)
	defer icon(2)
	if start != nil {
		go start()
	}
	var m winMessage
	for {
		n, _, _ := user.NewProc("GetMessageW").Call(uintptr(winptr.Pointer(&m)), 0, 0, 0)
		if int32(n) <= 0 {
			return
		}
		user.NewProc("DispatchMessageW").Call(uintptr(winptr.Pointer(&m)))
	}
}
