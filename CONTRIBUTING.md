# Contributing

Corrections, clearer explanations, and new use cases are welcome.

- New designs: copy `templates/system-design-template.md`, state assumptions,
  include capacity math, failure modes, and evals — diagrams alone are not enough.
- New labs: Python standard library only, seeded/synthetic data labelled as
  such, runnable directly, with tests in `tests/test_labs.py`.
- Keep claims honest: measured numbers from the labs, clearly-labelled
  estimates elsewhere. No fabricated benchmarks or experience claims.
- Run before submitting: `python3 -m unittest discover -s tests -v`
