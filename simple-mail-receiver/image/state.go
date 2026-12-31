package main

import (
	"bytes"
	"encoding/json"
	"fmt"
	bolt "go.etcd.io/bbolt"
	"log"
	"os"
	"time"
)

type item struct {
	LastFetch      int64  `json:"last_successful_fetch,omitempty"`
	From           string `json:"from,omitempty"`
	Received       string `json:"received_at,omitempty"`
	HasAttachments bool   `json:"has_attachments"`
	*Security
	LocalDeleteAt  int64    `json:"local_delete_at,omitempty"`
	RemoteDeleteAt int64    `json:"imap_delete_at,omitempty"`
	ID             string   `json:"id"`
	UID            uint32   `json:"uid,omitempty"`
	Validity       uint32   `json:"uidvalidity,omitempty"`
	Stage          string   `json:"stage"`
	At             int64    `json:"delivered_at,omitempty"`
	Read           bool     `json:"read,omitempty"`
	Deleted        bool     `json:"deleted,omitempty"`
	Removed        bool     `json:"removed,omitempty"`
	Failure        *problem `json:"error,omitempty"`
}
type problem struct {
	Code         string `json:"code"`
	Message      string `json:"message"`
	Suggestion   string `json:"suggestion"`
	Attempts     int    `json:"attempts"`
	Next         int64  `json:"next_retry,omitempty"`
	At           int64  `json:"occurred_at"`
	Notification string `json:"notification,omitempty"`
}

var details = map[string][2]string{
	"STORAGE_LIMIT":             {"Zu wenig freier Speicher, Datenlimit erreicht oder Messung fehlgeschlagen.", "/status, Dateirechte und Speichergrenzen prüfen. Nachricht bleibt im Postfach."},
	"IMAP_AUTH_FAILED":          {"Anmeldung abgelehnt.", "IMAP-Benutzer, Passwort und Freigabe für IMAP prüfen."},
	"IMAP_TLS_FAILED":           {"TLS-Zertifikat nicht vertrauenswürdig.", "IMAP_HOST, Zertifikatskette und IMAP_CA_FILE prüfen."},
	"IMAP_CONNECTION_FAILED":    {"Keine sichere IMAP-Verbindung.", "DNS, Port und Erreichbarkeit prüfen."},
	"IMAP_FOLDER_FAILED":        {"Ordner oder UIDVALIDITY nicht verfügbar.", "Ordnername und IMAP-Berechtigungen prüfen."},
	"IMAP_SEARCH_FAILED":        {"Suche im Postfach fehlgeschlagen.", "Verbindung und Suchrechte prüfen."},
	"IMAP_IDLE_FAILED":          {"IDLE getrennt oder nicht unterstützt.", "IDLE-Fähigkeit des Servers prüfen oder Intervall aktivieren."},
	"IMAP_FETCH_FAILED":         {"Nachricht unvollständig oder nicht erreichbar.", "UID und Serververbindung prüfen."},
	"UIDVALIDITY_CHANGED":       {"Der Server hat die UID-Gültigkeit geändert.", "Keine Löschung mit alten Kennungen. Bestand manuell abgleichen."},
	"SMIME_UNSIGNED":            {"Signatur fehlt.", "Gesamte Nachricht mit S/MIME signieren lassen."},
	"SMIME_INVALID":             {"Signatur ungültig oder mehrdeutig.", "Unveränderte Nachricht mit einem Signierer anfordern."},
	"SMIME_SENDER_MISMATCH":     {"Absender passt nicht zum Zertifikat.", "From und E-Mail-Adresse im Zertifikat prüfen."},
	"SMIME_UNTRUSTED":           {"Signatur ohne vertrauenswürdiges Absenderzertifikat.", "Laufzeit, Verwendungszweck, CA-Kette und hinterlegten Fingerabdruck prüfen."},
	"SMIME_VERIFY_FAILED":       {"Signierte Nachricht nicht lesbar.", "CMS-Format, eingebettetes Zertifikat und temporären Speicher prüfen."},
	"SMIME_NO_KEY":              {"Kein privater Empfängerschlüssel installiert.", "Passendes Schlüsselpaar lokal importieren und retry ausführen."},
	"SMIME_DECRYPTION_FAILED":   {"Kein lokaler Schlüssel konnte den CMS-Umschlag öffnen.", "Empfängerzertifikat, alte Schlüssel und Integrität der Nachricht prüfen."},
	"SMIME_DISABLED":            {"S/MIME ist deaktiviert.", "SMIME_ENABLED und Schlüsselbestand prüfen."},
	"SMIME_NESTED":              {"Verschachtelte Verschlüsselung nicht unterstützt.", "Nachricht als einzelne S/MIME-Mail senden lassen."},
	"UNENCRYPTED":               {"Unverschlüsselte Mail nicht zugelassen.", "Absender um S/MIME-Verschlüsselung bitten."},
	"MIME_INVALID":              {"MIME-Inhalt ließ sich nicht vollständig dekodieren.", "Zeichensatz, Kodierung und MIME-Grenzen prüfen."},
	"MESSAGE_TOO_LARGE":         {"Nachricht überschreitet das Limit.", "MAX_MESSAGE_SIZE_MB prüfen."},
	"ATTACHMENT_TOO_LARGE":      {"Anhang überschreitet das Limit.", "MAX_ATTACHMENT_SIZE_MB prüfen."},
	"ATTACHMENT_LIMIT_EXCEEDED": {"Zu viele Anhänge.", "MAX_ATTACHMENTS prüfen."},
	"STORAGE_WRITE_FAILED":      {"Lokale Ablage nicht vollständig.", "Speicherplatz und Schreibrechte des Datenordners prüfen."},
	"WEBHOOK_UNREACHABLE":       {"Keine bestätigte Webhook-Antwort.", "TLS, DNS und URL prüfen. Ziel über Idempotency-Key abgleichen."},
	"WEBHOOK_REJECTED":          {"Webhook lieferte keinen 2xx-Status.", "Token, Ziel und Größenlimit prüfen."},
	"MARK_READ_FAILED":          {"IMAP-Gelesenmarkierung fehlgeschlagen.", "Schreibrechte im Postfach prüfen."},
	"DELETE_FAILED":             {"Gezieltes Löschen fehlgeschlagen.", "UIDPLUS, Rechte und Löschmarkierung prüfen. Keine globale Bereinigung ausführen."},
	"LOCAL_DELETE_FAILED":       {"Bereinigung der lokalen Kopie fehlgeschlagen.", "Zugriff auf den Datenordner prüfen."},
	"BUSY":                      {"Ein Abruf läuft bereits.", "Später erneut anfragen."},
}

