"""Per-node overrides: exact values, immutable gates, minimal output and bounded pre-decode probes."""
import copy
import json
from pathlib import Path

import pytest

from vtt import mapmaker_document as md

SHARED = json.loads((Path(__file__).parent / 'fixtures/fv09-path-node-cases.json').read_text())


def build(case):
    doc=copy.deepcopy(SHARED['base']);doc['version']=case['version']
    if 'requires' in case:doc['requires']=case['requires'][:]
    item=doc['layers'][0]['items'][0];item.update(copy.deepcopy(case['patch']));item['points']=copy.deepcopy(case['points'])
    if case.get('tile'):doc['layers'].append({'id':'t','kind':'tiles','name':'Tiles','grid':{'size':32},'palette':['builtin:pin'],'cells':[0,0,0],'transforms':[0,0,1]})
    if case.get('poison'):doc['assets']=[{'id':'custom:'+'0'*64,'png':'data:image/png;base64,!!!!','width':1,'height':1}]
    return doc


@pytest.mark.parametrize('case',SHARED['cases'],ids=lambda c:c['id'])
def test_exact_node_normalization_and_before_decode_gates(case,monkeypatch):
    calls=[]
    def spy(name,original):
        def wrapped(*args,**kwargs):
            calls.append(name);return original(*args,**kwargs)
        return wrapped
    for owner,name in [(md.base64,'b64decode'),(md.hashlib,'sha256'),(md.Image,'open')]:monkeypatch.setattr(owner,name,spy(name,getattr(owner,name)))
    raw=build(case);before=copy.deepcopy(raw);expected=case['expect']
    if not expected['ok']:
        with pytest.raises(md.InvalidDocument) as error:md.normalize_document(raw)
        assert error.value.reason==expected['reason']
        if expected['reason']!='invalid':assert calls==[]
    else:
        out,data=md.normalize_document(raw)
        assert out['version']==expected['version'] and out.get('requires',[])==expected['requires']
        assert out['layers'][0]['items'][0]['points']==case['points']
        assert md.normalize_document(json.loads(data))[1]==data
    assert raw==before


@pytest.mark.parametrize('value',[float('nan'),float('inf'),float('-inf')])
def test_nonfinite_node_values_are_refused(value):
    raw=build(SHARED['cases'][2]);raw['layers'][0]['items'][0]['points'][1]['round']=value
    with pytest.raises(md.InvalidDocument):md.normalize_document(raw)


def test_unused_node_token_and_unrelated_point_key_keep_legacy_bytes():
    raw=build(SHARED['cases'][0]);baseline=md.normalize_document(raw)[1]
    raw.update(version=2,requires=['path-nodes']);raw['layers'][0]['items'][0]['points'][1]['other']='ignored'
    assert md.normalize_document(raw)[1]==baseline


def test_point_scan_budget_is_bounded_and_scope_specific():
    point={'round':0};path={'points':[{}]*128+[point]};raw={'layers':[{'kind':'paths','items':[path]}]}
    md._scan_gated_keys(raw,(),md.CAPABILITIES)
    path['points'][127]=point
    with pytest.raises(md.InvalidDocument,match='widersprüchlich'):md._scan_gated_keys(raw,(),md.CAPABILITIES)
    raw={'layers':[{'kind':'labels','items':[{'points':[point]}]}]};md._scan_gated_keys(raw,(),md.CAPABILITIES)
    for layers in [[{'kind':'paths','items':[{}]*2000+[{'points':[point]}]}], [{}]*32+[{'kind':'paths','items':[{'points':[point]}]}]]:
        md._scan_gated_keys({'layers':layers},(),md.CAPABILITIES)
