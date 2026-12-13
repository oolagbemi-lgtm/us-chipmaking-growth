"""Classify fab news items as award, delay, or progress.

Two methods:
  * keyword rules (always available, no internet or key needed)
  * an LLM (optional): set the ANTHROPIC_API_KEY environment variable and install `anthropic`.
Both are scored against hand labels with accuracy and Cohen's kappa.
"""
import os
import re
import pandas as pd
from sklearn.metrics import accuracy_score, cohen_kappa_score, confusion_matrix

LABELS = ["award", "delay", "progress"]

RULES = {
    "delay": r"\b(delay\w*|push\w* back|later than planned|moves? .* from \d{4} to \d{4}|instead of|pushes production)\b",
    "award": r"\b(award|terms|memorandum|incentives?|funding|equity stake|grants?)\b",
    "progress": r"\b(starts? construction|begins?|accelerat\w*|construction continues|volume production)\b",
}


def keyword_label(text: str) -> str:
    t = text.lower()
    for label in ["delay", "progress", "award"]:  # order matters: a delayed award is a delay
        if re.search(RULES[label], t):
            return label
    return "progress"


def llm_label(texts):
    """Label texts with Claude. Returns None if no API key or package is available."""
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        return None
    try:
        import anthropic
    except ImportError:
        print("  anthropic package not installed; skipping LLM labels (pip install anthropic)")
        return None
    client = anthropic.Anthropic(api_key=key)
    model = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-4-5")
    out = []
    for text in texts:
        msg = client.messages.create(
            model=model, max_tokens=5,
            messages=[{"role": "user", "content":
                       "Classify this semiconductor fab news item as exactly one word: "
                       "award (government funding or incentives), delay (schedule pushed out), "
                       f"or progress (construction or production moving forward).\n\nItem: {text}\n\nLabel:"}])
        word = msg.content[0].text.strip().lower().split()[0].strip(".,")
        out.append(word if word in LABELS else "progress")
    return out


def classify(news: pd.DataFrame):
    df = news.copy()
    df["keyword_label"] = df["text"].apply(keyword_label)
    scores = {"keyword": {
        "accuracy": round(accuracy_score(df["hand_label"], df["keyword_label"]), 3),
        "kappa": round(cohen_kappa_score(df["hand_label"], df["keyword_label"]), 3)}}
    llm = llm_label(df["text"].tolist())
    if llm is not None:
        df["llm_label"] = llm
        scores["llm"] = {"accuracy": round(accuracy_score(df["hand_label"], df["llm_label"]), 3),
                         "kappa": round(cohen_kappa_score(df["hand_label"], df["llm_label"]), 3)}
    else:
        scores["llm"] = "skipped (set ANTHROPIC_API_KEY to enable)"
    cm = pd.DataFrame(confusion_matrix(df["hand_label"], df["keyword_label"], labels=LABELS),
                      index=[f"true_{l}" for l in LABELS], columns=[f"pred_{l}" for l in LABELS])
    df["year"] = df["date"].dt.year
    by_year = df.pivot_table(index="year", columns="hand_label", values="text", aggfunc="count", fill_value=0)
    return df, scores, cm, by_year
