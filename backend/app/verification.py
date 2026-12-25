"""Grounding check: does a quoted excerpt actually appear in the text it claims to?

This is the primitive the citation mapper builds on. It answers one narrow question --
"is this quote really in that chunk?" -- and deliberately knows nothing about documents,
sections or pages, because those now come from stored records rather than from anything
the model said.

Matching is fuzzy rather than exact. A model quoting a clause will often normalise
whitespace, drop a trailing sub-clause, or fix a stray character; treating those as
fabrication would reject honest citations. A sliding window with `SequenceMatcher`
tolerates that much drift without tolerating an invented quote.

One class of drift is never tolerated: numbers. In a compliance corpus the figure
*is* the obligation ("seven (7) years" vs "three (3) months"), and a fuzzy ratio
alone happily accepts a quote whose only change is the number, because the rest of
the sentence matches. So every number in the excerpt -- digits or number words --
must also appear in the source, whatever the fuzzy score says.
"""

import difflib
import re

# A one- or two-word excerpt ("seven") can be "grounded" in almost any chunk and
# supports no claim. The model is asked for 1-2 sentences; three words is a floor,
# not a target.
_MIN_EXCERPT_WORDS = 3

_NUMBER_WORDS = {
    "zero", "one", "two", "three", "four", "five", "six", "seven", "eight",
    "nine", "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen",
    "sixteen", "seventeen", "eighteen", "nineteen", "twenty", "thirty",
    "forty", "fifty", "sixty", "seventy", "eighty", "ninety", "hundred",
    "thousand", "million",
}

_DIGITS = re.compile(r"\d[\d,]*(?:\.\d+)?")
_WORDS = re.compile(r"[a-z]+")


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def _numbers_in(text: str) -> set[str]:
    """Numbers as comparable tokens: digits normalised, number words as-is."""
    numbers = set()
    for raw in _DIGITS.findall(text):
        value = raw.replace(",", "")
        # "07" and "7" are the same figure; "7.0" and "7" too.
        numbers.add(str(int(float(value))) if float(value).is_integer() else value)
    numbers.update(word for word in _WORDS.findall(text) if word in _NUMBER_WORDS)
    return numbers


def excerpt_is_grounded(excerpt: str, source: str, threshold: float) -> bool:
    """Does something close to `excerpt` appear in `source`?

    `source` is expected to be already normalised (see `normalize`).
    """
    norm_excerpt = normalize(excerpt)
    if len(norm_excerpt.split()) < _MIN_EXCERPT_WORDS:
        return False
    if not _numbers_in(norm_excerpt) <= _numbers_in(source):
        return False
    if norm_excerpt in source:
        return True

    window = len(norm_excerpt)
    step = max(1, window // 4)
    for start in range(0, max(1, len(source) - window), step):
        candidate = source[start : start + window + step]
        if difflib.SequenceMatcher(None, norm_excerpt, candidate).ratio() >= threshold:
            return True
    return False
