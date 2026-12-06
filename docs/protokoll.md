# Protokoll (rekonstruiert aus einem iOS-PacketLogger-Mitschnitt, 06.12.2026)

## GATT

| Service | Characteristic | Handle | Zweck |
|---|---|---|---|
| `FFFF` | `FF01` | 0x0017 | Befehle (Write without Response) |
| `FFFF` | `FF02` | 0x0014 | Antworten (Notify) |
| `FE00` | `FF22` / `FF11` | 0x000E / 0x0011 | von der App nicht für die Steuerung genutzt |

## Rahmen App → Kette

```
00 <seq> 80 00 00 <len> <len+1> <typ> <payload…>
```

- `seq` zählt pro Verbindung hoch.
- `typ` = `0A` für Befehle, `0C` für das leere „Hallo“ direkt nach dem Verbinden.

## Befehle

| Payload | Bedeutung |
|---|---|
| *(leer, Typ 0C)* | Hallo nach dem Verbinden |
| `EA 81 8A 8B 59` | Zustand abfragen |
| `71 23` | Ein |
| `71 24` | Aus |
| `E3 01 00 <C1> <C2>` | Kanäle setzen, je 0–100 (C1 = Warmweiß, C2 = Farbe) |
| `10 14 1A 0C 06 0E 06 35 07 00 0F` + `AF` | Uhrzeit setzen (nicht umgesetzt) |

## Antworten Kette → App (Notify auf FF02)

```
04 <seq> 80 00 00 <len> <len+1> <typ> {"code":0,"payload":"EA81…"}
```

Der `payload` ist ein Hex-String:

```
EA 81 01 00 49 09 <power> <mode> 01 50 <C1> <C2>
```

- `power`: `23` = an, `24` = aus
- `0x49` ist die Produkt-ID.

## Advertisement

- Name: `IOTBT` + die letzten Stellen der MAC (z. B. `IOTBTA74`)
- Scan Response, Herstellerdaten zu Company `0x5A02`: `21 <power> <mode> 01 50 <C1> <C2> 00 …`

## Effekte (zweiter Mitschnitt)

| Payload | Bedeutung |
|---|---|
| `E0 02 00 <effekt> <tempo> <helligkeit>` | Effekt starten; Tempo/Helligkeit 0–100, `FF` = unverändert |
| `E3 01 00 <C1> <C2>` | zurück auf statisch |

Im Zustand ist `mode` = `70` bei Effekt, `61` bei statisch; danach folgen Effekt-Nummer und Tempo. Die Effekt-Helligkeit meldet die Kette nicht zurück.

| Nr. | Effekt (App) |
|---|---|
| A0 | Auto |
| 01 / 02 / 03 | C1 / C2 / C1+C2 dauerhaft |
| 04 / 05 / 08 | C1 / C2 / C1+C2 Atmen |
| 0D / 0E | C1 / C2 Funkeln |
| 06 / 07 | C1 / C2 Wechselfunkeln |
| 09 | C1+C2 Verlauf |
| 0A | C1+C2 Wechselblitz |
| 0B | C1+C2 Lauffunkeln |
| 0C | C1+C2 Wechselverlauf |
| 0F | C1+C2 Blitz |
| 10 | C1+C2 Übergang |

Die Zuordnung folgt der Reihenfolge, in der die Effekte im Mitschnitt angetippt wurden.
