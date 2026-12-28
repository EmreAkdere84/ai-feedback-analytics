"""Sentiment classification with a pretrained German BERT model.

Model: oliverguhr/german-sentiment-bert (MIT license), downloaded from
Hugging Face on first use and then cached locally. No API key needed.
"""

from dataclasses import dataclass
from functools import lru_cache

MODEL_NAME = "oliverguhr/german-sentiment-bert"
BATCH_SIZE = 16
MAX_TOKENS = 512

# The model does not understand most emojis, so common ones become words.
# The star is left out on purpose: a single one is a bad rating, not praise.
EMOJI_WORDS = {
    "👍": "gut", "👌": "gut", "🙂": "zufrieden", "😊": "zufrieden", "😀": "toll",
    "😍": "toll", "🤩": "toll", "🥰": "toll", "❤": "liebe",
    "👎": "schlecht", "😞": "enttäuscht", "😢": "enttäuscht", "😒": "enttäuscht",
    "😠": "wütend", "😡": "wütend", "😤": "verärgert", "🤮": "ekelhaft", "💩": "mist",
}  # fmt: skip


@dataclass(frozen=True)
class Prediction:
    label: str  # "positiv" or "negativ"
    confidence: float  # 0.5 to 1.0


def prepare(text: str) -> str:
    """Bring a review closer to the cleaned text the model was trained on.

    Lower case matters a lot: "TOLLE QUALITÄT" or "Klare Empfehlung!" are
    often judged wrongly, the same words in lower case are not.
    """
    for emoji, word in EMOJI_WORDS.items():
        text = text.replace(emoji, f" {word} ")
    return " ".join(text.split()).lower()


def to_prediction(scores: dict[str, float]) -> Prediction:
    """Turn the model's three scores into a positive/negative decision.

    The model also knows "neutral", the app only shows positive or negative.
    The stronger of the two wins and half of the neutral score is added to it.
    So a text the model finds neutral gets a confidence near 0.5 ("unsure").
    """
    positive, negative = scores["positive"], scores["negative"]
    label = "positiv" if positive >= negative else "negativ"
    return Prediction(label, max(positive, negative) + scores["neutral"] / 2)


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
        texts = [prepare(text) for text in texts]
        # Put similar lengths into one batch: every text is padded to the longest
        # one, so a single long review would slow down all the short ones.
        order = sorted(range(len(texts)), key=lambda i: len(texts[i]))
        predictions = [None] * len(texts)
        for start in range(0, len(order), BATCH_SIZE):
            batch = order[start : start + BATCH_SIZE]
            inputs = self._tokenizer(
                [texts[i] for i in batch],
                padding=True,
                truncation=True,
                max_length=MAX_TOKENS,
                return_tensors="pt",
            )
            with self._torch.no_grad():
                probabilities = self._model(**inputs).logits.softmax(dim=-1)
            for index, row in zip(batch, probabilities.tolist(), strict=True):
                scores = {names[i]: score for i, score in enumerate(row)}
                predictions[index] = to_prediction(scores)
        return predictions


@lru_cache(maxsize=1)
def get_classifier() -> GermanSentimentClassifier:
    return GermanSentimentClassifier()
