"""Phase One grouped synthetic benchmark. Run from the repository root."""

import json
import re
from collections import Counter
from pathlib import Path

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.svm import LinearSVC
from threadpoolctl import threadpool_limits

ROOT = Path("data/custom")
OUT = Path("models/trained/phase1")
PATTERNS = {
    "recipient_email": r"[a-z0-9_.+-]+@[a-z0-9.-]+\.[a-z]{2,}",
    "time_expression": r"(?<!\d)(?:[01]?\d|2[0-3]):[0-5]\d(?!\d)",
    "date_expression": r"\b(?:December \d{1,2}|(?:(?:يوم|yom) )?\d{1,2} (?:December|ديسمبر|december|desember)|today|tomorrow|بكرة|النهارده|bokra)\b",
}


def slots(text):
    return [
        (key, m.start(), m.end())
        for key, pattern in PATTERNS.items()
        for m in re.finditer(pattern, text, re.IGNORECASE)
    ]


def normalize(text, lexicon):
    tokens = text.split()
    result = []
    while tokens:
        for size in range(min(6, len(tokens)), 0, -1):
            key = " ".join(tokens[:size]).lower()
            if key in lexicon:
                result.append(lexicon[key])
                del tokens[:size]
                break
        else:
            result.append(tokens.pop(0))
    return " ".join(result)


def aligned_phrases(pairs):
    """Mine repeated aligned prefixes/suffixes across training examples."""
    from itertools import groupby
    from os.path import commonprefix

    for reverse in (False, True):
        step = -1 if reverse else 1
        examples = sorted(
            (r["text"].lower().split()[::step], r["normalized_text"].split()[::step]) for r in pairs
        )
        for n in range(1, 7):
            for phrase, group in groupby(examples, key=lambda pair: tuple(pair[0][:n])):
                group = list(group)
                if len({tuple(x) for x, y in group}) < 3 or not all(
                    re.fullmatch("[a-z0-9]+", w) and not w.isnumeric() for w in phrase
                ):
                    continue
                common = commonprefix([y for x, y in group])
                if (
                    common
                    and len(common) <= n + 1
                    and len(commonprefix([x for x, y in group])) == n
                ):
                    yield " ".join(phrase[::step]), " ".join(common[::step])


def rows(pattern):
    return [
        json.loads(line)
        for file in sorted(ROOT.glob(pattern))
        for line in file.read_text(encoding="utf8").splitlines()
        if line.strip()
    ]


def benchmark():
    data = rows("commands/synthetic-*.jsonl")
    labels = {r["group_id"]: r["intents"][0] for r in data}
    train, test = train_test_split(
        sorted(labels), test_size=0.2, random_state=42, stratify=[labels[g] for g in sorted(labels)]
    )
    assert not set(train).intersection(test)
    fit = [r for r in data if r["group_id"] in train]
    hold = [r for r in data if r["group_id"] in test]
    assert not {r["text"] for r in fit}.intersection(r["text"] for r in hold)
    OUT.mkdir(parents=True, exist_ok=True)
    metrics = {"train": len(fit), "test": len(hold), "classes": len(set(labels.values()))}
    y = np.array([r["intents"][0] for r in hold])
    for name, estimator in [
        ("logistic", LogisticRegression(max_iter=500, random_state=42)),
        ("svm", LinearSVC(random_state=42, dual=True, max_iter=5000)),
    ]:
        model = make_pipeline(
            TfidfVectorizer(analyzer="char", ngram_range=(2, 5), sublinear_tf=True), estimator
        )
        model.fit([r["text"] for r in fit], [r["intents"][0] for r in fit])
        pred = model.predict([r["text"] for r in hold])
        metrics[name] = {
            "accuracy": accuracy_score(y, pred),
            "macro_f1": f1_score(y, pred, average="macro"),
        }
        for lang in sorted({r["language_form"] for r in hold}):
            mask = [r["language_form"] == lang for r in hold]
            metrics[name][lang] = accuracy_score(y[mask], pred[mask])
        joblib.dump(model, OUT / (name + ".joblib"), compress=3)
    for kind in PATTERNS:
        gold = {
            (r["id"], e["start"], e["end"])
            for r in hold
            for e in r["entities"]
            if e["type"] == kind
        }
        found = {(r["id"], a, b) for r in hold for k, a, b in slots(r["text"]) if k == kind}
        metrics[kind] = {
            "gold": len(gold),
            "predicted": len(found),
            "correct": len(found & gold),
            "f1": 2 * len(found & gold) / max(1, len(found) + len(gold)),
        }
    pairs = rows("arabizi/synthetic.jsonl")
    counts = {}
    for r in pairs:
        src, dst = r["text"].split(), r["normalized_text"].split()
        if r["group_id"] in train and len(src) == len(dst):
            for x, z in zip(src, dst):
                if (
                    re.fullmatch("[a-z0-9]+", x, re.IGNORECASE)
                    and not x.isnumeric()
                    and x not in r["protected_english_terms"]
                ):
                    counts.setdefault(x.lower(), Counter())[z] += 1
    lex = {x: c.most_common(1)[0][0] for x, c in counts.items() if sum(c.values()) >= 2}
    lex.update(
        {
            "deef": "ضيف",
            "eb3at": "ابعت",
            "3ayez": "عايز",
            "2olly": "قولي",
            "bokra": "بكرة",
            "el": "ال",
            "men": "من",
            "le": "ل",
            "fe": "في",
            "maham": "مهام",
            "morag3et": "مراجعة",
            "gabr": "جبر",
            "mohemmet": "مهمة",
            "khally": "خلّي",
        }
    )
    training = [r for r in pairs if r["group_id"] in train]
    protected = {term.lower() for r in training for term in r["protected_english_terms"]}
    lex.update(aligned_phrases(training))
    lex = {
        k: v
        for k, v in lex.items()
        if not protected.intersection(k.split())
        and not any(c.isdigit() for c in v)
        and "@" not in v
    }
    unseen = [r for r in pairs if r["group_id"] in test]
    metrics["arabizi"] = {
        "test": len(unseen),
        "entries": len(lex),
        "exact_match": sum(normalize(r["text"], lex) == r["normalized_text"] for r in unseen)
        / len(unseen),
    }
    for filename, obj in [
        ("lexicon", lex),
        ("metrics", metrics),
        ("split", {"train": train, "test": test}),
    ]:
        (OUT / (filename + ".json")).write_text(
            json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf8"
        )
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        benchmark()
