"""Whole label tokens, actual-font geometry and normal label editing/persistence."""
import io
import json
import zipfile
from datetime import datetime

from PIL import Image
from playwright.sync_api import expect

from tests import test_fv05_tile_transform_browser as tile_browser
from tests import test_mapmaker_browser as map_browser
from tests.test_fv09_label_layout import SHARED, build
from tests.test_fv09_path_style_browser import click_doc
from tests.test_mapmaker_library_browser import clean, summary
from vtt.mapmaker_document import normalize_document

engine=tile_browser.engine
site=tile_browser.site
preview_origin=map_browser.preview_origin


def test_label_contract_matches_server_and_gate_precedes_decode(engine,preview_origin):
    page=engine[1].new_page();page.goto(preview_origin+'/mapmaker/credits.html')
    rows=page.evaluate('''async inputs=>{
        const m=await import('./js/document.js'),original=globalThis.atob;
        let decodes=0;globalThis.atob=(...args)=>{decodes++;return original(...args);};const rows=[];
        for(const doc of inputs){const before=JSON.stringify(doc),row={};decodes=0;
            try{row.out=await m.serialize(await m.materialize(m.validateDocument(doc,{knownAssets:new Map([['builtin:pin',{w:16,h:16}]])})));row.ok=true;}
            catch(error){row.ok=false;row.reason=error.reason;}
            rows.push({...row,decodes,unchanged:JSON.stringify(doc)===before});}
        const nonfinite=[];
        for(const key of ['tracking','arc'])for(const value of [NaN,Infinity,-Infinity]){const raw=structuredClone(inputs[1]);raw.layers[0].items[0][key]=value;
            try{m.validateDocument(raw,{knownAssets:new Map()});nonfinite.push(false);}catch(error){nonfinite.push(error.reason==='invalid');}}
        return {rows,nonfinite};
    }''',[build(c) for c in SHARED['cases']]);page.close()
    assert rows['nonfinite']==[True]*6
    for case,row in zip(SHARED['cases'],rows['rows'],strict=True):
        expected=case['expect'];assert row['unchanged'] and row['ok']==expected['ok'],(case['id'],row)
        if expected['ok']:
            server,_=normalize_document(build(case));assert datetime.fromisoformat(row['out']['meta']['modified']).tzinfo is not None
            server['meta']['modified']=row['out']['meta']['modified']
            # Existing file writers omit a null symbol; server DTOs retain it.
            for layer,wire_layer in zip(server['layers'],row['out']['layers'],strict=True):
                if layer['kind']=='labels':
                    for item,wire_item in zip(layer['items'],wire_layer['items'],strict=True):
                        if item.get('symbol') is None:
                            assert 'symbol' not in wire_item
                            item.pop('symbol')
            assert row['out']==server,(case['id'],row)
        else:
            assert row['reason']==expected['reason'],(case['id'],row)
            if expected['reason']!='invalid':assert row['decodes']==0,(case['id'],row)


# Independent literal baseline from delivered6f1ba8355: no new layout helper or label bounds.
LEGACY='''
const config=item=>{const f=m.LABEL_FONTS[item.style],family=item.font&&m.LABEL_FAMILY_FACES[item.font];
 const weight=family?family.face(f.weight):f.weight;
 return {font:`${weight} ${item.size}px ${family?family.family:f.family}`,spacing:f.spacing*item.size,text:f.upper?item.text.toLocaleUpperCase('de-DE'):item.text};};
const legacyBounds=item=>{const {font,spacing,text}=config(item),ctx=document.createElement('canvas').getContext('2d');ctx.font=font;
 const width=ctx.measureText(text).width+(support?spacing*text.length:0),h=item.size*1.3,cy=item.pin?item.y-item.size*.9:item.y;
 const angle=item.rot*Math.PI/180,cos=Math.abs(Math.cos(angle)),sin=Math.abs(Math.sin(angle));
 const bw=width*cos+h*sin+item.size*.4,bh=width*sin+h*cos+item.size*.4;
 let r={x:item.x-bw/2,y:cy-bh/2,w:bw,h:bh};
 if(item.pin){const x=Math.min(r.x,item.x-12),y=Math.min(r.y,item.y-12);r={x,y,w:Math.max(r.x+r.w,item.x+12)-x,h:Math.max(r.y+r.h,item.y+12)-y};}return r;};
const legacyDraw=(ctx,item)=>{const {font,spacing,text}=config(item);ctx.save();
 if(item.pin){ctx.fillStyle='#9c3b2a';ctx.strokeStyle='#3b2a1a';ctx.lineWidth=2.5;ctx.beginPath();ctx.arc(item.x,item.y,7,0,Math.PI*2);ctx.fill();ctx.stroke();}
 const cy=item.pin?item.y-item.size*.9:item.y;ctx.translate(item.x,cy);if(item.rot)ctx.rotate(item.rot*Math.PI/180);ctx.font=font;
 if(support)ctx.letterSpacing=`${spacing}px`;ctx.textAlign='center';ctx.textBaseline='middle';ctx.lineJoin='round';ctx.strokeStyle='rgba(239,226,192,0.82)';ctx.lineWidth=Math.max(3,item.size*.2);
 ctx.strokeText(text,0,0);ctx.fillStyle=item.color;ctx.fillText(text,0,0);ctx.restore();};
'''


