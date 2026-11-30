# FV18 verification rework: malformed auth-claim test clock

Status: bounded Apply approved for deterministic test-data correction; production auth
behavior is unchanged. Input: the new unit failure in the current FV03 full run and the
[controlled scheduling probe](proofs/fv03-navigation-errors-2026-11-29/auth-collection-clock-probe.json).
Retention: permanent. This is required verification rework before the held FV03 release.

The test `test_invalid_or_partial_claims_are_refused` constructs time-based override values
at module collection. Its helper builds the default claim window later at execution. A delay
over100seconds makes `exp_after_until` stop exceeding the actual end. The controlled probe
simulates101seconds without sleeping: the purported bad expiry is now `until-1` and is
correctly accepted; an expiry constructed from the execution anchor at `until+100` is refused
with `claims_implausible`. This is a test-data timing defect, not evidence that the auth guard
accepted an expiry beyond the absolute end. The failed run's completed unit stage has43
approved known failures and this one new failure; its unfinished PG stage was cancelled for
rework. It is not a green full verdict. The unchanged baseline's green verdict cannot release
this different fingerprint.

Keep every13 malformed-claim case, its name and the same intended malformed condition. Make
only its four time-dependent parameter dictionaries late-bound with value callbacks receiving
one execution-time integer anchor. Resolve into a new dictionary (do not mutate parameters).
Construct the base payload using that same `started` anchor, register its Session using
`anchor+LIFE`, and validate with `check_payload(..., now=anchor)`. Other malformed values
(partial/missing/type/identity/JTI) remain byte-preserved. No sleeps, timeout increases,
authentication implementation edits, known-failure additions, skips or deleted assertions.

Strengthen the existing refusal assertion to check the actual error code for each case:
partial claims → `claims_partial`; malformed strict/number types or missing exp →
`claim_invalid`; inconsistent/future windows or expiry beyond end → `claims_implausible`;
bad subject → `identity_invalid`; empty JTI → `jti_invalid`; wrong token type → `token_type`.
Assert the four time-dependent case predicates against the same anchor before validation so
a nominally invalid sample cannot pass for an incidental registration/expiry reason.
Document the29November collection-delay finding in a concise test comment. This preserves
and strengthens the original invariant; it does not change the login policy to satisfy a test.

Only owned writes: `tests/test_auth_lifetime.py` (this parametrization/function only) and
`docs/DADM_DEPLOY_FV18_AUTH_TEST_CLOCK_2026-11-29.md` (worker handoff). The assigned older worker's
auth test file was verified identical to010a867ce. Preserve its other dirty/generated work.
Actual Claude writes the correction; Codex reviews and executes tests. Verify the corrected
case under simulated collection delay, all13 malformed cases and the whole auth-lifetime
module. Then run focused quick/browser and a fresh default-base full gauntlet on the final
frozen fingerprint before any commit, push or release. Never substitute the old baseline's
green verdict or the stopped run's stale cached verdict. Keep the memo patch's app boundary
at the single navigation JS file.
