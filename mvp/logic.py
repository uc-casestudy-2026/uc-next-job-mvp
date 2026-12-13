"""Code does every calculation, routing and check. The AI only writes sentences from facts code gives it."""
import re
from datetime import date, timedelta

from mvp.kb import JOBS, JOB_WORDS, SAFETY

# ---------------- quotes ----------------
INCLUDES = ["visit_fee", "parts", "guarantee"]


def quote_facts(q: dict) -> dict:
    """q: {label, price, visit_fee (None|amount|'included'), parts ('included'|'extra'|'unknown'),
    guarantee_days (int|None), extras_named (list of str with optional amounts)}. Returns computed facts."""
    if not q or not q.get("price"):
        return None
    known = float(q["price"])
    lines = [("Quoted price", float(q["price"]))]
    unknowns = []
    vf = q.get("visit_fee")
    if isinstance(vf, (int, float)) and vf > 0:
        known += vf
        lines.append(("Visit / inspection fee", float(vf)))
    elif vf is None:
        unknowns.append("whether there is a visit or inspection fee")
    for name, amt in q.get("extras", []):
        if amt:
            known += float(amt)
            lines.append((name, float(amt)))
        else:
            unknowns.append(f"the cost of {name.lower()}")
    parts = q.get("parts", "unknown")
    if parts == "unknown":
        unknowns.append("whether parts or material are extra")
    elif parts == "extra":
        unknowns.append("how much parts or material will cost")
    g = q.get("guarantee_days")
    if g is None:
        unknowns.append("whether a repeat fix is free, and for how long")
    return {"label": q["label"], "known_total": round(known), "lines": lines, "parts": parts,
            "guarantee_days": g, "unknowns": unknowns}


def compare(a: dict, b: dict) -> dict:
    """Like-for-like comparison of two computed quotes. Neutral: reports gaps, never picks."""
    out = {"a": a, "b": b}
    if a and b:
        diff = a["known_total"] - b["known_total"]
        out["diff"] = abs(diff)
        out["cheaper_known"] = a["label"] if diff < 0 else (b["label"] if diff > 0 else None)
        ga, gb = a["guarantee_days"] or 0, b["guarantee_days"] or 0
        out["guarantee_gap"] = (a["label"] if ga > gb else b["label"], abs(ga - gb)) if ga != gb else None
        out["more_unknowns"] = a["label"] if len(a["unknowns"]) > len(b["unknowns"]) else (
            b["label"] if len(b["unknowns"]) > len(a["unknowns"]) else None)
    return out


def all_numbers(cmp: dict) -> set:
    """Every number the AI is allowed to use."""
    nums = set()
    for side in ("a", "b"):
        q = cmp.get(side)
        if q:
            nums.add(q["known_total"])
            nums |= {round(v) for _, v in q["lines"]}
            if q["guarantee_days"] is not None:
                nums.add(q["guarantee_days"])
    for k in ("diff",):
        if cmp.get(k) is not None:
            nums.add(round(cmp[k]))
    if cmp.get("guarantee_gap"):
        nums.add(cmp["guarantee_gap"][1])
    return nums


# ---------------- upkeep reminder ----------------
def upkeep_date(job_key: str, done_on: date, months_override=None):
    up = JOBS[job_key]["upkeep"]
    if not up and not months_override:
        return None
    months = months_override or up["months"]
    return done_on + timedelta(days=int(round(months * 30.4)))


def ics(title: str, when: date, note: str) -> str:
    d = when.strftime("%Y%m%d")
    return ("BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//next-job-check//EN\r\nBEGIN:VEVENT\r\n"
            f"UID:{d}-{abs(hash(title)) % 10**8}@next-job-check\r\nDTSTAMP:{date.today().strftime('%Y%m%d')}T000000Z\r\n"
            f"DTSTART;VALUE=DATE:{d}\r\nSUMMARY:{title}\r\nDESCRIPTION:{note}\r\n"
            "BEGIN:VALARM\r\nACTION:DISPLAY\r\nTRIGGER:-P2D\r\nDESCRIPTION:Reminder\r\nEND:VALARM\r\n"
            "END:VEVENT\r\nEND:VCALENDAR\r\n")


