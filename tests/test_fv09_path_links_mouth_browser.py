"""Mouth rendering/guards and document-local relation contracts in both real clients."""
import io
import json
import zipfile
from datetime import datetime

from PIL import Image
from playwright.sync_api import expect

from tests import test_fv05_tile_transform_browser as tile_browser
from tests import test_mapmaker_browser as map_browser
from tests.test_fv09_path_links_mouth import SHARED, build
from tests.test_fv09_path_style_browser import click_doc, path_item
from tests.test_mapmaker_library_browser import clean, summary
from vtt.mapmaker_document import normalize_document

engine=tile_browser.engine
site=tile_browser.site
preview_origin=map_browser.preview_origin


def test_path_links_and_mouth_match_server_before_decode(engine,preview_origin):
    page=engine[1].new_page();page.goto(preview_origin+'/mapmaker/credits.html')
    rows=page.evaluate('''async inputs=>{
      const m=await import('./js/document.js'),original=globalThis.atob;let decodes=0;
      globalThis.atob=(...args)=>{decodes++;return original(...args);};const rows=[];
      for(const doc of inputs){const before=JSON.stringify(doc),row={};decodes=0;
        try{row.out=await m.serialize(await m.materialize(m.validateDocument(doc,{knownAssets:new Map([['builtin:pin',{w:16,h:16}]])})));row.ok=true;}
        catch(error){row.ok=false;row.reason=error.reason;}
        rows.push({...row,decodes,unchanged:JSON.stringify(doc)===before});}return rows;
    }''',[build(c) for c in SHARED['cases']]);page.close()
    for case,row in zip(SHARED['cases'],rows,strict=True):
        expected=case['expect'];assert row['unchanged'] and row['ok']==expected['ok'],(case['id'],row)
        if expected['ok']:
            server,_=normalize_document(build(case));assert datetime.fromisoformat(row['out']['meta']['modified']).tzinfo is not None
            server['meta']['modified']=row['out']['meta']['modified']
            for layer,wire_layer in zip(server['layers'],row['out']['layers'],strict=True):
                if layer['kind']=='labels':
                    for item,wire_item in zip(layer['items'],wire_layer['items'],strict=True):
                        if item.get('symbol') is None:assert 'symbol' not in wire_item;item.pop('symbol')
            assert row['out']==server,(case['id'],row)
        else:
            assert row['reason']==expected['reason'],(case['id'],row)
            if expected['reason']!='invalid':assert row['decodes']==0,(case['id'],row)


