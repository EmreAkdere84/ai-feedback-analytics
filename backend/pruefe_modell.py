"""How often is the real model right? Run in backend/: python pruefe_modell.py"""

import csv
import sys
from pathlib import Path

from app.classifier import get_classifier

DATA_DIR = Path(__file__).parent / "data"
FILES = ("pruefsaetze.csv", "kontrollsaetze.csv")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # emojis on a Windows console
    classifier = get_classifier()
    for name in FILES:
        with open(DATA_DIR / name, encoding="utf-8", newline="") as file:
            # Sentences without an expected result (mixed, neutral) are skipped.
            rows = [row for row in csv.DictReader(file, delimiter=";") if row["erwartet"]]
        predictions = classifier.classify([row["bewertung"] for row in rows])

        hits, totals, errors = {}, {}, []
        for row, prediction in zip(rows, predictions, strict=True):
            category = row["kategorie"]
            right = prediction.label == row["erwartet"]
            hits[category] = hits.get(category, 0) + right
            totals[category] = totals.get(category, 0) + 1
            if not right:
                errors.append(f"  {prediction.confidence:.2f}  {row['erwartet']}: {row['bewertung']}")

        print(f"{name}: {sum(hits.values())} von {len(rows)} richtig")
        print("  " + ", ".join(f"{c} {hits[c]}/{totals[c]}" for c in totals))
        print("Falsch (Konfidenz, richtig wäre):", *errors, sep="\n")


if __name__ == "__main__":
    main()
