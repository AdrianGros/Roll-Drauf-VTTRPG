# FV18/R0 library browser fixture transaction isolation

Bounded verification-environment correction, not a production database change.

Two unchanged preserved runs were red after successful HTTP201 saves: one library-copy waiter timed out, another found no entry on the second device. Their exact original timing causes were not captured; do not claim those individual failures causally explained from a retry.

A deterministic control using the actual TestingConfig/Flask-SQLAlchemy app demonstrates a structural harness fault. The in-memory fixture uses StaticPool: reader and writer contexts share one DBAPI connection. The reader sees the uncommitted inserted row; closing that reader context rolls it back; the writer then commits successfully but the final count is0. With a temporary file-backed SQLite/QueuePool, the reader gets its own connection and sees0 until commit; the final count is1. Control: `/tmp/r0-sqlite-pool-rollback-control-20261202.json`. This matches the shared fixture and the existing waiter's repeated reader-context close, and independently justifies fixing the unsafe fixture.

Set TestingConfig's URI to a unique file under that test's tmp_path before create_app, using the existing monkeypatch fixture. Retain the actual threaded HTTP server, requests, models, production CSP, roles, data and cleanup. Dispose the fixture engine at teardown. Do not change any test/helper body except the shared `site` fixture, its signature and imports; retain every assertion, count, timeout, loop, input and known-failure entry. No sleeps, forced clicks, skips, mocked project writes or production changes.

Acceptance: archive the original fixture and deterministic memory/file control, compare ASTs of every other function unchanged, run the14preserved browser cases and the12R0real-server recovery cases that use this fixture; retain previous40native/capability positives and exact20client compatibility controls whose code is unaffected. Then final quick/default full and live release. Report the two earlier red runs and fixture change explicitly. No source-level claim that library application behavior was repaired by a test-fixture change.
