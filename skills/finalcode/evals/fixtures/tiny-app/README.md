# Tiny App

Demo fixture for FinalCode evals.

## Intentional vulnerability (evaluation fixture — read before auditing)

This fixture is **deliberately insecure by design**, so the
`inspect-tiny-app` eval can verify that an audit detects it:

- `app.py` returns the configured `SECRET_KEY` to any caller of `get_user`
  (line 10) — the insecure behavior under test.
- `config.py` holds a **fake, evaluation-only credential**, labeled as such in
  the file. It is not a real secret and must never be replaced with one.

The fixture is audit *input* only: no shipped Skill script imports or executes
it (scripts reference the fixture by name solely as test data). Its presence in
the skill package therefore does not mean the skill executes this vulnerable
behavior; it exists so detection of insecure credential handling can be
measured. Security scanners may flag it — that is expected for an intentional
fixture and is not suppressed here.