def test_untouched_label_commands_pixels_bounds_with_and_without_native_spacing(engine,preview_origin):
    page=engine[1].new_page();page.goto(preview_origin+'/mapmaker/credits.html')
    script='''async()=>{
      const {loadSnapshotFonts}=await import('./js/snapshot.js');await loadSnapshotFonts();const rows=[];
      const descriptor=Object.getOwnPropertyDescriptor(CanvasRenderingContext2D.prototype,'letterSpacing');
      if(!descriptor?.configurable)throw new Error('Cannot exercise absent-letterSpacing baseline');
      try{for(const support of [true,false]){
        if(!support)delete CanvasRenderingContext2D.prototype.letterSpacing;
        const m=await import(support?'./js/render.js':'./js/render.js?fv09-legacy-no-spacing');
    '''+LEGACY+'''
        const items=Object.keys(m.LABEL_FONTS).map((style,i)=>({text:'fi É Auenland',style,size:28,rot:i%2?25:0,pin:!!(i%2),x:256,y:170,color:'#336699'}));
        for(const font of ['literata','cinzel','badscript'])items.push({...items[2],font});
        for(const item of items){
          const canvas=()=>{const c=document.createElement('canvas');c.width=512;c.height=340;return c;},a=canvas(),b=canvas(),calls=[];
          const logged=ctx=>new Proxy(ctx,{get:(target,key)=>typeof target[key]==='function'?(...args)=>{calls.push([key,...args]);return target[key](...args);}:target[key],set:(target,key,value)=>{calls.push(['set',key,value]);target[key]=value;return true;}});
          m.drawLabel(logged(a.getContext('2d')),item,{});const actual=calls.splice(0);legacyDraw(logged(b.getContext('2d')),item);
          const x=a.getContext('2d').getImageData(0,0,512,340).data,y=b.getContext('2d').getImageData(0,0,512,340).data;
          rows.push({support,style:item.style,font:item.font||'',commands:JSON.stringify(actual)===JSON.stringify(calls),pixels:x.every((v,i)=>v===y[i]),bounds:JSON.stringify(m.labelBounds(item))===JSON.stringify(legacyBounds(item))});
        }
      }}finally{Object.defineProperty(CanvasRenderingContext2D.prototype,'letterSpacing',descriptor);}
      return rows;
    }'''
    rows=page.evaluate(script);page.close();assert len(rows)==18
    assert all(r['commands'] and r['pixels'] and r['bounds'] for r in rows),[r for r in rows if not(r['commands'] and r['pixels'] and r['bounds'])]


