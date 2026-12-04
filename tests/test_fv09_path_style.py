"""Whole path-style token: enum/key gates, normalization and preserved tile coexistence."""
import copy
import json
from pathlib import Path

import pytest

from vtt import mapmaker_document as md

SHARED = json.loads((Path(__file__).parent / 'fixtures/fv09-path-style-cases.json').read_text())


def build(case):
    doc = copy.deepcopy(SHARED['base']); doc['version'] = case['version']
    if 'requires' in case: doc['requires'] = case['requires'][:]
    doc['layers'][0]['items'][0].update(copy.deepcopy(case['patch']))
    if case.get('tile'):
        doc['layers'].append({'id':'t','kind':'tiles','name':'Tiles','grid':{'size':32},'palette':['builtin:pin'],
                              'cells':[0,0,0],'transforms':[0,0,1]})
    if case.get('label'):
        doc['layers'].append({'id':'l','kind':'labels','name':'Labels','items':[{'id':'label','x':100,'y':100,
                              'text':'trail and border','style':'town','size':20,'color':'#abcdef'}]})
    if case.get('poison'):
        doc['assets']=[{'id':'custom:'+'0'*64,'png':'data:image/png;base64,!!!!','width':1,'height':1}]
    return doc


@pytest.mark.parametrize('case', SHARED['cases'], ids=lambda case: case['id'])
def test_path_style_normalization_and_before_decode_gates(case, monkeypatch):
    calls = []
    def spy(name, original):
        def wrapped(*args, **kwargs):
            calls.append(name); return original(*args, **kwargs)
        return wrapped
    for owner, name in [(md.base64,'b64decode'),(md.hashlib,'sha256'),(md.Image,'open')]:
        monkeypatch.setattr(owner,name,spy(name,getattr(owner,name)))
    raw=build(case); before=copy.deepcopy(raw); expected=case['expect']
    if not expected['ok']:
        with pytest.raises(md.InvalidDocument) as error: md.normalize_document(raw)
        assert error.value.reason == expected['reason']
        if expected['reason'] != 'invalid': assert calls == []
    else:
        result, data=md.normalize_document(raw)
        assert result['version']==expected['version'] and result.get('requires',[])==expected['requires']
        item=result['layers'][0]['items'][0]; original=raw['layers'][0]['items'][0]
        for key in ['material','dash','color']:
            if key in original: assert item[key] == (original[key].lower() if key=='color' else original[key])
            else: assert key not in item
        assert md.normalize_document(json.loads(data))[1]==data
    assert raw==before


def test_declared_but_unused_style_is_identical_to_legacy_normalized_bytes():
    legacy=build(SHARED['cases'][0]); declared=copy.deepcopy(legacy);declared.update(version=2,requires=['path-style'])
    assert md.normalize_document(legacy)[1]==md.normalize_document(declared)[1]
