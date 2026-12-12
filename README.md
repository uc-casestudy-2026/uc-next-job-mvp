# Next Job Check — concept prototype

A product case study MVP on Urban Company repeat booking. **Not affiliated with Urban Company. Not a booking tool.**

When the next home job comes up, the customer enters the quotes they have (a local person, an app such as Urban Company).
The app compares them like for like (known total, parts, free repeat fix, what is still unknown), lists the questions
that settle the unknowns, and can add an upkeep reminder to their calendar.

- **Code** does every number and never invents a price; it uses only what the customer types.
- **A router** picks the tool for each question before any AI runs (safety, compare, questions, need check, upkeep, explain).
  Booking/contact requests, price guesses and "pick for me" get fixed answers.
- **AI** (Groq, gpt-oss) writes short explanations only from facts code gives it.
- **Six code checks** on every AI answer: numbers match, no advice/picking, no pressure, no action claims, no upsell, length.
  Retry once, then a written answer from code.
- **Golden set**: `eval/golden_set.csv` (25 questions). Run `python -m eval.run_eval`.
- It never books, calls, messages or pays anyone, and never scrapes or contacts Urban Company.

Run: `pip install -r requirements.txt && streamlit run app.py` · Tests: `pytest -q`