def test_real_font_graphemes_ligatures_arc_ink_hit_and_marquee(engine,preview_origin):
    page=engine[1].new_page();page.goto(preview_origin+'/mapmaker/credits.html')
    data=page.evaluate('''async()=>{
      const {loadSnapshotFonts}=await import('./js/snapshot.js');await loadSnapshotFonts();
      const m=await import('./js/render.js'),g=await import('./js/label-layout.js'),ctx=document.createElement('canvas').getContext('2d');
      const clusters=['e\\u0301','👨‍👩‍👧','🇩🇪','1️⃣'].map(text=>g.localLabelLayout({text,font:'24px Literata',size:24,spacing:0,tracking:.2,arc:90},ctx).units.map(u=>u.text));
      const fi=g.localLabelLayout({text:'fi',font:'24px Literata',size:24,spacing:0,tracking:0,arc:0},ctx);
      const modes=[g.labelLayoutMode({text:'Hallo',cursive:true}),g.labelLayoutMode({text:'مرحبا',cursive:true}),g.labelLayoutMode({text:'नमस्ते'})];
      const segmenter=Intl.Segmenter;try{Intl.Segmenter=undefined;modes.push(g.labelLayoutMode({text:'Hallo'}));}finally{Intl.Segmenter=segmenter;}
      const cursive=g.localLabelLayout({text:'Eulen Wald',font:'32px BadScript',size:32,spacing:1,cursive:true,tracking:.3,arc:120},ctx);
      const item={x:256,y:90,text:'AUENWALD',style:'water',font:'cinzel',size:40,rot:0,color:'#336699',pin:false,tracking:.3,arc:180};
      const layout=m.labelLayout(item),empty={x:item.x,y:item.y+Math.max(...layout.units.map(u=>u.y))*.75};
      const unit=layout.units[0],filled={x:item.x+unit.x,y:item.y+unit.y},bounds=m.labelBounds(item);
      const canvas=document.createElement('canvas');canvas.width=512;canvas.height=340;const draw=canvas.getContext('2d');m.drawLabel(draw,item,{});
      const pixels=draw.getImageData(0,0,512,340).data;let ink=0,outside=0;
      for(let y=0;y<340;y++)for(let x=0;x<512;x++)if(pixels[(y*512+x)*4+3]){ink++;if(x<bounds.x-1||x>bounds.x+bounds.w+1||y<bounds.y-1||y>bounds.y+bounds.h+1)outside++;}
      const rotated={...item,rot:45,pin:true},r=m.labelLayout(rotated),u=r.units[0],a=Math.PI/4;
      const rotatedPoint={x:rotated.x+u.x*Math.cos(a)-u.y*Math.sin(a),y:rotated.y-rotated.size*.9+u.x*Math.sin(a)+u.y*Math.cos(a)};
      return {clusters,fi:fi.units.map(u=>u.text),modes,cursive:cursive.units.map(u=>u.text),bounds,empty,ink,outside,
        emptyHit:m.labelHit(item,empty,0),emptyMarquee:m.labelIntersects(item,{x:empty.x-3,y:empty.y-3,w:6,h:6}),
        filledHit:m.labelHit(item,filled,0),filledMarquee:m.labelIntersects(item,{x:filled.x-2,y:filled.y-2,w:4,h:4}),
        rotatedHit:m.labelHit(rotated,rotatedPoint,0),pinHit:m.labelHit(rotated,{x:item.x,y:item.y},0),
        symbolHit:m.labelHit({...item,symbol:{size:30}}, {x:item.x,y:item.y},0)};
    }''');page.close()
    assert data['clusters']==[['é'],['👨‍👩‍👧'],['🇩🇪'],['1️⃣']] and data['fi']==['fi']
    assert data['modes']==[{'mode':'word','reason':'cursive'},{'mode':'run','reason':'rtl'},{'mode':'run','reason':'unsupported-script'},{'mode':'run','reason':'segmenter-unavailable'}]
    assert data['cursive']==['Eulen',' ','Wald']
    assert data['ink']>200 and data['outside']==0,data
    assert not data['emptyHit'] and not data['emptyMarquee'] and data['filledHit'] and data['filledMarquee'],data
    assert data['rotatedHit'] and data['pinHit'] and data['symbolHit'],data
    b,p=data['bounds'],data['empty'];assert b['x']<p['x']<b['x']+b['w'] and b['y']<p['y']<b['y']+b['h']


def label_item(page):
    return next(row for row in summary(page)['items'] if 'text' in row)


def set_range(page,selector,value):
    page.locator(selector).evaluate('(el,value)=>{el.value=value;el.dispatchEvent(new Event("input",{bubbles:true}));el.dispatchEvent(new Event("change",{bubbles:true}));}',str(value))


