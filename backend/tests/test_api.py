import csv
import io

import pytest
from fastapi.testclient import TestClient

from app.classifier import Prediction, get_classifier, prepare, to_prediction
from app.main import app


class FakeClassifier:
    """Stands in for the large model: everything with "gut" is positive."""

    def classify(self, texts):
        return [Prediction("positiv" if "gut" in t else "negativ", 0.9) for t in texts]


@pytest.fixture
def client():
    app.dependency_overrides[get_classifier] = FakeClassifier
    yield TestClient(app)
    app.dependency_overrides.clear()


def upload(client, content, encoding="utf-8"):
    return client.post("/api/analyze", files={"file": ("a.csv", content.encode(encoding))})


def test_analyze_and_download(client):
    body = upload(client, "id;bewertung\n1;sehr gut\n2;schlecht\n3;\n").json()
    assert body["statistics"]["positive"] == 1
    assert body["statistics"]["negative"] == 1
    assert body["statistics"]["positive_percent"] == 50.0
    assert body["statistics"]["skipped"] == 1

    result = client.get(body["download_url"]).content.decode("utf-8-sig")
    rows = list(csv.reader(io.StringIO(result), delimiter=";"))
    assert rows[0] == ["id", "bewertung", "stimmung", "konfidenz"]
    assert rows[1] == ["1", "sehr gut", "positiv", "0,90"]


def test_single_column_with_commas_and_windows_encoding(client):
    body = upload(client, "bewertung\nschön, gut und günstig\n", "cp1252").json()
    assert body["reviews"][0]["text"] == "schön, gut und günstig"


def test_formulas_are_neutralised(client):
    body = upload(client, "text\n=1+1\n").json()
    assert "'=1+1" in client.get(body["download_url"]).content.decode("utf-8-sig")


@pytest.mark.parametrize("content", ["", "text\n", "a;b\n1;2\n", ";\n", ",,,\n,,,\n", '""\n'])
def test_unusable_files(client, content):
    response = upload(client, content)
    assert response.status_code == 400
    assert response.json()["detail"]


@pytest.mark.parametrize("content", [b"PK\x03\x04\x14\x00\x00\x00", "text\ngut\n".encode("utf-16")])
def test_binary_and_utf16_files_are_rejected(client, content):
    response = client.post("/api/analyze", files={"file": ("a.csv", content)})
    assert response.status_code == 400
    assert "CSV UTF-8" in response.json()["detail"]


def test_too_large(client):
    assert upload(client, "text\n" + "a" * (2 * 1024 * 1024)).status_code == 413


def test_sample_file_can_be_analyzed(client):
    sample = client.get("/api/sample").content.decode("utf-8")
    assert upload(client, sample).json()["statistics"]["total"] == 20


def test_unknown_result(client):
    assert client.get("/api/results/nope/csv").status_code == 404


def test_neutral_score_lowers_the_confidence():
    prediction = to_prediction({"positive": 0.1, "negative": 0.3, "neutral": 0.6})
    assert prediction.label == "negativ"
    assert prediction.confidence == pytest.approx(0.6)

    unsure = to_prediction({"positive": 0.0, "negative": 0.0, "neutral": 1.0})
    assert unsure.confidence == pytest.approx(0.5)


def test_text_is_prepared_for_the_model():
    assert prepare("TOLLE  Qualität 👍👍\n") == "tolle qualität gut gut"
