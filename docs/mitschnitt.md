# Bluetooth-Mitschnitt der SURPLIFE-App erstellen

Damit neue Funktionen (z. B. Timer, Musikmodus) oder andere Geräte eingebaut werden können, braucht es einen Mitschnitt dessen, was die SURPLIFE-App an das Gerät schickt. So geht das:

## iPhone + Mac (PacketLogger)

Du brauchst einen Mac, ein iPhone mit Kabel und eine kostenlose Apple-ID. Xcode ist **nicht** nötig.

1. **PacketLogger holen:** Auf [developer.apple.com/download/all](https://developer.apple.com/download/all/?q=Additional%20Tools) anmelden und die aktuelle Version von **„Additional Tools for Xcode“** laden. In der DMG liegt PacketLogger im Ordner `Hardware`.
2. **Bluetooth-Profil aufs iPhone:** Auf dem iPhone [developer.apple.com/bug-reporting/profiles-and-logs](https://developer.apple.com/bug-reporting/profiles-and-logs/) öffnen, iOS wählen und das Profil **„Bluetooth“** laden. Unter *Einstellungen → Profil geladen* installieren und das iPhone **neu starten** (sonst wird nichts mitgeschrieben).
3. **Home Assistant trennen:** Die SURPLIFE-Integration in HA kurz deaktivieren. Die Kette nimmt nur eine Bluetooth-Verbindung an.
4. **Mitschnitt starten:** iPhone per Kabel an den Mac, entsperren, ggf. „Vertrauen“ bestätigen. In PacketLogger **File → New iOS Trace**.
5. **App bedienen:** SURPLIFE-App öffnen und die gewünschten Funktionen **langsam nacheinander** antippen, mit ein paar Sekunden Pause dazwischen. **Notiere dir die Reihenfolge** – nur so lassen sich die Befehle den Funktionen zuordnen.
6. **Speichern:** Mitschnitt stoppen, **File → Save** (Endung `.pklg`).
7. **Aufräumen:** Integration in HA wieder aktivieren. Das Bluetooth-Profil läuft nach ein paar Tagen von selbst ab oder lässt sich unter *Einstellungen → VPN und Geräteverwaltung* entfernen.

## Android (HCI-Snoop-Log)

1. Entwickleroptionen aktivieren (7× auf *Build-Nummer* tippen).
2. In den Entwickleroptionen **„Bluetooth-HCI-Snoop-Protokoll aktivieren“** einschalten, Bluetooth aus- und wieder einschalten.
3. Schritte 3 und 5 von oben durchführen.
4. Log holen: per `adb bugreport bugreport.zip` (die Datei `btsnoop_hci.log` liegt im ZIP), je nach Hersteller auch direkt unter `/sdcard/`.
5. Snoop-Protokoll danach wieder ausschalten.

## Mitschnitt teilen

Datei (`.pklg` oder `btsnoop_hci.log`) zusammen mit deiner notierten Reihenfolge, dem Bluetooth-Namen des Geräts (z. B. `IOTBTA74`) und dem Modell als [Issue auf GitHub](https://github.com/mameier1234/ha-surplife-ble/issues) anhängen.

**Hinweis:** Der Mitschnitt enthält alle Bluetooth-Verbindungen des Telefons in dieser Zeit (z. B. Kopfhörer, Uhr). Die Inhalte sind meist harmlos; wer sichergehen will, schaltet andere Bluetooth-Geräte während des Mitschnitts ab.