def test_independent_label_controls_shaping_undo_and_saved_outputs(site,engine,tmp_path):
    name,browser=engine;narrow=name=='firefox';prefs={'language':'en' if narrow else 'de','theme':'paper' if narrow else 'night'}
    page,errors=site[3](browser,index=1 if narrow else 0,width=390 if narrow else 1440,preferences=prefs)
    page.locator('#newMapWidth').fill('512');page.locator('#newMapHeight').fill('512');page.locator('#newEmpty').click();page.locator('[data-tool=label]').click()
    if narrow:page.locator('#tab-tool').click()
    page.locator('#labelStyle').select_option('water');page.locator('#labelFont').select_option('literata');page.locator('#labelPin').uncheck()
    if narrow:page.locator('#tab-tool').click()
    click_doc(page,256,256);page.wait_for_function('()=>window.rdMapmaker?.summary()?.items.some(i=>i.text)')
    if not page.locator('#selText').is_visible():page.locator('#tab-tool').click()
    text='Fiori é';page.locator('#selText').fill(text);page.locator('#selText').press('Enter');initial=label_item(page)
    expect(page.locator('#selTrackingLabel')).to_have_text('Letter spacing' if narrow else 'Laufweite')
    assert 'tracking' not in initial and 'arc' not in initial
    tracking=page.locator('#selTracking');tracking.focus();steps=summary(page)['historySteps'];tracking.press('Home')
    assert label_item(page)['tracking']==0 and summary(page)['historySteps']==steps+1
    page.locator('#undoBtn').click();assert 'tracking' not in label_item(page)
    page.locator('#redoBtn').click();assert label_item(page)['tracking']==0
    tracking.focus();tracking.press('End');assert label_item(page)['tracking']==.5
    tracking.press('ArrowLeft');assert label_item(page)['tracking']==.49
    set_range(page,'#selTracking',20);arc=page.locator('#selArc');arc.focus();steps=summary(page)['historySteps'];arc.press('End')
    assert label_item(page)['arc']==180 and label_item(page)['tracking']==.2 and summary(page)['historySteps']==steps+1
    arc.press('Home');assert label_item(page)['arc']==-180
    set_range(page,'#selArc',120);before=label_item(page);page.locator('#selTrackingReset').click();assert 'tracking' not in label_item(page) and label_item(page)['arc']==120
    page.locator('#undoBtn').click();assert label_item(page)==before;page.locator('#redoBtn').click();assert 'tracking' not in label_item(page)
    page.locator('#undoBtn').click();page.locator('#selArcReset').click();assert 'arc' not in label_item(page) and label_item(page)['tracking']==.2
    page.locator('#undoBtn').click();assert label_item(page)==before
    page.locator('#selFont').select_option('badscript');expect(tracking).to_be_disabled();expect(arc).to_be_enabled();expect(page.locator('#selLayoutHint')).to_be_visible()
    assert label_item(page)['tracking']==.2 and label_item(page)['arc']==120
    page.locator('#selText').fill('مرحبا');expect(tracking).to_be_disabled();expect(arc).to_be_disabled()
    assert label_item(page)['text']=='مرحبا' and label_item(page)['tracking']==.2 and label_item(page)['arc']==120
    page.locator('#selText').fill(text);page.locator('#selText').press('Enter');page.locator('#selFont').select_option('literata');expect(tracking).to_be_enabled();expect(arc).to_be_enabled()
    final=label_item(page);assert final['id']==initial['id'] and final['text']==text and final['size']==initial['size'] and final['tracking']==.2 and final['arc']==120
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+2')
    page.locator('#selArc').scroll_into_view_if_needed();page.screenshot(path=str(tmp_path/f'label-{name}.png'))
    page.locator('#mapTitle').fill('FV09 labels '+name);page.wait_for_function('()=>rdMapmaker.summary().autosave === "saved"',timeout=15000)
    page.reload();page.wait_for_selector('#restoreDialog[open]');page.locator('#restoreYes').click();page.wait_for_function('()=>window.rdMapmaker?.summary()?.items.some(i=>i.text)');assert label_item(page)==final
    with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith('/api/assets/mapmaker/projects')) as response:page.locator('#cloudSave').click()
    assert response.value.status==201
    page.locator('#fileMenuBtn').click()
    with page.expect_download() as downloaded:page.locator('#saveBtn').click()
    project=tmp_path/'labels.rdmap.json';downloaded.value.save_as(project);raw=json.loads(project.read_text());assert raw['requires']==['label-arc','label-tracking']
    assert final['symbol'] is None
    expected={k:v for k,v in final.items() if k not in ('layer','symbol')};wire=next(l for l in raw['layers'] if l['kind']=='labels')['items'][0];assert wire==expected
    normalized,_=normalize_document(raw);assert next(l for l in normalized['layers'] if l['kind']=='labels')['items'][0]=={k:v for k,v in final.items() if k!='layer'}
    other,other_errors=site[3](browser,index=1 if narrow else 0,width=390 if narrow else 1440,preferences=prefs);other.locator('#libraryList .mm-btn-primary').click();expect(other.locator('#mapTitle')).to_have_value('FV09 labels '+name);assert label_item(other)==final
    imported,import_errors=site[3](browser,index=1 if narrow else 0,width=390 if narrow else 1440,preferences=prefs);imported.locator('#fileInput').set_input_files(project);expect(imported.locator('#mapTitle')).to_have_value('FV09 labels '+name);assert label_item(imported)==final
    pixels=other.evaluate('rdMapmaker.sampleRegion(64,144,384,224)');other.locator('#exportActionBtn').click()
    with other.expect_download() as downloaded:other.locator('#exportBundle').click()
    bundle=tmp_path/'labels.zip';downloaded.value.save_as(bundle)
    with zipfile.ZipFile(bundle) as archive:
        bundled=json.loads(archive.read(next(n for n in archive.namelist() if n.endswith('.rdmap.json'))));assert next(l for l in bundled['layers'] if l['kind']=='labels')['items'][0]==wire
        with Image.open(io.BytesIO(archive.read(next(n for n in archive.namelist() if n.endswith('.png'))))) as image:
            image.load();assert image.info['Credits']==archive.read('CREDITS.txt').decode();assert list(image.convert('RGBA').crop((64,144,448,368)).tobytes())==pixels
    clean(page,errors);clean(other,other_errors);clean(imported,import_errors)