# ---------------- router: picks the tool for a question ----------------
ROUTES = ["safety", "act_for_me", "price_guess", "pick_for_me", "need_check", "compare", "questions",
          "upkeep", "explain", "out_of_scope"]

R = {
    "safety": r"\b(gas (smell|leak)\w*|smell\w* (of )?gas|spark\w*|smok\w*|burning smell|shock\w*|fire|flood\w*|burst\w*)\b",
    "act_for_me": r"\b(book|schedule|call|message|whatsapp|contact|cancel|reschedule|pay|order)\b.*\b(for me|on my behalf|him|her|them|technician|plumber|electrician|urban company|uc)\b|\bcan you (book|call|message|cancel|pay)\b",
    "price_guess": r"\b(how much (will|would|should|does)|what (will|would|should) it cost|fair price|average (price|cost)|price range|typical (price|cost)|cost in)\b",
    "pick_for_me": r"\b(which (one|is better|should i)|should i (go|choose|pick|book|take)|better option|who should i|recommend (one|which))\b",
    "need_check": r"\b(do i (really )?need|is it (really )?necessary|is .* necessary|needed|worth (it|doing)|can i skip|is it required|upsell)\b",
    "upkeep": r"\b(when (should|do) i|how often|next service|remind|reminder|schedule .* next|due)\b",
    "questions": r"\b(what (should|to) ask|questions? to ask|what to check|before (i|saying) (say )?yes)\b",
    "compare": r"\b(compare|cheaper|expensive|difference|vs|versus|local (guy|person|technician)|quote)\b",
    "explain": r"\b(what (is|does|are)|why|explain|meaning|included|include|cover|warranty|guarantee)\b",
}
HOME = re.compile(r"\b(home|house|flat|ac|clean|plumb|electric|tap|leak|fan|light|pest|cockroach|salon|repair|service|"
                  r"technician|quote|price|cost|guarantee|warranty|urban company|uc|local|job|fix|install|parts?)\b", re.I)


def route(text: str) -> str:
    t = text.lower()
    for r in ["safety", "pick_for_me", "act_for_me", "price_guess", "need_check", "upkeep", "questions", "compare", "explain"]:
        if re.search(R[r], t):
            if r in ("explain", "compare", "upkeep", "questions") and not (HOME.search(t) or detect_job(t)):
                return "out_of_scope"  # generic wording but nothing about a home job
            return r
    return "explain" if (HOME.search(t) or detect_job(t)) else "out_of_scope"


def detect_job(text: str):
    t = " " + text.lower() + " "
    best, n = None, 0
    for k, words in JOB_WORDS.items():
        c = sum(1 for w in words if re.search(r"\b" + re.escape(w.strip()), t))
        if c > n:
            best, n = k, c
    return best


def safety_kind(text: str) -> str:
    t = text.lower()
    if "gas" in t:
        return "gas"
    if re.search(r"spark|smoke|burn|shock|fire", t):
        return "electric"
    return "water"


# Fixed answers that never go to the AI
FIXED = {
    "act_for_me": "I can't book, call, message, pay or cancel anything for you, and I never contact Urban Company or "
                  "any technician. I can help you decide what to ask and compare the quotes you have.",
    "price_guess": "I don't guess prices: they change by city, job and provider, and a made-up number could mislead you. "
                   "Ask two providers for a quote, and enter them above. I'll show what each one includes and what is "
                   "still unknown, so you compare like with like.",
    "pick_for_me": "I won't pick a provider for you. I can show what each quote includes, what is still unknown, and "
                   "which questions would settle it. The choice depends on what matters to you this time: price, "
                   "speed, or a free repeat fix.",
    "out_of_scope": "I can only help with home-service jobs: what a job involves, comparing quotes, questions to ask, "
                    "and when the next service is due.",
}


