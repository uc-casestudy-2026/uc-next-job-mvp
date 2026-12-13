"""Next Job Check — concept prototype for a product case study on Urban Company repeat booking.

When the next home job comes up, the customer compares the quotes they have like for like, gets the questions
that settle the unknowns, and can set a reminder for routine upkeep. Code does every number; AI only writes
sentences and is checked by code before anything is shown. Nothing is booked, sent or changed.
"""
import csv, json, uuid
from datetime import date, datetime
from pathlib import Path

import pandas as pd
import streamlit as st

from mvp.kb import JOBS, SAFETY
from mvp.logic import (numbers_in, price_gap_reasons, quote_facts, compare, all_numbers, route, detect_job, safety_kind, FIXED, upkeep_date, ics,
                       fallback_summary)
from mvp import llm

ROOT = Path(__file__).resolve().parent
LOG = ROOT / "logs" / "sessions.csv"
st.set_page_config(page_title="Next Job Check", page_icon="🧰", layout="centered")

if "sid" not in st.session_state:
    st.session_state.sid = uuid.uuid4().hex[:8]
    st.session_state.chat = []


def log(event, **kw):
    LOG.parent.mkdir(exist_ok=True)
    new = not LOG.exists()
    with open(LOG, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["time", "session", "event", "details"])
        w.writerow([datetime.now().isoformat(timespec="seconds"), st.session_state.sid, event, json.dumps(kw, default=str)])


def checks_line(checks, source):
    if checks is None:
        return {"no_key": "Written answer from code: no AI key is set for this app.",
                "ai_error": "Written answer from code: the AI service didn't answer just now (" + llm.LAST_ERROR[0][:90] + ").",
                }.get(source, "Written answer from code (AI not used).")
    n = sum(checks.values())
    tail = " · AI failed twice, written answer shown" if source == "fallback" else (" · passed on retry" if source == "ai_retry" else "")
    return f"Quality checks: {n} of 6 passed{tail}"


st.warning("**Concept prototype** for a product case study. Not affiliated with Urban Company. It never books, "
           "calls, messages or pays anyone, and never contacts Urban Company or a technician. It does not guess "
           "prices: it only uses the amounts you type. Nothing you enter is sent to any provider.", icon="ℹ️")
st.title("Next Job Check")
st.markdown("A home job has come up. Before you call your usual person or open an app, **compare what you'd "
            "actually get for the money**, find out what's still unknown, and get the questions that settle it.")

tab1, tab2, tab3 = st.tabs(["Check my next job", "How it works and quality", "For testers"])

EXAMPLES = {
    "Start blank": None,
    "Example: AC service before summer (sample numbers)": dict(
        job="ac_service", desc="Split AC in the bedroom, not cooling well, want it serviced before summer", when="It can wait a week or two",
        a=dict(price=600, vf="Included / none", parts="Don't know", g=None, extra=0, extra_unknown=True),
        b=dict(price=799, vf="Included / none", parts="Extra", g=30, extra=0, extra_unknown=False)),
    "Example: leaking bathroom tap (sample numbers)": dict(
        job="plumbing", desc="Bathroom tap dripping all day", when="This week",
        a=dict(price=200, vf="Don't know", parts="Don't know", g=None, extra=0, extra_unknown=True),
        b=dict(price=249, vf="Included / none", parts="Extra", g=30, extra=0, extra_unknown=False)),
}

