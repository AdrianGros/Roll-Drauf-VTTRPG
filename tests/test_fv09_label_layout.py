"""Independent label fields: exact values, whole capabilities and pre-decode refusal."""
import copy
import json
from pathlib import Path

import pytest

from vtt import mapmaker_document as md

SHARED=json.loads((Path(__file__).parent/'fixtures/fv09-label-layout-cases.json').read_text())


def build(case):
    doc=copy.deepcopy(SHARED['base']);doc['version']=case['version']
    if 'requires' in case:doc['requires']=case['requires'][:]
    doc['layers'][0]['items'][0].update(copy.deepcopy(case['patch']))
    if case.get('poison'):doc['assets']=[{'id':'custom:'+'0'*64,'png':'data:image/png;base64,!!!!','width':1,'height':1}]
    if case.get('all_tokens'):
        doc['layers'] += [{'id':'p','kind':'paths','name':'Paths','items':[{'id':'path','x':64,'y':64,'material':'trail','width':10,'curve':False,
                           'points':[{'x':0,'y':0},{'x':100,'y':60,'round':.5},{'x':200,'y':0}]}]},
                          {'id':'t','kind':'tiles','name':'Tiles','grid':{'size':32},'palette':['builtin:pin'],'cells':[0,0,0],'transforms':[0,0,1]}]
    return doc


@pytest.mark.parametrize('case',SHARED['cases'],ids=lambda c:c['id'])
def test_label_contract_and_predecode_gates(case,monkeypatch):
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
        out,data=md.normalize_document(raw);item=out['layers'][0]['items'][0]
        assert out['version']==expected['version'] and out.get('requires',[])==expected['requires']
        for key in ['tracking','arc']:
            if key in case['patch']:assert item[key]==case['patch'][key]
            else:assert key not in item
        assert item['text']==raw['layers'][0]['items'][0]['text']
        assert md.normalize_document(json.loads(data))[1]==data
    assert raw==before


@pytest.mark.parametrize('key',['tracking','arc'])
@pytest.mark.parametrize('value',[float('inf'),float('-inf'),float('nan')])
def test_nonfinite_label_layout_refused(key,value):
    raw=build(SHARED['cases'][1]);raw['layers'][0]['items'][0][key]=value
    with pytest.raises(md.InvalidDocument):md.normalize_document(raw)
