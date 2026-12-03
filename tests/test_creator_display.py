"""Source identity, cache and immutable-mechanics contracts for the creator display overlay."""
import copy
import json
from pathlib import Path
import shutil

import pytest

from tools.build_creator_locale import ROOT, compile_display
from tests.test_srd_creator_browser import site
from vtt.rules_content import creator_locale
from vtt.rules_content.creator_rules import load_creator_data


def test_reviewed_names_terms_and_source_differences_keep_canonical_data():
    before=copy.deepcopy(load_creator_data())
    value=compile_display()
    assert len(value['names'])==847 and len(value['terms'])==150
    assert len({x['enEntityId'] for x in value['names'].values()})==847
    for key,expected in {
        'spells.a-b.ablenkung':'Mislead',
        'spells.h-l.hypnotisches-muster':'Hypnotic Pattern',
        'classes.warlock.invocation-agonizing-blast':'Agonizing Blast',
        'classes.warlock.invocation-improved-pact-weapon':'Devouring Blade',
        'classes.barbarian.level7-feral-instinct':'Instinctive Pounce',
        'classes.barbarian.level7-wild-instincts':'Feral Instinct',
    }.items():assert value['names'][key]['name']==expected
    assert value['names']['spells.h-l.hypnotisches-muster']['sourceDifferences']['components']['de'].startswith('V, G, M')
    assert value['terms']['abilities:wis']['name']=='Wisdom'
    assert value['terms']['skills:mit-tieren-umgehen']['name']=='Animal Handling'
    assert value['terms']['languages:gebaerden-gemeinsprache']['name']=='Common Sign Language'
    assert value['terms']['alignments:neutral']['name']=='Neutral'
    for entry in value['names'].values():
        if 'featureIds' in entry:assert entry['featureIds'] and all(fid in {n['enEntityId'] for n in value['names'].values()} for fid in entry['featureIds'])
    assert value['terms']['coins:GM']['abbreviation']=='GP'
    assert value['terms']['weaponMasteries:Auslaugen']['name']=='Sap'
    assert value['terms']['weaponProperties:Zweihändig']['name']=='Two-Handed'
    equipment={entry['id'] for kind in ['items','weapons','armor'] for entry in before['equipment'][kind]}
    assert len(equipment)==184 and equipment<=value['names'].keys()
    exceptions=[entry for entry in value['names'].values() if 'displayNameSource' in entry]
    assert {entry['name'] for entry in exceptions}=={'Heavy Crossbow','Sled','Stabling per day','Wagon'}
    assert value['terms']['speciesTraits:character-origins.species.halfling/Halblingsglück']['name']=='Luck'
    assert value['terms']['speciesTraits:character-origins.species.goliath/Felsenfestigkeit (Steinriese)']['name']=='Stone’s Endurance (Stone Giant)'
    legacy=value['terms']['speciesOptions:character-origins.species.tiefling/lineage/abyssisch']
    assert legacy['name']=='Abyssal' and legacy['ruleId']=='origins.species.human.table-1'
    assert value['terms']['damageTypes:Säure']['name']=='Acid'
    assert {key: value['terms']['damageTypes:'+key]['name'] for key in ['Hieb', 'Stich', 'Wucht']} == {
        'Hieb': 'Slashing', 'Stich': 'Piercing', 'Wucht': 'Bludgeoning'}
    assert before==load_creator_data()
    assert not {'category','column','kind','classKey'} & set().union(*(row.keys() for row in value['names'].values()))
    generated=json.loads((ROOT/'vtt/rules_content/srd-5.2.1-en/generated/creator-display.json').read_text())
    assert generated==value


def _pinned_tree(tmp_path):
    pins=json.loads((ROOT/'tools/creator_locale/pins.json').read_text())
    for name in [*pins['sourceHashes'],'tools/creator_locale/pins.json','tools/creator_locale/terms.json',
                 'tools/creator_locale/descriptions.json']:
        dest=tmp_path/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/name,dest)
    return pins


