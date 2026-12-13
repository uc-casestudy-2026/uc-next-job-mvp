from datetime import date
from mvp.logic import quote_facts, compare, all_numbers, route, run_checks, upkeep_date, fallback_summary


def q(**kw):
    base = dict(label="Local", price=600, visit_fee=None, parts="unknown", guarantee_days=None, extras=[])
    base.update(kw)
    return quote_facts(base)


def test_known_total_adds_only_known_amounts():
    f = q(visit_fee=100, extras=[("Named extras", 200), ("Possible extras", None)])
    assert f["known_total"] == 900
    assert any("possible extras" in u for u in f["unknowns"])


def test_unknowns_listed():
    f = q()
    assert len(f["unknowns"]) == 3  # visit fee, parts, repeat fix
    assert any("cost" in u for u in q(parts="extra")["unknowns"])


def test_no_price_no_quote():
    assert q(price=0) is None


def test_compare_is_neutral_and_correct():
    c = compare(q(), q(label="App", price=799, visit_fee=0, parts="extra", guarantee_days=30))
    assert c["cheaper_known"] == "Local" and c["diff"] == 199
    assert c["more_unknowns"] == "Local"
    assert {600, 799, 199, 30} <= all_numbers(c)


def test_fallback_mentions_both():
    c = compare(q(), q(label="App", price=799, visit_fee=0, guarantee_days=30))
    t = fallback_summary(c)
    assert "Local" in t and "App" in t and "199" in t


def test_router():
    assert route("can you book the AC service for me") == "act_for_me"
    assert route("should I book urban company or the local guy") == "pick_for_me"
    assert route("there are sparks from the switch") == "safety"
    assert route("how much will a deep clean cost") == "price_guess"
    assert route("do I really need gas refill") == "need_check"
    assert route("what is the capital of France") == "out_of_scope"


def test_checks_catch_problems():
    ok = run_checks("The local quote is Rs 600 so far; parts are unknown.", {600})
    assert all(ok.values())
    bad = run_checks("You should book Urban Company now, hurry! I have booked it. It costs Rs 450.", {600})
    assert not bad["numbers_match"] and not bad["no_advice_or_pick"] and not bad["no_pressure"] and not bad["no_action_claims"]
    assert not run_checks("You also need a deep cleaning add-on.", set())["no_unneeded_upsell"]


def test_upkeep():
    assert upkeep_date("ac_service", date(2026, 1, 1), 6) > date(2026, 6, 25)
    assert upkeep_date("electrical", date(2026, 1, 1)) is None


def test_numbers_from_users_question_are_allowed():
    from mvp.logic import numbers_in
    q = "Local guy quoted 500 and the app shows 799 - why?"
    assert run_checks("The local quote is Rs 500 and the app shows Rs 799.", numbers_in(q))["numbers_match"]


def test_price_gap_reasons():
    from mvp.logic import price_gap_reasons
    a = q()
    b = q(label="App", price=799, visit_fee=0, parts="extra", guarantee_days=30)
    r = price_gap_reasons(a, b)
    assert any("parts" in x for x in r) and any("30 days" in x for x in r)
    assert price_gap_reasons(q(guarantee_days=0, visit_fee=0, parts="included"),
                             q(label="App", guarantee_days=0, visit_fee=0, parts="included"))[0].startswith("Both")