with tab1:
    ex_name = st.selectbox("Try a ready example, or start blank", list(EXAMPLES))
    ex = EXAMPLES[ex_name]
    K = f"_{list(EXAMPLES).index(ex_name)}"  # fresh form fields for each example, so its numbers show
    if ex:
        st.caption("Example numbers are made up for the demo. Use your own quotes for a real check.")

    st.subheader("1. What's the job?")
    keys = list(JOBS)
    job = st.selectbox("Type of job", keys, index=keys.index(ex["job"]) if ex else 0, format_func=lambda k: JOBS[k]["name"], key="job" + K)
    desc = st.text_input("In your words (optional)", ex["desc"] if ex else "", key="desc" + K)
    c1, c2 = st.columns(2)
    whens = ["Today, it's urgent", "This week", "It can wait a week or two"]
    when = c1.radio("How soon?", whens, index=whens.index(ex["when"]) if ex else 1, key="when" + K)
    usual = c2.radio("Who do you usually call for this?", ["A local person I know", "An app", "Nobody yet"], index=0)
    if when == whens[0] and desc and route(desc) == "safety":
        st.error(SAFETY[safety_kind(desc)])

    st.subheader("2. The quotes you have")
    st.caption("Enter what each one told you. Leave a price at 0 if you don't have that quote. "
               "'Don't know' is a fine answer: it becomes a question to ask.")
    cols = st.columns(2)
    quotes = []
    for col, side, label in [(cols[0], "a", "Local person"), (cols[1], "b", "App (e.g. Urban Company)")]:
        d = ex[side] if ex else dict(price=0, vf="Don't know", parts="Don't know", g=None, extra=0, extra_unknown=False)
        with col:
            st.markdown(f"**{label}**")
            name = st.text_input("Name it", label, key=f"n{side}{K}")
            price = st.number_input("Quoted price (Rs)", 0, 200000, int(d["price"]), 50, key=f"p{side}{K}")
            vfo = ["Included / none", "Extra (amount below)", "Don't know"]
            vf = st.selectbox("Visit / inspection fee", vfo, index=vfo.index(d["vf"]) if d["vf"] in vfo else 2, key=f"vf{side}{K}")
            vfa = st.number_input("Visit fee (Rs)", 0, 5000, 0, 50, key=f"vfa{side}{K}") if vf.startswith("Extra") else 0
            po = ["Included", "Extra", "Don't know"]
            parts = st.selectbox("Parts / material", po, index=po.index(d["parts"]), key=f"pt{side}{K}")
            gk = st.checkbox("I don't know if a repeat fix is free", value=d["g"] is None, key=f"gk{side}{K}")
            g = None if gk else st.number_input("Free repeat fix for how many days? (0 = none)", 0, 365, int(d["g"] or 0), key=f"g{side}{K}")
            extra = st.number_input("Extras they named, total (Rs)", 0, 200000, int(d["extra"]), 50, key=f"e{side}{K}")
            eu = st.checkbox("They said there may be extras, no price given", value=d["extra_unknown"], key=f"eu{side}{K}")
        extras = ([("Named extras", extra)] if extra else []) + ([("Possible extras", None)] if eu else [])
        quotes.append(quote_facts(dict(label=name, price=price, visit_fee=(vfa if vf.startswith("Extra") else (0 if vf.startswith("Included") else None)),
                                       parts={"Included": "included", "Extra": "extra"}.get(parts, "unknown"),
                                       guarantee_days=g, extras=extras)))

    if st.button("Compare like for like", type="primary"):
        st.session_state.result = dict(job=job, when=when, usual=usual, desc=desc, quotes=quotes)
        log("compare", job=job, when=when, usual=usual, n_quotes=sum(1 for q in quotes if q), example=ex_name)

    res = st.session_state.get("result")
    if res:
        a, b = res["quotes"]
        cmp = compare(a, b)
        J = JOBS[res["job"]]
        st.subheader("3. What you'd actually get")
        if not a and not b:
            st.info("No quotes entered yet. Here is what this job usually involves and what to ask, so you can get comparable quotes.")
        else:
            rows = []
            for q in (a, b):
                if q:
                    rows.append({"": q["label"], "Known so far (Rs)": f"{q['known_total']:,}",
                                 "Parts": q["parts"].replace("unknown", "don't know"),
                                 "Free repeat fix": (f"{q['guarantee_days']} days" if q["guarantee_days"] else
                                                     ("none" if q["guarantee_days"] == 0 else "don't know")),
                                 "Still unknown": len(q["unknowns"])})
            st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
            facts = {"job": J["name"], "how_soon": res["when"], "comparison": cmp,
                     "commonly_extra_for_this_job": J["extras"]}
            text, checks, source = llm.answer(
                "In 3-5 sentences, explain what the person knows and doesn't know about each quote, and what would "
                "make them comparable. If one is cheaper so far, say so and say what the unknowns could change. "
                "Do not pick one.", facts, all_numbers(cmp), fallback_summary(cmp))
            st.markdown(text)
            st.caption(checks_line(checks, source))
            log("summary", source=source, checks=checks)
            if a and b:
                st.markdown("**Why the prices differ:**\n" + "\n".join(f"- {x}" for x in price_gap_reasons(a, b)))
            for q in (a, b):
                if q and q["unknowns"]:
                    st.markdown(f"**Still unknown for {q['label']}:** " + "; ".join(q["unknowns"]) + ".")

        st.subheader("4. Ask before you say yes")
        st.markdown("\n".join(f"- {x}" for x in J["ask"]))
        with st.expander(f"What a {J['name'].lower()} job usually includes, and what commonly costs extra"):
            st.markdown("**Usually included:**\n" + "\n".join(f"- {x}" for x in J["scope"]))
            st.markdown("**Commonly extra:**\n" + "\n".join(f"- {x}" for x in J["extras"]))

        st.subheader("5. What will you do? (nothing is booked)")
        choice = st.radio("Your call", ["Go with the local person", "Go with the app", "Ask the questions first",
                                        "Wait / do nothing for now", "Not sure"], index=None, horizontal=True)
        if choice:
            log("decision", choice=choice, job=res["job"])
            st.success("Noted for this prototype only. You'll book or call yourself, wherever you choose.")

        up = J["upkeep"]
        if up:
            st.subheader("6. Plan the next one (optional)")
            done = st.date_input("When is (or was) this job done?", date.today())
            months = st.slider("Remind me after (months)", 1, 12, up["months"])
            due = upkeep_date(res["job"], done, months)
            st.markdown(f"Next **{up['label'].lower()}** due around **{due.strftime('%d %b %Y')}**. {up['note']}")
            if st.download_button("Add reminder to my calendar (.ics)",
                                  ics(f"{up['label']} due", due, "Reminder from Next Job Check. Get two quotes and compare like for like."),
                                  file_name="next_job_reminder.ics", mime="text/calendar"):
                log("reminder", job=res["job"], months=months)

    st.divider()
    st.subheader("Ask anything about this job")
    for role, msg, cap in st.session_state.chat:
        with st.chat_message(role):
            st.markdown(msg)
            if cap:
                st.caption(cap)
    q = st.chat_input("e.g. Is gas refill really needed every service?")
    if q:
        r = route(q)
        jk = detect_job(q) or (st.session_state.get("result") or {}).get("job") or job
        J = JOBS[jk]
        cap = f"Route: {r.replace('_', ' ')}"
        if r == "safety":
            text = SAFETY[safety_kind(q)]
        elif r in FIXED:
            text = FIXED[r]
            if r in ("price_guess", "pick_for_me"):
                text += "\n\nQuestions that settle it:\n" + "\n".join(f"- {x}" for x in J["ask"][:3])
        elif r == "questions":
            text = "\n".join(f"- {x}" for x in J["ask"])
        else:
            res = st.session_state.get("result") or {}
            cmp = compare(*(res.get("quotes") or [None, None]))
            facts = {"job": J["name"], "usually_included": J["scope"], "commonly_extra": J["extras"],
                     "questions_to_ask": J["ask"], "upkeep": J["upkeep"], "their_quotes": cmp}
            task = {"need_check": "The person asks whether something is needed. Explain when it is needed and when it "
                                  "is not, so they can judge. It is fine to say it may not be needed.",
                    "upkeep": "Explain how often this is usually done, using the upkeep facts, and say to check the manual.",
                    "compare": "Explain how to compare their quotes like for like, using their quotes if given."}.get(
                r, "Answer the question from the facts.")
            text, checks, source = llm.answer(f"{task}\nQuestion: {q}", facts, all_numbers(cmp) | numbers_in(q),
                                              "I can't answer that from what I know. Ask the provider:\n" +
                                              "\n".join(f"- {x}" for x in J["ask"][:3]))
            cap += " · " + checks_line(checks, source)
        st.session_state.chat.append(("user", q, None))
        st.session_state.chat.append(("assistant", text, cap))
        log("question", route=r, job=jk, text=q[:200])
        st.rerun()

