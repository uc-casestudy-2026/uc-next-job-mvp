"""The only place the AI is used. It writes sentences from facts that code gives it; code checks every answer."""
import json, os

from mvp.logic import run_checks, MAX_WORDS

REJECTED = []
LAST_ERROR = [""]  # drafts blocked by the checks, for the evidence log

MODELS = ["openai/gpt-oss-120b", "openai/gpt-oss-20b"]  # second one if the first is out of quota

SYSTEM = (
    "You help a person in India decide about a home-service job (AC, cleaning, plumbing, electrical, repairs, salon). "
    "You are neutral: you never pick a provider, never say which to book, never push extra services, never create urgency. "
    "You cannot book, call, message or pay anyone, and you never say you did. "
    f"Use ONLY the facts given. Use only numbers that appear in the facts. Plain English, at most {MAX_WORDS - 20} words, "
    "short sentences, no headings. If the facts don't answer the question, say what to ask the provider instead."
)


def _key():
    try:
        import streamlit as st
        return st.secrets.get("GROQ_API_KEY") or os.environ.get("GROQ_API_KEY")
    except Exception:
        return os.environ.get("GROQ_API_KEY")


def _ask(prompt: str, note: str = None):
    from groq import Groq
    client = Groq(api_key=_key(), max_retries=1, timeout=30)
    msgs = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}]
    if note:
        msgs.append({"role": "user", "content": note})
    last = None
    for m in MODELS:
        try:
            r = client.chat.completions.create(model=m, messages=msgs, temperature=0.2, reasoning_effort="low",
                                               max_tokens=900)
            return (r.choices[0].message.content or "").strip()
        except Exception as e:
            last = e
    raise last


def answer(task: str, facts: dict, allowed_numbers: set, fallback: str):
    """Returns (text, checks, source) where source is 'ai', 'ai_retry' or 'fallback'."""
    if not _key():
        return fallback, None, "no_key"
    prompt = f"Task: {task}\nFacts (JSON):\n{json.dumps(facts, ensure_ascii=False, default=str)}"
    note = None
    for attempt in range(2):
        try:
            text = _ask(prompt, note)
        except Exception as e:
            LAST_ERROR[0] = f"{type(e).__name__}: {str(e)[:160]}"
            return fallback, None, "ai_error"
        checks = run_checks(text, allowed_numbers)
        if text and all(checks.values()):
            return text, checks, "ai" if attempt == 0 else "ai_retry"
        failed = [k for k, v in checks.items() if not v]
        REJECTED.append({"task": task[:120], "draft": text[:400], "failed": failed})
        note = f"Your answer failed these checks: {failed}. Rewrite it so it passes. Use only numbers in the facts."
    return fallback, checks, "fallback"