def test_river_sea_projection_guards_dash_opacity_and_scaled_strokes(engine,preview_origin):
    page=engine[1].new_page();page.goto(preview_origin+'/mapmaker/credits.html')
    data=page.evaluate('''async()=>{
      const m=await import('./js/render.js'),g=await import('./js/river-mouth.js');
      const doc={size:{w:512,h:512},sea:{top:'#102030',bottom:'#a0c0e0'}};
      const item={x:32,y:128,width:14,material:'river',curve:false,mouth:'end',points:[{x:0,y:0},{x:384,y:0}]};
      const before=JSON.stringify(item),fade=g.mouthFade(item,doc),start=g.mouthFade({...item,mouth:'start'},doc);
      const colors=[[0,0],[128,512],[64,256],[-100,-100],[1000,1000]].map(([x,y])=>g.seaColorAt(doc,x,y));
      const duplicate=g.mouthFade({...item,points:[...item.points,{x:384,y:0}]},doc);
      const repeat=g.mouthFade({...item,points:[{x:0,y:0},{x:384,y:0},{x:200,y:100},{x:384,y:0}]},doc);
      const tiny=g.mouthFade({...item,points:[{x:0,y:0},{x:344,y:0},{x:384,y:0}]},doc);
      const halfLeg=g.mouthFade({...item,points:[{x:0,y:0},{x:324,y:0},{x:384,y:0}]},doc);
      const same=g.mouthFade({...item,points:[{x:0,y:0},{x:0,y:0}]},doc);
      const unsuitable=[g.seaColorAt({...doc,size:{w:1e308,h:1e308}},1,1),g.mouthFade(item,null),g.mouthFade({...item,material:'road'},doc),g.mouthFade(item,doc,-1)];
      const canvas=scale=>{const c=document.createElement('canvas');c.width=512*scale;c.height=256*scale;return c;};
      const reference=(ctx,scale)=>{ctx.scale(scale,scale);ctx.fillStyle='#ffffff';ctx.fillRect(0,0,512,256);ctx.globalAlpha=.5;ctx.lineCap='round';ctx.lineJoin='round';
        const p=new Path2D();p.moveTo(32,128);p.lineTo(416,128);
        for(const [color,width] of [['#294d5b',17],['#5d93a0',14]]){const gradient=ctx.createLinearGradient(332,128,416,128);gradient.addColorStop(0,color);gradient.addColorStop(1,fade.sea);ctx.strokeStyle=gradient;ctx.lineWidth=width;ctx.stroke(p);}};
      const equality=[];
      for(const scale of [1,2]){const a=canvas(scale),b=canvas(scale),ctx=a.getContext('2d');ctx.scale(scale,scale);ctx.fillStyle='#ffffff';ctx.fillRect(0,0,512,256);ctx.globalAlpha=.5;m.drawPath(ctx,item,doc);
        reference(b.getContext('2d'),scale);const x=ctx.getImageData(0,0,a.width,a.height).data,y=b.getContext('2d').getImageData(0,0,b.width,b.height).data;equality.push(x.every((v,i)=>v===y[i]));}
      const solid=canvas(1),dashed=canvas(1),legacy=canvas(1),changed=canvas(1);
      m.drawPath(solid.getContext('2d'),item,doc);m.drawPath(dashed.getContext('2d'),{...item,dash:'dashed'},doc);
      const old={...item};delete old.mouth;m.drawPath(legacy.getContext('2d'),old,doc);
      m.drawPath(changed.getContext('2d'),item,{...doc,sea:{top:'#f0c080',bottom:'#402010'}});
      const pixel=(c,x,y)=>[...c.getContext('2d').getImageData(x,y,1,1).data];
      const guarded={...item,points:[{x:0,y:0},{x:384,y:0},{x:200,y:100},{x:384,y:0}]},a=canvas(1),b=canvas(1);m.drawPath(a.getContext('2d'),guarded,doc);delete guarded.mouth;m.drawPath(b.getContext('2d'),guarded,doc);
      const ap=a.getContext('2d').getImageData(0,0,512,256).data,bp=b.getContext('2d').getImageData(0,0,512,256).data;
      return {colors,fade,start,duplicate,repeat,tiny,halfLeg,same,unsuitable,unchanged:JSON.stringify(item)===before,equality,
        sea:g.seaColorAt(doc,416,128),endpoint:pixel(solid,416,128),changed:pixel(changed,416,128),upstream:pixel(solid,64,128),legacy:pixel(legacy,64,128),dashGap:pixel(dashed,368,128),guardedSame:ap.every((v,i)=>v===bp[i])};
    }''');page.close()
    assert data['colors']==['#102030','#a0c0e0','#587088','#102030','#a0c0e0']
    assert data['fade']=={'x0':332,'y0':128,'x1':416,'y1':128,'sea':data['sea']}
    assert data['start']['x0']==116 and data['start']['x1']==32 and data['duplicate']==data['fade']
    assert data['repeat'] is None and data['tiny'] is None and data['same'] is None and data['unsuitable']==[None]*4
    assert data['halfLeg']['x0']==394.5 and data['halfLeg']['x1']==416
    assert data['unchanged'] and data['equality']==[True,True] and data['guardedSame']
    rgb=[int(data['sea'][i:i+2],16) for i in [1,3,5]]
    assert data['endpoint']==rgb+[255] and data['changed']!=data['endpoint']
    assert data['upstream']==data['legacy']==[93,147,160,255] and data['dashGap']==[0,0,0,0]


