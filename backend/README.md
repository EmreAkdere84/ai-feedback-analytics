# Backend

Python 3.11+ mit FastAPI. Nimmt eine CSV-Datei mit deutschen Kundenbewertungen an,
stuft jede als positiv oder negativ ein und liefert Statistik und Ergebnis-CSV.

## Starten

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
# Nur Linux ohne Grafikkarte: zuerst die kleinere CPU-Version von PyTorch laden
# pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Die API läuft auf `http://localhost:8000`, interaktive Doku unter `/docs`.
Beim ersten Analysieren wird das Modell einmalig heruntergeladen (einige hundert MB).

Tests (ohne das Modell, es wird ersetzt):

```bash
pip install -r requirements-dev.txt
python -m pytest
```

## KI-Modell

[oliverguhr/german-sentiment-bert](https://huggingface.co/oliverguhr/german-sentiment-bert),
MIT-Lizenz, läuft lokal und braucht keinen API-Schlüssel. Das Modell kennt auch
"neutral". Die App vergleicht nur die Werte für positiv und negativ, neutrale
Texte werden also der näher liegenden Seite zugeordnet.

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

`multipart/form-data` mit dem Feld `file`.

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
    "average_confidence": 0.97,
    "skipped": 0
  },
  "reviews": [
    { "text": "Super verarbeitet …", "label": "positiv", "confidence": 0.99 }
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
- Trennzeichen `;`, Tab oder `,`. Kodierung UTF-8 oder Windows-1252.
- Höchstens 2.000 Bewertungen und 2 MB.

### Ergebnis-CSV

Alle ursprünglichen Spalten plus `stimmung` und `konfidenz`, mit `;` getrennt und
so kodiert, dass deutsches Excel sie direkt öffnet. Zellen, die wie eine Formel
beginnen, bekommen ein `'` davor.

Die letzten 20 Ergebnisse liegen nur im Arbeitsspeicher und sind nach einem
Neustart weg.