func issue(code string) *problem {
	v := details[code]
	return &problem{Code: code, Message: v[0], Suggestion: v[1], At: time.Now().Unix()}
}
func (r *receiver) put(i item) {
	b, e := json.Marshal(i)
	if e == nil {
		e = r.db.Update(func(tx *bolt.Tx) error { return tx.Bucket([]byte("mail")).Put([]byte(i.ID), b) })
	}
	if e != nil {
		log.Fatal("STATE_WRITE_FAILED: Verarbeitung angehalten. Speicherplatz prüfen.")
	}
}
func (r *receiver) get(id string) (i item) {
	r.db.View(func(tx *bolt.Tx) error {
		v := tx.Bucket([]byte("mail")).Get([]byte(id))
		if v != nil && id != "" && id[0] != '_' {
			if json.Unmarshal(v, &i) != nil {
				log.Fatal("STATE_INVALID")
			}
		}
		return nil
	})
	return
}
func (r *receiver) records(include func(item) bool) []item {
	list := []item{}
	r.db.View(func(tx *bolt.Tx) error {
		return tx.Bucket([]byte("mail")).ForEach(func(k, b []byte) error {
			if k[0] == '_' {
				return nil
			}
			var i item
			if json.Unmarshal(b, &i) != nil {
				log.Fatal("STATE_INVALID")
			}
			if include(i) {
				list = append(list, i)
			}
			return nil
		})
	})
	return list
}
func (r *receiver) errors() []item { return r.records(func(i item) bool { return i.Failure != nil }) }
func (r *receiver) fail(i *item, code string) {
	p := issue(code)
	p.Attempts = 1
	if i.Failure != nil {
		p.Attempts += i.Failure.Attempts
		p.Notification = i.Failure.Notification
	}
	if p.Attempts <= r.tries && code != "UIDVALIDITY_CHANGED" {
		p.Next = time.Now().Add(r.retry).Unix()
	}
	i.Failure = p
	r.put(*i)
	log.Printf("id=%s code=%s attempt=%d", i.ID, code, p.Attempts)
	if r.mailURL != "" && p.Attempts == 1 && i.UID != 0 && code != "IMAP_FETCH_FAILED" {
		p.Notification = "attempted"
		r.put(*i)
		if r.notice(i.ID, p) {
			p.Notification = "accepted"
		} else {
			p.Notification = "failed"
		}
		r.put(*i)
	}
}
func (r *receiver) retryOne(id string) bool {
	if !r.lock.TryLock() {
		return false
	}
	defer r.lock.Unlock()
	i := r.get(id)
	if i.Failure == nil {
		return false
	}
	i.Failure = nil
	r.put(i)
	r.trigger()
	return true
}
func (r *receiver) trigger() {
	select {
	case r.wake <- struct{}{}:
	default:
	}
}
func (r *receiver) delivered(i *item) {
	i.Stage = "done"
	i.Failure = nil
	i.At = time.Now().Unix()
	i.LocalDeleteAt = deadline(i.At, r.local)
	i.RemoteDeleteAt = deadline(i.At, r.remote)
	r.put(*i)
}
func deadline(start int64, after time.Duration) int64 {
	if after < 0 {
		return 0
	}
	return start + int64(after/time.Second)
}