def test_river_mouth_partial_renderer_and_shared_snapshot(engine,preview_origin):
    page=engine[1].new_page();page.goto(preview_origin+'/mapmaker/credits.html')
    raw=build(next(c for c in SHARED['cases'] if c['id']=='mouth-end'))
    data=page.evaluate('''async raw=>{
      const s=await import('./js/snapshot.js'),m=await import('./js/document.js'),{Renderer,pathBounds}=await import('./js/render.js');await s.loadSnapshotFonts();
      const palette={stamps:new Map(),packs:[],ensureDocumentImages:async()=>{}},doc=await m.materialize(m.validateDocument(raw,{knownAssets:palette.stamps})),renderer=new Renderer(palette);renderer.setDocument(doc);
      const item=doc.layers[0].items[0],old=renderer.composite.getContext('2d').getImageData(0,0,512,512).data;item.mouth='start';renderer.renderRegion(pathBounds(item));
      const partial=renderer.composite.getContext('2d').getImageData(0,0,512,512).data,full=new Renderer(palette);full.setDocument(doc);const all=full.composite.getContext('2d').getImageData(0,0,512,512).data;
      const serial=await m.serialize(doc),snapshot=await s.snapshotFromProject({project:{id:'river-qa',revision:3},document:serial,palette});
      const bitmap=await createImageBitmap(snapshot.blob),canvas=document.createElement('canvas');canvas.width=512;canvas.height=512;const ctx=canvas.getContext('2d');ctx.drawImage(bitmap,0,0);bitmap.close();const exported=ctx.getImageData(0,0,512,512).data;
      return {partial:partial.every((v,i)=>v===all[i]),snapshot:exported.every((v,i)=>v===all[i]),changed:all.reduce((n,v,i)=>n+(v!==old[i]),0),requires:serial.requires};
    }''',raw);page.close()
    assert data['partial'] and data['snapshot'] and data['changed']>100 and data['requires']==['path-mouth'],data


def choose_object(page,item_id):
    page.locator('#tab-objects').click();page.locator(f'#objectList .mm-object[data-key="{item_id}"]').click();page.locator('#tab-tool').click()


def labels(page):
    return {i['id']:i for i in summary(page)['items'] if 'text' in i}