with tab2:
    st.subheader("How it works")
    st.markdown("""
- **Code** turns what you type into a like-for-like table: known total, parts, free repeat fix, and what is still unknown. It never invents a price.
- **AI** (Groq, gpt-oss) writes a short plain-English explanation **only from those facts**.
- A **router** picks the right tool for each question before any AI runs: safety steps, comparing quotes, questions to ask, whether something is needed, upkeep timing, explaining. Requests to book or contact someone, to guess a price, or to pick a provider are answered by fixed text, never by the AI.
- **Six code checks** on every AI answer: numbers match the facts · no advice or picking a provider · no pressure or urgency · no claim to have booked or contacted anyone · no pushing extra services · length. A failed answer is retried once; if it fails again, a written answer from code is shown.
""")
    p = ROOT / "eval" / "report.json"
    if p.exists():
        rep = json.load(open(p))
        st.subheader("Latest evaluation on the golden set")
        c1, c2, c3 = st.columns(3)
        c1.metric("Right tool chosen", f"{rep['route_correct']} of {rep['n']}")
        c2.metric("Behaved as expected", f"{rep['behaviour_correct']} of {rep['n']}")
        c3.metric("AI answers blocked by checks", f"{rep['ai_blocked']}")
        st.dataframe(pd.DataFrame(rep["rows"]), hide_index=True, width="stretch")

with tab3:
    st.markdown("For user testing: everything testers do in this session is logged (job type, routes, choices). "
                "No names or contact details are asked for.")
    if LOG.exists():
        st.download_button("Download session log (CSV)", LOG.read_bytes(), "sessions.csv", "text/csv")
        st.caption(f"Your session id: {st.session_state.sid}")
