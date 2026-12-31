# ADR 0007 – Zustand und Schlüssel gemeinsam verschlüsselt sichern

**Status** Angenommen. Bestehende Umsetzung am 31.12.2026 dokumentiert.

## Ausgangslage

Bei Verlust des Verarbeitungsstands könnten Nachrichten erneut zugestellt werden. Zertifikate und Schlüssel dürfen nicht ungeschützt ins Backup gelangen.

## Entscheidung

Der gestoppte Dienst sichert Datenbank und Zertifikate in einem age-verschlüsselten Archiv. Nachrichten können mit --with-messages eingeschlossen werden. Restore prüft das Archiv und verlangt ein leeres Ziel.

## Folgen und Grenzen

Ein vollständig verlorenes Volume ist von einer Erstinstallation nicht unterscheidbar. Nach Restore müssen seit der Sicherung erfolgte Übergaben abgeglichen werden. Passwortdatei getrennt verwahren.

## Nachweis

[Archiv](../../image/archive.go) · [TestBackupAndRecovery](../../image/operations_test.go)

[Prüfbare Anforderungen](../../openspec/specs/wiederherstellung/spec.md)