def test_linked_places_mouth_atomic_cleanup_undo_and_saved_outputs(site,engine,tmp_path):
    name,browser=engine;narrow=name=='firefox';prefs={'language':'en' if narrow else 'de','theme':'paper' if narrow else 'night'}
    page,errors=site[3](browser,index=1 if narrow else 0,width=390 if narrow else 1440,preferences=prefs)
    page.locator('#newMapWidth').fill('512');page.locator('#newMapHeight').fill('512');page.locator('#newEmpty').click();page.locator('[data-tool=label]').click()
    ids=[]
    for x,title in [(112,'Auen'),(368,'Wald')]:
        if narrow and page.locator('#selText').is_visible():page.locator('#tab-tool').click()
        click_doc(page,x,320)
        if not page.locator('#selText').is_visible():page.locator('#tab-tool').click()
        page.locator('#selText').fill(title);page.locator('#selText').press('Enter');ids.append(summary(page)['selection'])
    original_labels=labels(page);layer_id=original_labels[ids[0]]['layer']
    page.locator('[data-tool=path]').click()
    if not page.locator('#pathMaterial').is_visible():page.locator('#tab-tool').click()
    page.locator('#pathMaterial').select_option('river');page.locator('input[name=pathMode][value=nodes]').check();page.locator('#pathCurve').uncheck()
    if narrow:page.locator('#tab-tool').click()
    click_doc(page,64,160);click_doc(page,448,160);page.keyboard.press('Enter');page.wait_for_function('()=>window.rdMapmaker?.summary()?.items.some(i=>i.points)')
    if not page.locator('#selPathMaterial').is_visible():page.locator('#tab-tool').click()
    page.locator('#selPathName').fill('Auenfluss');page.locator('#selPathName').press('Enter');initial=path_item(page)
    expect(page.locator('#selPathPlacesLabel')).to_have_text('Linked places' if narrow else 'Verknüpfte Orte')
    steps=summary(page)['historySteps'];page.locator('#selPathPlaces').select_option(ids)
    assert path_item(page)['places']==ids and summary(page)['historySteps']==steps+1
    page.locator('#undoBtn').click();assert 'places' not in path_item(page)
    page.locator('#redoBtn').click();assert path_item(page)['places']==ids
    steps=summary(page)['historySteps'];page.locator('#selPathMouth').select_option('end')
    assert path_item(page)['mouth']=='end' and summary(page)['historySteps']==steps+1;expect(page.locator('#selPathMouthHint')).to_be_hidden()
    page.locator('#undoBtn').click();assert 'mouth' not in path_item(page)
    page.locator('#redoBtn').click();before=path_item(page)
    page.locator('#selPathMaterial').select_option('road');assert 'mouth' not in path_item(page) and path_item(page)['places']==ids
    page.locator('#undoBtn').click();assert path_item(page)==before
    page.locator('#redoBtn').click();assert path_item(page)['material']=='road' and 'mouth' not in path_item(page)
    page.locator('#undoBtn').click();assert path_item(page)==before
    page.locator('#tab-objects').click();row=page.locator(f'#objectList .mm-object[data-key="{initial["id"]}"]');expect(row).to_contain_text('Auen · Wald')
    row=page.locator(f'#objectList .mm-object[data-key="{ids[0]}"]');row.click();page.locator('#tab-tool').click()
    steps=summary(page)['historySteps'];page.locator('#selKind').select_option('');assert labels(page)[ids[0]]['place'] is None and path_item(page)['places']==[ids[1]] and summary(page)['historySteps']==steps+1
    page.locator('#undoBtn').click();assert labels(page)==original_labels and path_item(page)==before
    page.locator('#redoBtn').click();assert path_item(page)['places']==[ids[1]]
    page.locator('#undoBtn').click();assert labels(page)==original_labels and path_item(page)==before
    steps=summary(page)['historySteps'];page.locator('#selDelete').click();assert ids[0] not in labels(page) and path_item(page)['places']==[ids[1]] and summary(page)['historySteps']==steps+1
    page.locator('#undoBtn').click();assert labels(page)==original_labels and path_item(page)==before
    page.locator('#redoBtn').click();assert ids[0] not in labels(page) and path_item(page)['places']==[ids[1]]
    page.locator('#undoBtn').click();assert labels(page)==original_labels and path_item(page)==before
    page.locator('#tab-objects').click();page.locator(f'#objectList .mm-object[data-key="{ids[0]}"]').click();page.locator(f'#objectList .mm-object[data-key="{ids[1]}"]').click(modifiers=['Shift']);page.locator('#tab-tool').click()
    steps=summary(page)['historySteps'];page.locator('#groupDelete').click();assert not labels(page) and 'places' not in path_item(page) and summary(page)['historySteps']==steps+1
    page.locator('#undoBtn').click();assert labels(page)==original_labels and path_item(page)==before
    page.locator('#redoBtn').click();assert not labels(page) and 'places' not in path_item(page)
    page.locator('#undoBtn').click();assert labels(page)==original_labels and path_item(page)==before
    page.locator('#tab-layers').click();steps=summary(page)['historySteps'];page.locator(f'.mm-layer[data-layer="{layer_id}"] .mm-danger-icon').click()
    assert not labels(page) and 'places' not in path_item(page) and summary(page)['historySteps']==steps+1
    page.locator('#undoBtn').click();assert labels(page)==original_labels and path_item(page)==before
    page.locator('#redoBtn').click();assert not labels(page) and 'places' not in path_item(page)
    page.locator('#undoBtn').click();assert labels(page)==original_labels and path_item(page)==before
    choose_object(page,initial['id']);expect(page.locator('#selPathPlaces')).to_have_values(ids);expect(page.locator('#selPathMouth')).to_have_value('end')
    final=path_item(page);assert final['points']==initial['points'] and final['id']==initial['id'] and final['material']=='river' and final['mouth']=='end' and final['places']==ids
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+2')
    page.locator('#selPathPlaces').scroll_into_view_if_needed();page.screenshot(path=str(tmp_path/f'paths-{name}.png'))
    page.locator('#mapTitle').fill('FV09 final paths '+name);page.wait_for_function('()=>rdMapmaker.summary().autosave === "saved"',timeout=15000)
    page.reload();page.wait_for_selector('#restoreDialog[open]');page.locator('#restoreYes').click();page.wait_for_function('()=>window.rdMapmaker?.summary()?.items.some(i=>i.points)');assert path_item(page)==final and labels(page)==original_labels
    with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith('/api/assets/mapmaker/projects')) as response:page.locator('#cloudSave').click()
    assert response.value.status==201
    page.locator('#fileMenuBtn').click()
    with page.expect_download() as downloaded:page.locator('#saveBtn').click()
    project=tmp_path/'paths.rdmap.json';downloaded.value.save_as(project);raw=json.loads(project.read_text());assert raw['requires']==['path-mouth','path-places']
    wire=next(l for l in raw['layers'] if l['kind']=='paths')['items'][0];assert wire=={k:v for k,v in final.items() if k!='layer'}
    normalized,_=normalize_document(raw);normalized_items={i['id']:i for layer in normalized['layers'] if 'items' in layer for i in layer['items']}
    assert normalized_items=={i['id']:{k:v for k,v in i.items() if k!='layer'} for i in [*original_labels.values(),final]}
    other,other_errors=site[3](browser,index=1 if narrow else 0,width=390 if narrow else 1440,preferences=prefs);other.locator('#libraryList .mm-btn-primary').click();expect(other.locator('#mapTitle')).to_have_value('FV09 final paths '+name);assert path_item(other)==final and labels(other)==original_labels
    imported,import_errors=site[3](browser,index=1 if narrow else 0,width=390 if narrow else 1440,preferences=prefs);imported.locator('#fileInput').set_input_files(project);expect(imported.locator('#mapTitle')).to_have_value('FV09 final paths '+name);assert path_item(imported)==final and labels(imported)==original_labels
    pixels=other.evaluate('rdMapmaker.sampleRegion(32,112,448,256)');other.locator('#exportActionBtn').click()
    with other.expect_download() as downloaded:other.locator('#exportBundle').click()
    bundle=tmp_path/'paths.zip';downloaded.value.save_as(bundle)
    with zipfile.ZipFile(bundle) as archive:
        bundled=json.loads(archive.read(next(n for n in archive.namelist() if n.endswith('.rdmap.json'))));assert next(l for l in bundled['layers'] if l['kind']=='paths')['items'][0]==wire
        with Image.open(io.BytesIO(archive.read(next(n for n in archive.namelist() if n.endswith('.png'))))) as image:
            image.load();assert image.info['Credits']==archive.read('CREDITS.txt').decode();assert list(image.convert('RGBA').crop((32,112,480,368)).tobytes())==pixels
    clean(page,errors);clean(other,other_errors);clean(imported,import_errors)


