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

## Captured recurrence30November evening

The Undo candidate's exact frozenec7b9f7b defaultfull completed RED at21:32:43UTC:
1917unitpass/43approvedknown/3skip;434PGpass/12approvedknown+1newT25failure. Lint68files
green,0healed;55knownlist unchanged. The retained JUnit now proves the actual failed
assertion was entered.wait(20)==false at test_ce_public.py341. Delivery/revocation receive
ordering and post-revocation refusal were not reached. No child exception was present in
the captured pytest log. Thus the earlier Queue-order probe is NOT the cause established
for this occurrence. The cause of failing to enter the callback remains unconfirmed.

No primary application/test/assertion/deadline/known-list change followed. A focused external
trace ran the original worker functions with timing wrappers only, in its own throwawayPG16
on55495/55432. It passed: delivery target bootstrap0.308s, testmodule imported2.589s,
gatewaybuilt2.612s, entered.set3.795s; revocation started3.800s, imported6.656s, ready6.682s;
workers finished6.730/7.839s relative to first process start. This is diagnostic evidence,
not a replacement full verdict or a claimed fix. A separate direct testmodule import took
3.895s in the correct Python3.12venv. An earlier host-python attempt lacked pytest and
provides no timing evidence. No inference about CPU/focus/DB waits is established.

An unchanged defaultfull recheck started21:38UTC in independent transient service
vtt-fv09-optional-undo-gauntlet-recheck-20261130. Browser jobs are paused for this run.
A read-only monitor samples only that run's disposable ce_test activity/wait types and
blocker IDs every2s, with hashed query identities and no raw data/credentials. It changes
no test selection, arguments, process deadlines, assertions or verdict rules. The unit
stage completed1917pass/43known/3skip; PostgreSQL/finalfingerprint remain pending at21:50.
Recheck output/captures: /tmp/fv09-optional-undo-full-recheck-20261130* and
/tmp/fv09-optional-undo-full-recheck-capture-20261130/. All protected outsideGit.

The Undo release is blocked by its RED firstfull until a fresh exact-source completed
green verdict exists. A subsequent pass would verify that source, not establish a T25
root cause or close the retained FV18 stability investigation. Do not mark the case known,
weaken/sort away its intended ordering, change deadlines or modify production to hide it.
