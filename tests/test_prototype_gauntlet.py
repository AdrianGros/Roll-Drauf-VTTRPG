"""The prototype gate keeps critical behavior blocking without requiring the broad suite."""
import json
from argparse import Namespace

import pytest

from tools import gauntlet as gate


@pytest.fixture
def profile(tmp_path, monkeypatch):
    (tmp_path / 'tests').mkdir()
    for name in ['core', 'feature', 'charge', 'unrelated', 'browser']:
        (tmp_path / f'tests/test_{name}.py').write_text('def test_check(): pass\n')
    (tmp_path / 'tests/test_charge.py').write_text(gate.PG_ENV_MARKERS[0])
    configuration = {'schema': 1, 'active': True, 'base': 'a' * 40,
                     'critical': ['tests/test_core.py::test_check'],
                     'rules': [{'prefixes': ['vtt/creation_engine/'],
                                'tests': ['tests/test_charge.py::test_check']}]}
    path = tmp_path / 'prototype.json'
    path.write_text(json.dumps(configuration))
    monkeypatch.setattr(gate, 'ROOT', tmp_path)
    monkeypatch.setattr(gate, 'PROTOTYPE_FILE', path)
    monkeypatch.setattr(gate, 'STATE', tmp_path / '.gauntlet')
    return configuration


def arguments():
    return Namespace(prototype=True, quick=False, base=None, no_postgres=False, browser=False,
                     workers=2, test=[], browser_test=[])


def test_changed_feature_keeps_core_checks_and_excludes_unrelated_suite(profile):
    files = [f'tests/test_{name}.py' for name in ['core', 'feature', 'charge', 'unrelated']]
    unit, database, browser = gate.prototype_selection(arguments(), ['tests/test_feature.py'], files, profile)
    assert unit == ['tests/test_core.py::test_check', 'tests/test_feature.py']
    assert database == browser == []
    unit, database, _ = gate.prototype_selection(arguments(), ['vtt/creation_engine/runtime/kernel.py'], files, profile)
    assert unit == ['tests/test_core.py::test_check']
    assert database == ['tests/test_charge.py::test_check']


def test_whole_files_do_not_duplicate_core_nodes_and_explicit_browser_checks_are_separate(profile):
    args = arguments()
    args.test = ['tests/test_core.py', 'tests/test_feature.py::test_check']
    args.browser_test = ['tests/test_browser.py::test_check']
    unit, database, browser = gate.prototype_selection(args, [], [], profile)
    assert unit == ['tests/test_core.py', 'tests/test_feature.py::test_check']
    assert database == []
    assert browser == args.browser_test


@pytest.mark.parametrize('bad', [[], ['tests/missing.py::test_check'], ['../test_core.py'], [17]])
def test_empty_or_invalid_critical_profile_is_refused(profile, bad):
    profile['critical'] = bad
    gate.PROTOTYPE_FILE.write_text(json.dumps(profile))
    with pytest.raises(gate.GauntletUnavailable):
        gate.load_prototype()


@pytest.mark.parametrize('outcome', ['skipped', 'failed', None])
def test_required_parameter_cannot_be_missing_or_nonpassing(outcome):
    selector = 'tests/test_core.py::test_check'
    outcomes = {selector + '[player]': 'passed'}
    if outcome is not None:
        outcomes[selector + '[dm]'] = outcome
    else:
        outcomes = {}
    assert gate.required_failures([selector], outcomes) == [selector]
    assert gate.required_failures([selector], {selector + '[player]': 'passed', selector + '[dm]': 'passed'}) == []


@pytest.mark.parametrize('status,expected', [('passed', 0), ('failed', 1), ('skipped', 1), (None, 1)])
def test_prototype_verdict_uses_delivered_base_and_retains_full_red(profile, monkeypatch, status, expected):
    selector = profile['critical'][0]
    seen = []
    monkeypatch.setattr(gate, 'base_commit', lambda ref: seen.append(ref) or ref)
    monkeypatch.setattr(gate, 'changed_files', lambda base: [])
    monkeypatch.setattr(gate, 'fingerprint', lambda: 'source-fingerprint')
    monkeypatch.setattr(gate, 'lint_ratchet', lambda *a, **k: True)
    monkeypatch.setattr(gate, 'load_known', lambda: {selector: 'old failure'} if status == 'failed' else {})
    monkeypatch.setattr(gate, 'select_tests', lambda *a: ([selector], [], []))
    outcomes = {selector: status} if status is not None else {}
    monkeypatch.setattr(gate, 'run_stages', lambda *a: (outcomes, []))
    gate.STATE.mkdir()
    full = gate.STATE / 'last-full.json'
    original = json.dumps({'mode': 'full', 'green': False, 'new_failures': ['unresolved broad failure']})
    full.write_text(original)
    assert gate.run(arguments()) == expected
    assert seen == [profile['base']]
    verdict = json.loads((gate.STATE / 'last-prototype.json').read_text())
    assert verdict['mode'] == 'prototype' and verdict['base'] == profile['base']
    assert verdict['fingerprint'] == 'source-fingerprint'
    assert verdict['green'] is (expected == 0)
    assert verdict['critical_failures'] == ([] if expected == 0 else [selector])
    assert verdict['full_suite_deferred'] and full.read_text() == original


@pytest.mark.parametrize('field,value', [('fingerprint', 'stale'), ('base', 'b' * 40),
                                       ('mode', 'quick'), ('postgres_enabled', False),
                                       ('critical_failures', ['missing core check']), ('green', False)])
def test_release_refuses_stale_or_incomplete_prototype_verdict(profile, monkeypatch, field, value):
    monkeypatch.setattr(gate, 'fingerprint', lambda: 'current')
    monkeypatch.setattr(gate, 'base_commit', lambda ref: ref)
    gate.STATE.mkdir()
    verdict = {'mode': 'prototype', 'green': True, 'base': profile['base'], 'fingerprint': 'current',
               'postgres_enabled': True, 'critical_failures': []}
    path = gate.STATE / 'last-prototype.json'
    path.write_text(json.dumps(verdict))
    assert gate.release_verdict() == verdict
    verdict[field] = value
    path.write_text(json.dumps(verdict))
    with pytest.raises(gate.GauntletUnavailable, match='No green release verdict'):
        gate.release_verdict()


def test_prototype_cannot_disable_required_database_stage(profile):
    args = arguments()
    args.no_postgres = True
    with pytest.raises(gate.GauntletUnavailable, match='keep required database tests'):
        gate.run(args)


def test_healed_known_check_is_recorded_without_blocking_the_prototype(profile, monkeypatch):
    selector = profile['critical'][0]
    monkeypatch.setattr(gate, 'base_commit', lambda ref: ref)
    monkeypatch.setattr(gate, 'changed_files', lambda base: [])
    monkeypatch.setattr(gate, 'fingerprint', lambda: 'source-fingerprint')
    monkeypatch.setattr(gate, 'lint_ratchet', lambda *a, **k: True)
    monkeypatch.setattr(gate, 'load_known', lambda: {selector: 'retained historical entry'})
    monkeypatch.setattr(gate, 'select_tests', lambda *a: ([selector], [], []))
    monkeypatch.setattr(gate, 'run_stages', lambda *a: ({selector: 'passed'}, []))
    assert gate.run(arguments()) == 0
    verdict = json.loads((gate.STATE / 'last-prototype.json').read_text())
    assert verdict['green'] and verdict['now_passing'] == [selector]
