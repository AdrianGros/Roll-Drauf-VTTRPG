# FV18 PostgreSQL T25: observed failure and bounded investigation

Status: Discover; no application or test implementation change. Retention: permanent.
Input: full gauntlet on frozen fingerprint506877f3… (29November), the unchanged isolated
case and the current capture-enabled full rerun. The navigation release remains gated.

## Observed evidence

The completed full run reports0 new unit failures (1961 outcomes,43 approved known red),
and one new PostgreSQL failure:
`tests/creation_engine/test_ce_public.py::test_t25_competing_processes_order_delivery_and_revocation`.
The other55 known failures remain unchanged. Its PG stage reports434 passed/13 failed,
versus435/12 in the unchanged baseline. The tool's summary retained the node name but
discarded pytest stdout and the temporary JUnit directory, so the actual failed assertion
or worker traceback is unavailable. This prevents causal attribution from that run.

The exact test then passed unchanged in35.64seconds in a fresh throwaway PostgreSQL16
container using55495/55432 and database `ce_test`. No production or lane DB was used.
That isolated pass is not a replacement for a green full verdict. Source/tests/timeouts,
selection and the known-failure list are unchanged.

The30November rerun executes the original default `tools.gauntlet.main()` with the same
arguments and verdict logic. A temporary wrapper only preserves each pytest subprocess's
already captured stdout/stderr and JUnit outside Git in a protected directory. It changes
no tests, workers, filters or deadlines. This will retain evidence if the failure recurs.

## Source inventory and supported hypotheses

`test_ce_public.py:311–357` creates a spawn-context Queue. The delivery callback sets
`entered`, waits up to20seconds, then calls `results.put("delivered")`. Only after the parent
sees `entered` does it spawn the revocation process and wait for its `ready` signal; it then
releases delivery and asserts Queue receive order `delivered, revoked`, child exit codes and
post-revocation `NOT_FOUND`.

`store/public.py:261–305` registers the bounded enqueue callback in the transaction's commit
callbacks with policy locks held. Its contract concerns authorized enqueue, rather than an
assumption about when another process reads a buffered test message. No store change is
chosen or claimed here, and the retired G1 interface is not being restored.

Two source-level harness concerns deserve evidence:

- Medium, **cross-producer observation order**. Python queues buffer writes through a
  feeder thread, and messages from different producers can arrive in a different order.
  This is documented in the [Python3.12 multiprocessing reference](https://docs.python.org/3.12/library/multiprocessing.html#pipes-and-queues).
  A controlled probe makes the first put return before allowing the second producer,
  holds only the first serialization, and observes `revoked, delivered`. This proves that
  Queue call order alone cannot establish its receive-order assertion. It does not prove
  this was the historical T25 failure.
- Medium, **cold startup inside a held callback**. The test starts the second Python process
  only after entering the delivery callback's20second wait. Its imports/initialization and
  the parent's separate ready wait consume that held interval. A timeout here could reflect
  fixture startup rather than the authorization ordering under test. No actual timeout
  traceback was retained, so this remains a hypothesis.

No hypothesis is an application security finding or a claimed fix. Preserve the intended
concurrent revocation/delivery proof, actual child exit checks and post-revocation refusal.
Do not sort away the event-order invariant, weaken deadlines, skip the case or add it to the
approved known-failure list to obtain green.

## Next step

Inspect the capture-enabled full result. If red, retain and read its actual failure before
choosing bounded Apply; if green, record the earlier non-reproduction and retain this FV18
harness finding without claiming its cause fixed. Any later test-harness correction needs
controlled evidence of the original false observation and preservation of the real ordering
and refusal invariants, followed by targeted checks and a fresh full gauntlet.