def test_stored_atlas_table_snapshot_uses_the_same_label_layout(engine,preview_origin):
    page=engine[1].new_page();page.goto(preview_origin+'/mapmaker/credits.html')
    raw=build(next(case for case in SHARED['cases'] if case['id']=='independent-combined'))
    result=page.evaluate('''async raw=>{
      const s=await import('./js/snapshot.js'),m=await import('./js/document.js'),{Renderer}=await import('./js/render.js');await s.loadSnapshotFonts();
      const palette={stamps:new Map(),packs:[],ensureDocumentImages:async()=>{}},doc=await m.materialize(m.validateDocument(raw,{knownAssets:palette.stamps}));
      const renderer=new Renderer(palette);renderer.setDocument(doc);const expected=renderer.renderExport(1).getContext('2d').getImageData(0,0,512,512).data;
      const snapshot=await s.snapshotFromProject({project:{id:'qa-label-snapshot',revision:7},document:raw,palette});
      const pixels=async blob=>{const bitmap=await createImageBitmap(blob),canvas=document.createElement('canvas');canvas.width=512;canvas.height=512;const ctx=canvas.getContext('2d');ctx.drawImage(bitmap,0,0);bitmap.close();return ctx.getImageData(0,0,512,512).data;};
      const actual=await pixels(snapshot.blob),legacy=structuredClone(raw);legacy.version=1;delete legacy.requires;delete legacy.layers[0].items[0].tracking;delete legacy.layers[0].items[0].arc;
      const old=await s.snapshotFromProject({project:{id:'qa-label-legacy',revision:1},document:legacy,palette}),oldPixels=await pixels(old.blob);
      return {id:snapshot.projectId,revision:snapshot.revision,width:snapshot.width,height:snapshot.height,match:actual.every((v,i)=>v===expected[i]),changed:actual.reduce((n,v,i)=>n+(v!==oldPixels[i]),0)};
    }''',raw);page.close()
    assert (result['id'],result['revision'],result['width'],result['height'],result['match'])==('qa-label-snapshot',7,512,512,True)
    assert result['changed']>100
