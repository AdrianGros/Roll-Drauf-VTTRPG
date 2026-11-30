# FV18 verification rework: auth test clock — Deploy (worker handoff)

Status: source edit written; **nothing has been run**. No tests, commands, git, network,
database or production actions were executed by this worker. Codex owns validation,
the simulated-delay check, focused quick/browser and the fresh default-base full gauntlet
on the final frozen fingerprint. No commit, push or release has happened.

Input: [Apply](DADM_APPLY_FV18_AUTH_TEST_CLOCK_2026-11-29.md). Worker:
`/home/admin/projects/roll-drauf-vtt-fv15-quota-20261124` at `96f2f510a`; the
auth test file was stated by Codex as byte-identical to `010a867ce` before this edit.

## Changed range

`tests/test_auth_lifetime.py`, old lines 412–434 → new lines 412–464, i.e. only the
parametrization and body of `test_invalid_or_partial_claims_are_refused`. No helper,
fixture, other test, production auth file, catalog, memo patch, proof or other handoff
was touched.

## What changed and why

- Comment (412–415): documents the 29 Nov collection-time defect — override values were
  computed at module collection, the base window at execution; a delay >100 s made
  `exp_after_until` equal `until-1`, which the guard correctly accepted.
- Parametrization: all 13 cases, names and order kept. Only the four time-dependent
  dictionaries (`window_too_long`, `window_too_short`, `started_in_future`,
  `exp_after_until`) now hold value lambdas `anchor -> int`; offsets are byte-identical
  in meaning (`+LIFE+10`, `+LIFE-10`, `+3600` / `+3600+LIFE`, `+LIFE+100`). Other
  malformed values (`...`, `"1"`, `True`, `1.5`, `"abc"`, `""`, `"magic"`) are unchanged.
  The second parameter is still a dict, so pytest IDs should stay
  `<name>-overrides<N>` (expected, not observed).
- Body: one execution anchor `int(time.time())`; overrides resolved into a new dict
  (parameters not mutated); `payload_for(..., started=anchor, ...)`; Session row
  `expires_at = anchor + LIFE`; `check_payload(payload, now=anchor)`.
- Before validation, the four time cases assert their malformed predicate against that
  anchor (exact window delta, start offset 3600 with a correct window, exp exactly 100 s
  past `until == anchor+LIFE`).
- Refusal now asserts the exact `AuthLifetimeError.code` per Apply: `claims_partial`
  (only_started/only_until), `claim_invalid` (string/bool/float types, missing_exp),
  `claims_implausible` (window too long/short, started_in_future, exp_after_until),
  `identity_invalid` (bad_sub), `jti_invalid` (empty_jti), `token_type` (wrong_type_value).
  These were derived by reading `vtt/auth/lifetime.py:check_payload` order, not by running.

## Residual notes for review

- `payload_for` (unchanged helper) still sets `iat` from its own `int(time.time())`, which
  can differ from the anchor by a second boundary. `check_payload` does not read `iat` for
  claim-bearing tokens, so this cannot affect any of the 13 outcomes; not changed because
  helpers are out of scope.
- No sleeps, timeout increases, skips, known-failure additions or deleted assertions.

## Required by Codex before release (unrun)

1. The 13 cases, including `exp_after_until` under simulated >100 s collection delay.
2. Whole `tests/test_auth_lifetime.py`.
3. Focused quick/browser, then a fresh default-base full gauntlet on the frozen
   fingerprint. The old baseline's or stopped run's verdicts do not apply.
