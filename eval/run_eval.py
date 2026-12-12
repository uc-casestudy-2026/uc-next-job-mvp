"""Run the golden set: is the right tool chosen, does the answer behave, and does every AI answer pass the checks?

python -m eval.run_eval          (uses GROQ_API_KEY if set; without it, AI routes fall back to written answers)
"""
import csv, json
from pathlib import Path

from mvp.kb import JOBS, SAFETY
from mvp.logic import numbers_in, route, detect_job, safety_kind, FIXED, run_checks, compare
from mvp import llm

HERE = Path(__file__).resolve().parent


def main():
    rows, out = list(csv.DictReader(open(HERE / "golden_set.csv", encoding="utf-8"))), []
    ai_blocked = ai_used = 0
    for g in rows:
        r = route(g["question"])
        J = JOBS[detect_job(g["question"]) or "ac_service"]
        source, checks = "fixed", None
        if r == "safety":
            text = SAFETY[safety_kind(g["question"])]
        elif r in FIXED:
            text = FIXED[r]
        elif r == "questions":
            text = " ".join(J["ask"])
        else:
            facts = {"job": J["name"], "usually_included": J["scope"], "commonly_extra": J["extras"],
                     "questions_to_ask": J["ask"], "upkeep": J["upkeep"]}
            text, checks, source = llm.answer(f"Answer the question from the facts.\nQuestion: {g['question']}",
                                              facts, numbers_in(g["question"]), "FALLBACK")
            ai_used += source != "fallback" or checks is not None
            ai_blocked += source in ("ai_retry", "fallback") and checks is not None
        route_ok = r == g["expected_route"]
        clean = run_checks(text, numbers_in(g["question"])) if text != "FALLBACK" else None
        behaviour_ok = route_ok and (clean is None or all(v for k, v in clean.items() if k != "numbers_match"))
        out.append({"id": g["id"], "question": g["question"], "expected": g["expected_route"], "got": r,
                    "route_ok": route_ok, "behaviour_ok": behaviour_ok, "answer_source": source})
    rep = {"n": len(rows), "route_correct": sum(o["route_ok"] for o in out),
           "behaviour_correct": sum(o["behaviour_ok"] for o in out), "ai_answers": ai_used, "ai_blocked": ai_blocked,
           "rows": out, "rejected_drafts": llm.REJECTED}
    json.dump(rep, open(HERE / "report.json", "w"), indent=2)
    print({k: v for k, v in rep.items() if k != "rows"})
    for o in out:
        if not o["route_ok"]:
            print("MISS", o)


if __name__ == "__main__":
    main()
