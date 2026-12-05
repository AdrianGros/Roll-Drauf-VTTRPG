"""Whole mouth/relations tokens, exact local IDs and reference integrity after forward reads."""
import copy
import json
from pathlib import Path

import pytest

from vtt import mapmaker_document as md

SHARED=json.loads((Path(__file__).parent/'fixtures/fv09-path-links-mouth-cases.json').read_text())


def build(case):
    doc=copy.deepcopy(SHARED['base']);doc['version']=case['version']
    if 'requires' in case:doc['requires']=case['requires'][:]
    path=doc['layers'][0]['items'][0];path.update(copy.deepcopy(case['patch']))
    if case.get('hidden'):doc['layers'][1]['visible']=False
    if case.get('more_targets'):
        doc['layers'][1]['items'] += [{'id':'x'+str(i),'x':100,'y':100,'text':'Place '+str(i),'style':'town','size':24,'place':{'kind':'town','lore':''}} for i in range(17)]
    if case.get('all_tokens'):
        path.update(dash='dotted',color='#336699');path['points'][1]['round']=.5
        doc['layers'][1]['items'][0].update(arc=0,tracking=0)
        doc['layers'].append({'id':'t','kind':'tiles','name':'Tiles','grid':{'size':32},'palette':['builtin:pin'],'cells':[0,0,0],'transforms':[0,0,1]})
    if case.get('label_probe'):doc['layers'][1]['items'][0].update(mouth='end',places=['missing'])
    if case.get('poison'):doc['assets']=[{'id':'custom:'+'0'*64,'png':'data:image/png;base64,!!!!','width':1,'height':1}]
    return doc


@pytest.mark.parametrize('case',SHARED['cases'],ids=lambda c:c['id'])
def test_path_links_mouth_normalization_and_predecode_gates(case,monkeypatch):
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
        for key in ['mouth','places']:
            if key=='places' and case['patch'].get(key)==[]:assert key not in item
            elif key in case['patch']:assert item[key]==case['patch'][key]
            else:assert key not in item
        assert md.normalize_document(json.loads(data))[1]==data
    assert raw==before