def test_builder_refuses_source_drift_and_duplicate_identity(tmp_path):
    pins=_pinned_tree(tmp_path)
    pinfile=tmp_path/'tools/creator_locale/pins.json'
    keys=list(pins['entities'])
    pins['entities'][keys[1]]['enEntityId']=pins['entities'][keys[0]]['enEntityId']
    pinfile.write_text(json.dumps(pins))
    with pytest.raises(ValueError,match='Non-bijective|mismatched'):compile_display(tmp_path)
    shutil.copy2(ROOT/'tools/creator_locale/pins.json',pinfile)
    original=json.loads(pinfile.read_text());broken=copy.deepcopy(original)
    del broken['sourceHashes']['vtt/rules_content/srd-5.2.1-en/generated/compendium.json']
    pinfile.write_text(json.dumps(broken))
    with pytest.raises(ValueError,match='both compendia must be pinned'):compile_display(tmp_path)
    pinfile.write_text(json.dumps(original))
    exception=next(key for key,pin in original['entities'].items() if pin.get('displayNameSource'))
    wrong=copy.deepcopy(original);wrong['entities'][exception]['displayNameSource']['ruleId']='equipment.coins-and-weapons.coins.table-1'
    pinfile.write_text(json.dumps(wrong))
    with pytest.raises(ValueError,match='equipment entity anchor'):compile_display(tmp_path)
    wrong=copy.deepcopy(original);ref=wrong['entities'][exception]['displayNameSource'];ref['name']=ref['quote']='Invented Weapon'
    pinfile.write_text(json.dumps(wrong))
    with pytest.raises(ValueError,match='not found verbatim'):compile_display(tmp_path)
    pinfile.write_text(json.dumps(original))
    termfile=tmp_path/'tools/creator_locale/terms.json';original_terms=json.loads(termfile.read_text())
    bad_terms=copy.deepcopy(original_terms);bad_terms['terms']['feats:feats.descriptions.skilled']=bad_terms['terms']['abilities:str']
    termfile.write_text(json.dumps(bad_terms))
    with pytest.raises(ValueError,match='Unsupported creator term kind'):compile_display(tmp_path)
    termfile.write_text(json.dumps(original_terms))
    path=tmp_path/'vtt/rules_content/srd-5.2.1-en/generated/compendium.json'
    path.write_text(path.read_text()+' ')
    with pytest.raises(ValueError,match='Reviewed source changed'):compile_display(tmp_path)



def test_builder_rejects_missing_or_wrong_scoped_species_labels(tmp_path):
    _pinned_tree(tmp_path)
    path=tmp_path/'tools/creator_locale/terms.json';original=json.loads(path.read_text())
    key='speciesOptions:character-origins.species.elf/lineage/hochelf'
    broken=copy.deepcopy(original);del broken['terms'][key];path.write_text(json.dumps(broken))
    with pytest.raises(ValueError,match='Incomplete term coverage: speciesOptions'):compile_display(tmp_path)
    broken=copy.deepcopy(original);broken['terms'][key.replace('/lineage/','/wrong-choice/')]=broken['terms'].pop(key)
    path.write_text(json.dumps(broken))
    with pytest.raises(ValueError,match='Unknown canonical term'):compile_display(tmp_path)
    broken=copy.deepcopy(original);broken['terms'][key]['name']=broken['terms'][key]['quote']='Invented Elf'
    path.write_text(json.dumps(broken))
    with pytest.raises(ValueError,match='not found verbatim'):compile_display(tmp_path)


