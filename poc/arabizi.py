"""A small lexical normalization baseline evaluated on scenario-held-out text."""

import hashlib
from collections import Counter, defaultdict

from scripts.common import ROOT
from scripts.mission_preprocess import json_lines


def partition(rows):
    groups = sorted(
        {row["group_id"] for row in rows},
        key=lambda group: hashlib.sha256(group.encode("utf-8")).digest(),
    )
    held_out = set(groups[::5])
    return (
        [row for row in rows if row["group_id"] not in held_out],
        [row for row in rows if row["group_id"] in held_out],
    )


def lexicon(rows):
    votes = defaultdict(Counter)
    for row in rows:
        source, target = row["text"].casefold().split(), row["normalized_text"].split()
        if len(source) == len(target):
            for word, replacement in zip(source, target, strict=True):
                if not word.isdecimal():
                    votes[word][replacement] += 1
    return {word: options.most_common(1)[0][0] for word, options in votes.items()}


def normalize_arabizi(text, dictionary):
    return " ".join(dictionary.get(word.casefold(), word) for word in text.split())


def evaluate():
    from jiwer import cer

    source = ROOT / "data/custom/arabizi/synthetic.jsonl"
    train, test = partition(list(json_lines(source)))
    vocab = lexicon(train)
    refs = [row["normalized_text"] for row in test]
    hypotheses = [normalize_arabizi(row["text"], vocab) for row in test]
    return {
        "dataset": "FEKRY synthetic Arabizi pairs",
        "dataset_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "train": len(train),
        "held_out": len(test),
        "lexicon_entries": len(vocab),
        "cer": cer(refs, hypotheses),
        "copy_cer": cer(refs, [row["text"] for row in test]),
    }
