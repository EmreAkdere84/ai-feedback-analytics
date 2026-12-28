"""HTTP API of the feedback analysis. See backend/README.md for the details."""

import uuid
from collections import OrderedDict
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles

from .classifier import get_classifier
from .csv_files import CsvError, read_table, write_result

MAX_BYTES = 2 * 1024 * 1024
MAX_STORED_RESULTS = 20
SAMPLE_FILE = Path(__file__).parent.parent / "data" / "beispiel_bewertungen.csv"
FRONTEND_DIR = Path(__file__).parent.parent.parent / "frontend"

app = FastAPI(title="Feedback-Analyse", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    # Local development servers of the frontend.
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

# Result files of the latest analyses, kept in memory only. No database.
results: OrderedDict[str, bytes] = OrderedDict()


def statistics(predictions, skipped: int) -> dict:
    total = len(predictions)
    positive = sum(p.label == "positiv" for p in predictions)
    return {
        "total": total,
        "positive": positive,
        "negative": total - positive,
        "positive_percent": round(100 * positive / total, 1),
        "negative_percent": round(100 * (total - positive) / total, 1),
        "average_confidence": round(sum(p.confidence for p in predictions) / total, 3),
        "skipped": skipped,
    }


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/api/sample")
def sample() -> FileResponse:
    return FileResponse(SAMPLE_FILE, media_type="text/csv", filename=SAMPLE_FILE.name)


# A plain "def" so FastAPI runs the slow model call in a worker thread.
@app.post("/api/analyze")
def analyze(file: UploadFile, classifier=Depends(get_classifier)) -> dict:
    data = file.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "Die Datei ist zu groß (höchstens 2 MB).")
    try:
        table = read_table(data)
    except CsvError as error:
        raise HTTPException(400, str(error)) from error

    texts = [row[table.text_index].strip() for row in table.rows]
    predictions = classifier.classify(texts)

    result_id = uuid.uuid4().hex
    results[result_id] = write_result(table, predictions)
    while len(results) > MAX_STORED_RESULTS:
        results.popitem(last=False)

    return {
        "id": result_id,
        "statistics": statistics(predictions, table.skipped),
        "reviews": [
            {"text": text, "label": p.label, "confidence": round(p.confidence, 3)}
            for text, p in zip(texts, predictions, strict=True)
        ],
        "download_url": f"/api/results/{result_id}/csv",
    }


@app.get("/api/results/{result_id}/csv")
def download(result_id: str) -> Response:
    content = results.get(result_id)
    if content is None:
        raise HTTPException(404, "Ergebnis nicht gefunden. Bitte die Datei erneut analysieren.")
    return Response(
        content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="ergebnis.csv"'},
    )


# The same server also delivers the web page. Mounted last so /api routes win.
if FRONTEND_DIR.is_dir():
    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
