"""
Lightweight lexicon-based sentiment scoring for news headlines/descriptions,
using VADER (Valence Aware Dictionary and sEntiment Reasoner).

VADER looks up words against a hand-tuned lexicon and combines them with a
few rules (negation, intensifiers, punctuation) into a "compound" score from
-1 (most negative) to +1 (most positive). It runs entirely locally, needs no
API key or network call, and -- while tuned on social media text rather than
financial news specifically -- is a reasonable, fast starting point for a
Week 2 skeleton. A more sophisticated approach (a finance-tuned model) can
replace this later without changing anything else, since callers just get a
single float back.
"""
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

_analyzer = SentimentIntensityAnalyzer()


def score_text(title: str, description: str | None = None) -> float:
    """
    Returns a compound sentiment score in [-1.0, 1.0] for the given text.
    Combines title + description (when present) into one scored string,
    since headlines alone are often too short for the lexicon to find much.
    """
    text = title if not description else f"{title}. {description}"
    return _analyzer.polarity_scores(text)["compound"]
