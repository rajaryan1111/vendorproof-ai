"""Bounded, literal retrieval from approved extraction reports for human inspection."""

import re
from typing import Literal

Topic = Literal["identity", "bank", "validity"]
LABELS: dict[Topic, tuple[str, ...]] = {
    "identity": (
        "legal company name",
        "legal name",
        "company name",
        "trading name",
        "registered business name",
        "policyholder",
    ),
    "bank": (
        "account holder name",
        "account holder",
        "beneficiary name",
        "beneficiary",
        "payee",
        "bank name",
    ),
    "validity": (
        "valid until",
        "valid through",
        "expiry date",
        "expiration date",
        "expires",
        "coverage start",
        "effective date",
    ),
}
PATTERNS = {
    topic: re.compile(
        r"(?<!\w)(?:" + "|".join(map(re.escape, words)) + r")(?!\w)", re.IGNORECASE
    )
    for topic, words in LABELS.items()
}


def safe(value):
    if value and re.search(
        r"(?:\d[ -]?){9,}|\b[A-Z]{2}\d{2}[ A-Z0-9]{10,}", value, re.IGNORECASE
    ):
        return "[restricted]"
    return value


def passages(pages, topic: Topic):
    hits = []
    matches = 0
    for page in pages:
        for index, segment in enumerate(page["segments"]):
            text = segment["text"]
            for match in PATTERNS[topic].finditer(text):
                matches += 1
                if len(hits) >= 4:
                    continue
                start, end = match.span()
                # Preserve literal text and code-point coordinates in the source segment.
                line_start = text.rfind("\n", 0, start) + 1
                newline = text.find("\n", end)
                line_end = len(text) if newline < 0 else newline
                prefix, suffix = text[line_start:start], text[end:line_end]
                following = None
                if not suffix.strip(" :\t") and newline >= 0:
                    suffix += "\n" + text[newline + 1 :].partition("\n")[0]
                elif (
                    not suffix.strip(" :\t")
                    and segment["method"] == "ocr"
                    and index + 1 < len(page["segments"])
                ):
                    neighbor = page["segments"][index + 1]
                    if neighbor["method"] == "ocr":
                        following = {
                            "segment": index + 1,
                            "text": safe(neighbor["text"])[:96],
                        }
                before, after = safe(prefix)[-48:], safe(suffix)[:96]
                hits.append(
                    {
                        "page": page["number"],
                        "segment": index,
                        "start": start,
                        "end": end,
                        "method": segment["method"],
                        "before": before,
                        "match": match[0],
                        "after": after,
                        "clipped": len(prefix) > 48 or len(suffix) > 96,
                        "next_line": following,
                    }
                )
    return {"matches": matches, "passages": hits}