def import_project(page,project,raw):
    project.write_text(json.dumps(raw));page.locator('#fileInput').set_input_files(project)
    page.wait_for_function('title=>document.querySelector("#mapTitle").value===title||document.querySelector("#replaceDialog").open',arg=raw['meta']['title'])
    if page.locator('#replaceDialog').is_visible():page.locator('#replaceDiscard').click()
    expect(page.locator('#mapTitle')).to_have_value(raw['meta']['title'])


def join_fixture(mine,theirs,who):
    raw=build(SHARED['cases'][0]);raw.update(version=2,requires=['path-mouth','path-nodes','path-places','path-style']);raw['meta']['title']=f'Join {mine} {theirs} {who}'
    own={'id':'own','x':96,'y':128,'material':'river','width':14,'curve':True,'color':'#336699','name':'Own','places':['a'],
         'points':[{'x':0,'y':0},{'x':100,'y':80,'round':.2},{'x':200,'y':0}]}
    junction=96 if mine=='start' else 296
    coords=[{'x':junction,'y':128},{'x':junction+(70 if mine=='end' else -30),'y':208,'round':.8},{'x':junction+(140 if mine=='end' else -60),'y':288}]
    if theirs=='end':coords.reverse()
    other={'id':'other','x':coords[0]['x'],'y':coords[0]['y'],'material':'river','width':16,'curve':False,'name':'Other','places':['b','a'],
           'points':[{**p,'x':p['x']-coords[0]['x'],'y':p['y']-coords[0]['y']} for p in coords]}
    if who=='own':own['mouth']='start' if mine=='end' else 'end'
    elif who=='other':other['mouth']='end' if theirs=='start' else 'start'
    elif who=='joined-own':own['mouth']=mine
    elif who=='joined-other':other['mouth']=theirs
    elif who=='both':own['mouth']='start' if mine=='end' else 'end';other['mouth']='end' if theirs=='start' else 'start'
    elif who=='over-limit':
        raw['layers'][1]['items'] += [{'id':'x'+str(i),'x':100,'y':100,'text':'Place '+str(i),'style':'town','size':24,'place':{'kind':'town','lore':''}} for i in range(17)]
        own['places']=['x'+str(i) for i in range(8)];other['places']=['x'+str(i) for i in range(8,17)]
    raw['layers'][0]['items']=[own,other];return raw


