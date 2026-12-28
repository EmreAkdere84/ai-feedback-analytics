"""Sentiment classification with a pretrained German BERT model.

Model: oliverguhr/german-sentiment-bert (MIT license), downloaded from
Hugging Face on first use and then cached locally. No API key needed.
"""

from dataclasses import dataclass
from functools import lru_cache

MODEL_NAME = "oliverguhr/german-sentiment-bert"
BATCH_SIZE = 16
MAX_TOKENS = 512


@dataclass(frozen=True)
class Prediction:
    label: str  # "positiv" or "negativ"
    confidence: float  # 0.5 to 1.0


def to_prediction(scores: dict[str, float]) -> Prediction:
    """Turn the model's three scores into a positive/negative decision.

    The model also knows "neutral". The app only shows positive or negative,
    so neutral is ignored and the other two scores are compared directly.
    """
    positive, negative = scores["positive"], scores["negative"]
    total = positive + negative
    share = positive / total if total else 0.5
    if share >= 0.5:
        return Prediction("positiv", share)
    return Prediction("negativ", 1 - share)


class GermanSentimentClassifier:
    def __init__(self) -> None:
        # Imported here so that tests run without the large ML libraries.
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        self._torch = torch
        self._tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
        self._model = AutoModelForSequenceClassification.from_pretrained(MODEL_NAME)
        self._model.eval()

    def classify(self, texts: list[str]) -> list[Prediction]:
        names = self._model.config.id2label
        predictions = []
        for start in range(0, len(texts), BATCH_SIZE):
            inputs = self._tokenizer(
                texts[start : start + BATCH_SIZE],
                padding=True,
                truncation=True,
                max_length=MAX_TOKENS,
                return_tensors="pt",
            )
            with self._torch.no_grad():
                probabilities = self._model(**inputs).logits.softmax(dim=-1)
            for row in probabilities.tolist():
                scores = {names[i]: score for i, score in enumerate(row)}
                predictions.append(to_prediction(scores))
        return predictions


@lru_cache(maxsize=1)
def get_classifier() -> GermanSentimentClassifier:
    return GermanSentimentClassifier()