// Cancel persisted deadlines before any worker starts. Collect keys first:
// bbolt must not be modified while iterating the bucket.
func (c config) cancelDeadlines(b *bolt.Bucket) error {
	if c.local >= 0 && c.remote >= 0 {
		return nil
	}
	var keys []string
	if err := b.ForEach(func(k, v []byte) error {
		if k[0] != '_' && ((c.local < 0 && bytes.Contains(v, []byte(`"local_delete_at"`))) || (c.remote < 0 && bytes.Contains(v, []byte(`"imap_delete_at"`)))) {
			keys = append(keys, string(k))
		}
		return nil
	}); err != nil {
		return err
	}
	for _, key := range keys {
		k := []byte(key)
		var i item
		if err := json.Unmarshal(b.Get(k), &i); err != nil {
			return err
		}
		if c.local < 0 {
			i.LocalDeleteAt = 0
			if i.Failure != nil && i.Failure.Code == "LOCAL_DELETE_FAILED" {
				i.Failure = nil
			}
		}
		if c.remote < 0 {
			i.RemoteDeleteAt = 0
			if i.Failure != nil && i.Failure.Code == "DELETE_FAILED" {
				i.Failure = nil
			}
		}
		v, err := json.Marshal(i)
		if err != nil {
			return err
		}
		if err = b.Put(k, v); err != nil {
			return err
		}
	}
	return nil
}

func due(mode time.Duration, at int64) bool { return mode >= 0 && at > 0 && time.Now().Unix() >= at }
func (r *receiver) maintenance(i *item, c *mailbox) string {
	if !i.Removed && due(r.local, i.LocalDeleteAt) {
		if e := os.RemoveAll(r.folderOf(i.ID)); e != nil {
			return "LOCAL_DELETE_FAILED"
		}
		i.Removed = true
		r.put(*i)
	}
	if c == nil {
		return ""
	}
	if !i.Deleted && ((r.read && !i.Read) || due(r.remote, i.RemoteDeleteAt)) {
		if c.validity != i.Validity {
			return "UIDVALIDITY_CHANGED"
		}
		if r.read && !i.Read {
			if !c.mark(i.UID, false) {
				return "MARK_READ_FAILED"
			}
			i.Read = true
			r.put(*i)
		}
		if due(r.remote, i.RemoteDeleteAt) {
			if !c.mark(i.UID, true) {
				return "DELETE_FAILED"
			}
			i.Deleted = true
			r.put(*i)
		}
	}
	if i.Failure != nil {
		i.Failure = nil
		r.put(*i)
	}
	return ""
}
func (r *receiver) acknowledge(id string) (item, int) {
	if !r.lock.TryLock() {
		return item{Failure: issue("BUSY")}, 409
	}
	defer r.lock.Unlock()
	i := r.get(id)
	if i.Stage == "done" {
		return i, 200
	}
	if i.Stage != "ready" {
		return item{}, 404
	}
	r.delivered(&i)
	if code := r.maintenance(&i, nil); code != "" {
		r.fail(&i, code)
	}
	if r.read || r.remote == 0 {
		select {
		case r.cleanup <- struct{}{}:
		default:
		}
	}
	return i, 200
}
func mid(v, u uint32) string { return fmt.Sprintf("%d-%d", v, u) }
