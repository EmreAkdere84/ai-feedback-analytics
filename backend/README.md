# Backend

Python 3.11+ mit FastAPI. Nimmt eine CSV-Datei mit deutschen Kundenbewertungen an,
stuft jede als positiv oder negativ ein und liefert Statistik und Ergebnis-CSV.

## Starten

### Windows (PowerShell)

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Das venv muss dafür nicht aktiviert werden. Liegt das Projekt in einem sehr tiefen
Ordner, scheitert `pip` an der Windows-Pfadgrenze. Dann das venv an einem kurzen
Ort anlegen, zum Beispiel `py -m venv $env:USERPROFILE\aifa-venv`, und dessen
`python.exe` benutzen.

### Linux / macOS

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
# Nur Linux ohne Grafikkarte: zuerst die kleinere CPU-Version von PyTorch laden
# pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Die API läuft auf `http://localhost:8000`, interaktive Doku unter `/docs`. Gibt es
den Ordner `frontend/`, liefert derselbe Server dort auch die Weboberfläche aus.
Ist Port 8000 belegt, `--port 8010` anhängen. Beim ersten Analysieren wird das
Modell einmalig heruntergeladen (rund 440 MB).

### Tests

Die Tests ersetzen das Modell und laufen deshalb schnell:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest
```

Wie oft das echte Modell richtig liegt, zeigt `pruefe_modell.py` anhand der Sätze
in `data/`:

```powershell
.\.venv\Scripts\python.exe pruefe_modell.py
```

## KI-Modell

[oliverguhr/german-sentiment-bert](https://huggingface.co/oliverguhr/german-sentiment-bert)
läuft lokal und braucht keinen API-Schlüssel (gemessen mit Stand `b1177ff`).

**Vorverarbeitung** (`prepare()` in `app/classifier.py`): Vor dem Modell wird der
Text kleingeschrieben, häufige Emojis werden zu Wörtern. In Antwort und CSV steht
weiter der Originaltext. Das Modell wurde auf bereinigtem Text trainiert.
Satzzeichen entfernen und Zahlen ausschreiben brachten in der Messung nichts.

**Konfidenz:** Das Modell liefert drei Werte: positiv, negativ und neutral. Die App
kennt nur zwei Seiten. Der größere Wert von positiv und negativ gewinnt, der
neutrale zählt zur Hälfte dazu. Eine Konfidenz nahe 0,5 heißt deshalb: unsicher.

## Wie gut ist das Modell?

Gemessen mit eigenen Testsätzen. Sie sind kurz und klar formuliert, echte
Bewertungen sind meist schwieriger.

| Sätze | ohne Vorverarbeitung | mit Vorverarbeitung |
| --- | --- | --- |
| Beispieldatei (20) | 18 | 20 |
| `pruefsaetze.csv` (78), daran wurde die Vorverarbeitung ausgewählt | 57 | 71 |
| `kontrollsaetze.csv` (40), erst danach geschrieben | 29 | 36 |

In der Beispieldatei sind 3 der 20 Treffer unsicher (Konfidenz rund 0,5): Zeile 4,
7 und 12 sind klar negativ, das Modell hält sie aber fast für neutral.

### Wo es falsch liegt

- **Alle Fehler in den Testsätzen gehen in dieselbe Richtung:** Lob wird als
  negativ eingestuft. Der Anteil negativer Bewertungen ist eher zu hoch.
- **Lob, das es für neutral hält** (Konfidenz 0,50): „Der Sound ist klar und
  kräftig.“, „Die Jacke hält auch bei Sturm trocken.“
- **Noten und Sterne:** „5 von 5 Sternen“, „10/10“ und „⭐⭐⭐⭐⭐“ werden als
  negativ eingestuft, mit hoher Konfidenz.
- **Manche Verneinungen:** „Der Akku macht nie schlapp.“, „Nicht ein einziges Mal
  ausgefallen.“ gelten als negativ, ebenfalls mit hoher Konfidenz.
- **Neutrale Sätze** müssen auf eine Seite. Meist ist die Konfidenz dann niedrig,
  aber nicht immer: „Siehe Überschrift.“ ergibt negativ mit 0,91.
- **Gemischte Sätze** bekommen nur ein Urteil.
- **Lange Texte:** Das Modell liest nur die ersten 512 Tokens (grob 400 Wörter).
  Ein Urteil, das danach kommt, geht verloren.
- **Emojis** werden nur erkannt, wenn sie in `EMOJI_WORDS` stehen.

### Laufzeit

AMD Ryzen 5 4500U (6 Kerne), ohne Grafikkarte:

| Datei | Dauer |
| --- | --- |
| Erste Analyse (Modell wird geladen) | rund 8 bis 18 s |
| 20 Bewertungen danach | unter 1 s |
| 2.000 kurze Bewertungen | 31 s |
| 2.000 Bewertungen, jede 16. lang | 45 s |
| 2.000 Bewertungen mit je 1.000 Zeichen (hochgerechnet) | rund 5,5 Minuten |

## Lizenzen

Stand der Prüfung: 28.12.2026.

- **Modell:** MIT laut
  [Modellkarte](https://huggingface.co/oliverguhr/german-sentiment-bert).
- **Trainingscode** des Autors:
  [MIT](https://github.com/oliverguhr/german-sentiment). Hier wird davon nichts
  verwendet, der Code in diesem Projekt ist selbst geschrieben.
- **Veröffentlichtes Paket** aus Modellen und Trainingsdaten ohne SCARE:
  [CC BY 4.0 auf Zenodo](https://zenodo.org/record/3693810). Ob das auch die Rechte
  an den ursprünglichen Quellen abdeckt, steht dort nicht.
- **Grundmodell:** Das Paper nennt ein kleines deutsches BERT aus der Bibliothek
  `transformers`, aber keinen genauen Namen. Naheliegend ist
  [bert-base-german-cased](https://huggingface.co/google-bert/bert-base-german-cased)
  (als MIT gekennzeichnet), belegt ist das nicht.

Trainingsdaten laut
[Paper (Guhr et al., LREC 2020)](https://aclanthology.org/2020.lrec-1.202/): 5,4 Mio.
Texte. Laut Modellkarte wurde mit 1,8 Mio. trainiert, das entspricht der
ausgewogenen Teilmenge aus dem Paper.

| Datensatz | Texte | Lizenz oder Bedingungen |
| --- | --- | --- |
| HolidayCheck (Hotelbewertungen) | 3,5 Mio. | per Crawler gesammelt, keine Lizenz gefunden |
| Leipzig Corpora, Wikipedia (neutral) | 1 Mio. | nicht geprüft, Seite nicht erreichbar |
| [SCARE](https://www.romanklinger.de/scare/) (App-Bewertungen) | 735.000 | Texte nur auf Anfrage, keine Weitergabe |
| Filmstarts (Filmkritiken) | 56.000 | per Crawler gesammelt, keine Lizenz gefunden |
| [GermEval 2017](https://sites.google.com/view/germeval2017-absa/data) | 24.000 | keine Lizenz genannt |
| PotTS (Tweets) | 7.500 | keine Lizenz für die Daten gefunden |
| SB10k (Tweets) | 7.500 | Quellseite nicht mehr erreichbar |
| Emotions | 1.300 | keine Lizenz gefunden |

**Fazit:** Das Modell ist als MIT gekennzeichnet. Ob alle Trainingsdaten dafür
genutzt werden durften, ist unklar. Vor einer kommerziellen Nutzung müsste man das
klären.

## API

CORS ist für `localhost` und `127.0.0.1` auf jedem Port freigegeben.
Fehler haben die Form `{"detail": "deutsche Meldung"}`.

| Methode | Pfad | Zweck |
| --- | --- | --- |
| GET | `/api/health` | `{"status": "ok"}` |
| GET | `/api/sample` | Beispiel-CSV zum Herunterladen |
| POST | `/api/analyze` | CSV analysieren |
| GET | `/api/results/{id}/csv` | Ergebnis als CSV |

### POST /api/analyze

`multipart/form-data` mit dem Feld `file`. In PowerShell `curl.exe` schreiben,
`curl` allein ist dort ein anderer Befehl.

```bash
curl -F "file=@data/beispiel_bewertungen.csv" http://localhost:8000/api/analyze
```

```json
{
  "id": "3f2a…",
  "statistics": {
    "total": 20,
    "positive": 10,
    "negative": 10,
    "positive_percent": 50.0,
    "negative_percent": 50.0,
    "average_confidence": 0.92,
    "skipped": 0
  },
  "reviews": [
    { "text": "Super verarbeitet …", "label": "positiv", "confidence": 1.0 }
  ],
  "download_url": "/api/results/3f2a…/csv"
}
```

`label` ist `positiv` oder `negativ`, `confidence` liegt zwischen 0.5 und 1.
`skipped` zählt Zeilen ohne Bewertungstext.

Fehlercodes: `400` Datei nicht verwendbar, `413` größer als 2 MB,
`422` Feld `file` fehlt (hier ist `detail` eine Liste), `404` Ergebnis unbekannt.

### Eingabe

- Kopfzeile ist Pflicht. Textspalte: `bewertung`, `text`, `review`, `kommentar`
  oder `feedback`. Bei nur einer Spalte ist der Name egal.
- Trennzeichen `;`, Tab oder `,`. Kodierung UTF-8 oder Windows-1252. Excel-Dateien
  (`.xlsx`) und UTF-16 werden abgelehnt.
- Höchstens 2.000 Bewertungen und 2 MB.

### Ergebnis-CSV

Alle ursprünglichen Spalten plus `stimmung` und `konfidenz`, mit `;` getrennt und
so kodiert, dass deutsches Excel sie direkt öffnet. Zellen, die wie eine Formel
beginnen, bekommen ein `'` davor.

Die letzten 20 Ergebnisse liegen nur im Arbeitsspeicher und sind nach einem
Neustart weg.