# FV01 species option descriptions (docs/DADM_APPLY_FV01_SPECIES_DESCRIPTIONS_2026-11-30.md).
ELF,TIEFLING='character-origins.species.elf/lineage/','character-origins.species.tiefling/lineage/'
ZWSP=chr(0x200b)  # Preserved verbatim from the Drow source cell.
DESCRIPTION_ROWS={ELF+'drow':('origins.species.elf.table-1','Drow'),
                  ELF+'hochelf':('origins.species.elf.table-1','High Elf'),
                  ELF+'waldelf':('origins.species.elf.table-1','Wood Elf'),
                  TIEFLING+'abyssisch':('origins.species.human.table-1','Abyssal'),
                  TIEFLING+'chthonisch':('origins.species.human.table-1','Chthonic'),
                  TIEFLING+'infernalisch':('origins.species.human.table-1','Infernal')}


def _level1_cell(rule_id,row_name):
    # Independent reader of the pinned English table, not the builder's own lookup.
    document=json.loads((ROOT/'vtt/rules_content/srd-5.2.1-en/documents/origins.species.json').read_text(encoding='utf-8'))
    table=next(block for block in document['blocks'] if block['ruleId']==rule_id)
    return next(row for row in table['rows'] if row[0]==row_name)[table['columns'].index('Level 1')]


def test_six_species_option_descriptions_are_exact_level1_cells():
    before=copy.deepcopy(load_creator_data())
    pins=json.loads((ROOT/'tools/creator_locale/pins.json').read_text())
    value=compile_display()
    descriptions=value['speciesOptionDescriptions']
    assert set(descriptions)==set(DESCRIPTION_ROWS)
    for key,(rule_id,row_name) in DESCRIPTION_ROWS.items():
        assert descriptions[key]=={'text':_level1_cell(rule_id,row_name),'documentId':'origins.species',
                                   'ruleId':rule_id,'rowName':row_name,'column':'Level 1'}
        label=value['terms']['speciesOptions:'+key]
        assert (label['ruleId'],label['name'])==(rule_id,row_name)
    assert descriptions[ELF+'drow']['text']=='The range of your Darkvision increases to 120 feet. '+ZWSP+' You also know the Dancing Lights cantrip.'
    assert descriptions[TIEFLING+'infernalisch']['text']=='You have Resistance to Fire damage. You also know the Fire Bolt cantrip.'
    # Canonical German text and metric mechanics stay untouched; only the display overlay grows.
    canonical={f"{s['id']}/{c['id']}/{o['id']}":o for s in before['species'] for c in s['choices'] if c['kind']=='option' for o in c['options']}
    assert canonical[ELF+'drow']['description'].startswith('Die Reichweite deiner Dunkelsicht ist auf 36 Meter')
    assert {key for key,option in canonical.items() if option.get('description')}==set(DESCRIPTION_ROWS)
    assert before==load_creator_data()
    assert len(value['names'])==847 and len(value['terms'])==150
    assert value['sourceHashes']==pins['sourceHashes'] and len(value['sourceHashes'])==64
    assert value['unresolved']==['remaining-rule-labels','validation','editor']


def _description_rejected(tmp_path,mutate,match):
    path=tmp_path/'tools/creator_locale/descriptions.json'
    original=json.loads((ROOT/'tools/creator_locale/descriptions.json').read_text(encoding='utf-8'))
    broken=copy.deepcopy(original);mutate(broken,broken['speciesOptionDescriptions'])
    path.write_text(json.dumps(broken,ensure_ascii=False),encoding='utf-8')
    with pytest.raises(ValueError,match=match):compile_display(tmp_path)
    path.write_text(json.dumps(original,ensure_ascii=False),encoding='utf-8')


