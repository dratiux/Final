# tiny-app — executable benchmark fixture (P23)

The one pipeline-validated benchmark (ADR-003). Default structural validation
of the other nine benchmarks proves nothing about execution; they remain
quarantined-unverified (see `benchmarks/README.md`).

- `source/` — byte-identical copies of `skills/finalcode/evals/fixtures/tiny-app/`
  (deliberately insecure eval fixture with a fake, documented credential; never
  replace it with a real secret). The pipeline runs the deterministic scripts
  *over* this tree read-only; it never imports or executes the fixture's code.
- `fixture.json` — fixture identity/version, per-file SHA-256 manifest,
  candidate script roles, and pipeline configuration.
- `expected.json` — blessed normalized results from an actual execution
  (scanner observations/digests, health score, verdict), with the candidate
  digests it was blessed from. Golden semantics: comparison reference only.
  Never auto-refresh; an update requires re-running the pipeline, reviewing
  the normalized diff, and recording the reason here.

Run it:

```
python3 benchmarks/scripts/validate-regression.py --pipeline
```

Any fixture-byte change, expected/candidate mismatch, execution failure,
timeout, malformed output, or repeat-run nondeterminism fails the pipeline
with a named drift kind (see the report JSON).
