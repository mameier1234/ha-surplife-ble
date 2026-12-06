# SURPLIFE BLE für Home Assistant

Custom Integration für SURPLIFE-Lichterketten (Zengge „IOTBT“-Controller), die sonst nur per Bluetooth über die SURPLIFE-App laufen. Alles läuft lokal über den Bluetooth-Adapter von Home Assistant oder über ESPHome-Bluetooth-Proxys.

## Was sie kann

| Entität | Funktion |
|---|---|
| `light.…` | Ein/Aus und 17 Effekte der App (plus „Statisch“) |
| `number.…_warmweiss` | Kanal C1 (Warmweiß), 0–100 % |
| `number.…_farbe` | Kanal C2 (Farbe), 0–100 % |
| `number.…_effekt_tempo` | Tempo des laufenden Effekts |
| `number.…_effekt_helligkeit` | Helligkeit des laufenden Effekts |

Den Zustand liest die Integration auf zwei Wegen: aus den Antworten der Kette auf jeden Befehl und, solange keine Verbindung besteht, passiv aus ihren Bluetooth-Advertisements. Nach 60 Sekunden ohne Befehl trennt sie die Verbindung wieder.

Getestet mit: SURPLIFE-Lichterkette, Advertising-Name `IOTBTA74`, Produkt-ID `0x49`, Herstellerkennung `0x5A02`.

## Installation

1. In HACS → Benutzerdefinierte Repositories → `https://github.com/mameier1234/ha-surplife-ble`, Typ „Integration“.
2. „SURPLIFE BLE“ installieren und Home Assistant neu starten.
3. **Die SURPLIFE-App schließen.** Die Kette nimmt nur eine Bluetooth-Verbindung an.
4. Die Kette taucht unter *Einstellungen → Geräte & Dienste* als „Entdeckt“ auf. Alternativ: Integration hinzufügen → „SURPLIFE BLE“.

## Grenzen

- Timer und Musikmodus der App sind noch nicht eingebaut.
- Wer Warmweiß oder Farbe verstellt, beendet einen laufenden Effekt; die Kette wechselt dann auf statisch.
- Das Protokoll ist aus einem einzigen Mitschnitt rekonstruiert, siehe [docs/protokoll.md](docs/protokoll.md).