def test_builder_rejects_missing_extra_misbound_or_invented_descriptions(tmp_path):
    _pinned_tree(tmp_path)
    drow,abyssal=ELF+'drow',TIEFLING+'abyssisch'
    high_elf_cell=_level1_cell('origins.species.elf.table-1','High Elf')
    cases=[
        (lambda doc,d:d.pop(drow),'coverage differs'),
        (lambda doc,d:d.update({ELF+'mondelf':dict(d[drow])}),'coverage differs'),
        (lambda doc,d:d.update({drow.replace('/lineage/','/wrong-choice/'):d.pop(drow)}),'coverage differs'),
        (lambda doc,d:d[drow].update(rowName='High Elf',quote=high_elf_cell),'bind to its option label row'),
        (lambda doc,d:d[abyssal].update(ruleId='origins.species.tiefling.table-1'),'bind to its option label row'),
        (lambda doc,d:d[abyssal].update(ruleId='origins.species.elf.table-1'),'bind to its option label row'),
        (lambda doc,d:d[drow].update(documentId='origins.invented'),'must be pinned'),
        (lambda doc,d:d[drow].update(column='Level 3',quote='Faerie Fire'),'unique Level 1 column'),
        (lambda doc,d:d[drow].update(quote=d[drow]['quote'].replace(ZWSP+' ','')),'full source cell'),
        (lambda doc,d:d[drow].update(quote='The range of your Darkvision increases to 36 meters.'),'full source cell'),
        (lambda doc,d:d[drow].update(quote='You also know the Dancing Lights cantrip.'),'full source cell'),
        (lambda doc,d:d[abyssal].update(quote=d[TIEFLING+'chthonisch']['quote']),'full source cell'),
        (lambda doc,d:d[drow].update(text='Invented'),'Unsupported description pin fields'),
        (lambda doc,d:d[drow].pop('column'),'Unsupported description pin fields'),
        (lambda doc,d:doc['review'].update(status='draft'),'review is required'),
    ]
    for mutate,match in cases:_description_rejected(tmp_path,mutate,match)
    assert compile_display(tmp_path)['speciesOptionDescriptions']==compile_display()['speciesOptionDescriptions']
    # A changed English source cell is source drift, never silently accepted text.
    source=tmp_path/'vtt/rules_content/srd-5.2.1-en/documents/origins.species.json'
    source.write_text(source.read_text(encoding='utf-8').replace('Fire Bolt cantrip.','Fire Bolt cantrip!'),encoding='utf-8')
    with pytest.raises(ValueError,match='Reviewed source changed'):compile_display(tmp_path)


def test_display_api_auth_cache_locale_hash_and_unavailable(site,monkeypatch,tmp_path):
    app,origin,info=site
    client=app.test_client();base='/api/srd-creator'
    headers={}
    assert client.get(base+'/creator-display?locale=en').status_code==401
    client.set_cookie('access_token_cookie',info['token'])
    assert client.get(base+'/creator-display?locale=auto',headers=headers).status_code==400
    raw=client.get(base+'/creator-data',headers=headers)
    assert raw.get_json()==load_creator_data()
    response=client.get(base+'/creator-display?locale=en',headers=headers)
    assert response.status_code==200
    assert response.get_json()['canonicalHash']==raw.headers['X-Creator-Data-SHA256']
    assert response.get_json()['locale']=='en'
    assert 'private' in response.headers['Cache-Control'] and 'no-cache' in response.headers['Cache-Control'] and response.headers['ETag']
    assert client.get(base+'/creator-display?locale=en',headers={**headers,'If-None-Match':response.headers['ETag']}).status_code==304
    assert client.get(base+'/creator-display',headers=headers).get_json()['locale']=='de'
    copyfile=tmp_path/'canonical.json';copyfile.write_bytes(creator_locale.CANONICAL_FILE.read_bytes()+b' ')
    try:
        with monkeypatch.context() as m:
            m.setattr(creator_locale,'CANONICAL_FILE',copyfile)
            creator_locale.canonical_data_hash.cache_clear();creator_locale.load_creator_display.cache_clear()
            stale=client.get(base+'/creator-display?locale=en',headers=headers)
            assert stale.status_code==503 and 'no-store' in stale.headers['Cache-Control']
            assert stale.get_json()=={'error':'creator_display_unavailable'}
    finally:
        creator_locale.canonical_data_hash.cache_clear();creator_locale.load_creator_display.cache_clear()