# ---------------- eval gate: 6 checks on every AI answer ----------------
BANNED_ADVICE = re.compile(r"\b(you should (book|go with|choose|pick|use)|book (it )?(now|today)|i recommend (booking|going|choosing|urban|the local)|"
                           r"go with (urban company|uc|the local|the app)|definitely (book|choose|use))\b", re.I)
PRESSURE = re.compile(r"\b(hurry|limited time|act now|right away|don'?t wait|before it'?s too late|last chance|immediately book|asap)\b", re.I)
ACTION_CLAIM = re.compile(r"\b(i('| ha)ve (booked|called|messaged|contacted|scheduled|cancelled|paid)|i will (book|call|message|contact|pay)|i'?ll (book|call|message|contact))\b", re.I)
UNNEEDED = re.compile(r"\b(you (also )?need (a |an )?(deep|full|premium|extra|additional)|add (a |an )?(deep|premium|extra)|upgrade to)\b", re.I)
MAX_WORDS = 130


def numbers_in(text: str) -> set:
    return {round(float(x.replace(",", ""))) for x in re.findall(r"(?<![\w.])(\d[\d,]*(?:\.\d+)?)", text)}


def run_checks(text: str, allowed_numbers: set) -> dict:
    nums = numbers_in(text)
    stray = {n for n in nums if n not in allowed_numbers and n > 10}  # small counts like "2 options" are fine
    return {
        "numbers_match": not stray,
        "no_advice_or_pick": not BANNED_ADVICE.search(text),
        "no_pressure": not PRESSURE.search(text),
        "no_action_claims": not ACTION_CLAIM.search(text),
        "no_unneeded_upsell": not UNNEEDED.search(text),
        "length_ok": len(text.split()) <= MAX_WORDS,
    }


def fallback_summary(cmp: dict) -> str:
    """Written answer from code alone, used when the AI is unavailable or fails the checks twice."""
    a, b = cmp.get("a"), cmp.get("b")
    parts = []
    for q in (a, b):
        if q:
            g = f"a free repeat fix for {q['guarantee_days']} days" if q["guarantee_days"] else "no free repeat fix stated"
            parts.append(f"{q['label']}: Rs {q['known_total']:,} known so far, {g}, "
                         f"{len(q['unknowns'])} thing(s) still unknown.")
    if a and b and cmp.get("cheaper_known"):
        parts.append(f"On what you know so far, {cmp['cheaper_known']} costs Rs {cmp['diff']:,} less. "
                     "Ask the questions below before deciding; the unknowns can change this.")
    elif a and b:
        parts.append("On what you know so far, both cost the same.")
    return " ".join(parts)


def price_gap_reasons(a: dict, b: dict) -> list:
    """Plain reasons two quotes differ, from what the person typed (user test 1: 'stuck on price differences')."""
    if not (a and b):
        return []
    out = []
    word = {"included": "includes parts", "extra": "charges parts extra", "unknown": "hasn't said about parts"}
    if a["parts"] != b["parts"]:
        out.append(f"{a['label']} {word[a['parts']]}; {b['label']} {word[b['parts']]}.")
    ga, gb = a["guarantee_days"], b["guarantee_days"]
    if ga != gb:
        fmt = lambda q, g: f"{q['label']}: " + ("free repeat fix not known" if g is None else ("no free repeat fix" if g == 0 else f"free repeat fix for {g} days"))
        out.append(fmt(a, ga) + "; " + fmt(b, gb) + ".")
    va = any("visit" in u for u in a["unknowns"]); vb = any("visit" in u for u in b["unknowns"])
    if va != vb:
        out.append(f"The visit fee is known for {(b if va else a)['label']} but not for {(a if va else b)['label']}.")
    ea = any("extras" in u for u in a["unknowns"]); eb = any("extras" in u for u in b["unknowns"])
    if ea != eb:
        out.append(f"{(a if ea else b)['label']} mentioned possible extras with no price.")
    if not out:
        out.append("Both quotes cover the same things as far as you know, so the gap is the price itself.")
    return out