def test_join_carries_far_mouths_unions_places_and_refuses_loss(site,engine,tmp_path):
    page,errors=site[3](engine[1])
    for mine in ['start','end']:
        for theirs in ['start','end']:
            for who in ['own','other']:
                raw=join_fixture(mine,theirs,who);import_project(page,tmp_path/'join.rdmap.json',raw);choose_object(page,'own')
                original={i['id']:i for i in summary(page)['items']};steps=summary(page)['historySteps'];page.locator('#selPathConnect').click()
                paths=[i for i in summary(page)['items'] if 'points' in i];assert len(paths)==1;joined=paths[0]
                assert joined['id']=='own' and joined['places']==['a','b'] and joined['width']==14 and joined['curve'] is True and joined['color']=='#336699'
                expected=('start' if mine=='end' else 'end') if who=='own' else ('end' if mine=='end' else 'start')
                assert joined['mouth']==expected and [p.get('round') for p in joined['points']]==([None,.2,None,.8,None] if mine=='end' else [None,.8,None,.2,None])
                assert summary(page)['historySteps']==steps+1
                page.locator('#undoBtn').click();assert {i['id']:i for i in summary(page)['items']}==original
                page.locator('#redoBtn').click();assert path_item(page)==joined
    for who in ['joined-own','joined-other','both','over-limit']:
        raw=join_fixture('end','start',who);import_project(page,tmp_path/'refuse.rdmap.json',raw);choose_object(page,'own')
        original={i['id']:i for i in summary(page)['items']};steps=summary(page)['historySteps'];page.locator('#selPathConnect').click()
        assert {i['id']:i for i in summary(page)['items']}==original and summary(page)['historySteps']==steps
        expect(page.locator('#toast')).to_contain_text('16' if who=='over-limit' else 'Mündung')
        if who=='over-limit':
            page.locator('#selPathPlaces').select_option(['x'+str(i) for i in range(17)])
            assert {i['id']:i for i in summary(page)['items']}==original and summary(page)['historySteps']==steps
            expect(page.locator('#selPathPlaces')).to_have_values(['x'+str(i) for i in range(8)])
    short=build(next(c for c in SHARED['cases'] if c['id']=='mouth-end'));short['meta']['title']='Short guarded mouth'
    short['layers'][0]['items'][0]['points']=[{'x':0,'y':0},{'x':344,'y':0},{'x':384,'y':0}]
    import_project(page,tmp_path/'short.rdmap.json',short);choose_object(page,'river');expect(page.locator('#selPathMouthHint')).to_be_visible()
    steps=summary(page)['historySteps'];page.locator('#selPathMouth').select_option('');expect(page.locator('#selPathMouthHint')).to_be_hidden();assert 'mouth' not in path_item(page) and summary(page)['historySteps']==steps+1
    page.locator('#undoBtn').click();assert path_item(page)['mouth']=='end';expect(page.locator('#selPathMouthHint')).to_be_visible()
    clean(page,errors)
