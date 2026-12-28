# ai-feedback-analytics

Kundenbewertungen als CSV hochladen, per KI in positiv und negativ einteilen,
Statistik mit Diagramm ansehen und das Ergebnis als CSV herunterladen. Die KI
läuft auf dem eigenen Rechner und braucht keinen API-Schlüssel.

![Die App mit dem Ergebnis der Beispiel-Datei](docs/screenshot.png)

## Starten (Windows PowerShell)

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app
```

Dann <http://localhost:8000> öffnen und „Beispiel-Datei ausprobieren“ anklicken.
Beim ersten Mal wird das KI-Modell heruntergeladen (rund 440 MB). Für Linux und
macOS sowie bei belegtem Port siehe [`backend/README.md`](backend/README.md).

## Aufbau

| Ordner | Inhalt |
| --- | --- |
| [`backend/`](backend/README.md) | Python-API (FastAPI), KI-Modell, Tests, Lizenzen |
| [`frontend/`](frontend/README.md) | Weboberfläche in HTML, CSS und JavaScript |

## KI-Modell

[german-sentiment-bert](https://huggingface.co/oliverguhr/german-sentiment-bert)
ist als MIT gekennzeichnet. Bei den Trainingsdaten ist die Rechtslage teils
unklar, und das Modell macht Fehler. Beides steht genauer in
[`backend/README.md`](backend/README.md#wie-gut-ist-das-modell).
