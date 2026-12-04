"""Real validators, legacy pixels and normal desktop/phone styled-path persistence."""
import io
import json
import zipfile

from PIL import Image
from playwright.sync_api import expect

from tests import test_fv05_tile_transform_browser as tile_browser
from tests import test_mapmaker_browser as map_browser
from tests.test_mapmaker_library_browser import clean, summary
from tests.test_fv09_path_style import SHARED, build
from vtt.mapmaker_document import normalize_document

engine = tile_browser.engine
site = tile_browser.site
preview_origin = map_browser.preview_origin


def test_path_style_cases_match_the_server_before_decode(engine, preview_origin):
    page=engine[1].new_page();page.goto(preview_origin+'/mapmaker/credits.html')
    inputs=[{'case':case,'doc':build(case)} for case in SHARED['cases']]
    rows=page.evaluate('''async inputs => {
        const m=await import('./js/document.js');const original=globalThis.atob;
        let decodes=0;globalThis.atob=(...args)=>{decodes++;return original(...args);};
        const result=[];
        for(const {case:c,doc} of inputs){
            decodes=0;const before=JSON.stringify(doc),row={id:c.id};
            try{const parsed=m.validateDocument(doc,{knownAssets:new Map([['builtin:pin',{w:16,h:16}]])});
                const out=await m.serialize(await m.materialize(parsed));
                Object.assign(row,{ok:true,version:out.version,requires:out.requires||[],item:out.layers[0].items[0]});
            }catch(error){Object.assign(row,{ok:false,reason:error.reason});}
            Object.assign(row,{decodes,unchanged:JSON.stringify(doc)===before});result.push(row);
        }
        return result;
    }''',inputs);page.close()
    for case,row in zip(SHARED['cases'],rows,strict=True):
        expected=case['expect'];assert row['id']==case['id'] and row['unchanged'] and row['ok']==expected['ok'],row
        if not expected['ok']:
            assert row['reason']==expected['reason'],row
            if expected['reason']!='invalid':assert row['decodes']==0,row
        else:
            assert row['version']==expected['version'] and row['requires']==expected['requires'],row
            server,_=normalize_document(build(case));assert row['item']==server['layers'][0]['items'][0],row


def test_line_patterns_custom_colors_and_legacy_pixels(engine, preview_origin):
    page=engine[1].new_page();page.goto(preview_origin+'/mapmaker/credits.html')
    data=page.evaluate('''async () => {
        const m=await import('./js/render.js');
        const canvas=()=>{const c=document.createElement('canvas');c.width=256;c.height=64;return c;};
        const item={x:20,y:30,width:10,material:'border',color:'#336699',curve:false,points:[{x:0,y:0},{x:200,y:0}]};
        const samples={};
        for(const dash of ['', 'dashed','dotted']){const c=canvas();m.drawPath(c.getContext('2d'),{...item,...(dash?{dash}:{})});
            const ctx=c.getContext('2d');samples[dash||'solid']=[30,40,60,80].map(x=>[...ctx.getImageData(x,30,1,1).data]);}
        const legacy=[];
        for(const material of ['road','river'])for(const curve of [false,true]){
            const path={...item,material,curve,points:[{x:0,y:0},{x:90,y:15},{x:200,y:0}]};delete path.color;
            const actual=canvas(),expected=canvas();m.drawPath(actual.getContext('2d'),path);
            const ctx=expected.getContext('2d');ctx.lineCap='round';ctx.lineJoin='round';
            const shape=new Path2D();shape.moveTo(path.x,path.y);
            for(let i=1;i<path.points.length;i++){const p=path.points[i],next=path.points[i+1];
                if(curve)shape.quadraticCurveTo(path.x+p.x,path.y+p.y,path.x+(next?(p.x+next.x)/2:p.x),path.y+(next?(p.y+next.y)/2:p.y));
                else shape.lineTo(path.x+p.x,path.y+p.y);}
            ctx.strokeStyle=material==='river'?'#294d5b':'#4d3527';ctx.lineWidth=path.width+(material==='river'?3:4);ctx.stroke(shape);
            ctx.strokeStyle=material==='river'?'#5d93a0':'#ab8759';ctx.lineWidth=path.width;ctx.stroke(shape);
            const a=actual.getContext('2d').getImageData(0,0,256,64).data,b=ctx.getImageData(0,0,256,64).data;
            legacy.push({material,curve,equal:a.every((v,i)=>v===b[i])});
        }
        return {samples,legacy};
    }''');page.close()
    color=[51,102,153,255];blank=[0,0,0,0]
    assert data['samples']['solid']==[color]*4
    assert data['samples']['dashed']==[color,color,blank,color]
    assert data['samples']['dotted']==[blank,color,color,color]
    assert all(row['equal'] for row in data['legacy']),data['legacy']


def click_doc(page,x,y):
    point=page.evaluate('([x,y])=>rdMapmaker.docToClient(x,y)',[x,y])
    assert page.evaluate('p=>document.elementFromPoint(p.x,p.y)?.id',point)=='mapCanvas',point
    page.mouse.click(point['x'],point['y'])


def path_item(page):
    return next(row for row in summary(page)['items'] if 'points' in row)


def test_presets_style_undo_and_file_library_export_roundtrip(site,engine,tmp_path):
    name,browser=engine;narrow=name=='firefox';language='en' if narrow else 'de'
    preferences={'language':language,'theme':'paper' if narrow else 'night'}
    page,errors=site[3](browser,index=1 if narrow else 0,width=390 if narrow else 1440,preferences=preferences)
    page.locator('#newMapWidth').fill('512');page.locator('#newMapHeight').fill('512');page.locator('#newEmpty').click()
    page.locator('[data-tool="path"]').click()
    if narrow:page.locator('#tab-tool').click()
    page.locator('#pathPreset').select_option('forest')
    expect(page.locator('#pathPreset')).to_have_value('forest')
    expect(page.locator('#pathMaterial')).to_have_value('trail');expect(page.locator('#pathDash')).to_have_value('dashed')
    expect(page.locator('#pathOwnColor')).to_be_checked();expect(page.locator('#pathColor')).to_have_value('#687747')
    expect(page.locator('#pathWidthNumber')).to_have_value('8')
    page.locator('input[name=pathMode][value=nodes]').check();page.locator('#pathCurve').uncheck()
    if narrow:page.locator('#tab-tool').click()
    click_doc(page,96,160);click_doc(page,384,160);page.keyboard.press('Enter')
    page.wait_for_function('rdMapmaker.summary().items.some(i=>i.points)')
    initial=path_item(page);assert initial['material']=='trail' and initial['dash']=='dashed' and initial['color']=='#687747'
    if narrow:page.locator('#tab-tool').click()
    expect(page.locator('#selPathMaterial')).to_have_value('trail');expect(page.locator('#selPathDash')).to_have_value('dashed')
    steps=summary(page)['historySteps'];page.locator('#selPathDash').select_option('dotted')
    assert summary(page)['historySteps']==steps+1 and path_item(page)['dash']=='dotted'
    page.locator('#undoBtn').click();assert path_item(page)['dash']=='dashed'
    page.locator('#redoBtn').click();assert path_item(page)['dash']=='dotted'
    page.locator('#selPathOwnColor').uncheck();assert 'color' not in path_item(page)
    page.locator('#undoBtn').click();assert path_item(page)['color']=='#687747'
    page.locator('#redoBtn').click();assert 'color' not in path_item(page)
    page.locator('#selPathOwnColor').check();assert path_item(page)['color']=='#9c8057'
    page.locator('#undoBtn').click();assert 'color' not in path_item(page)
    page.locator('#redoBtn').click();assert path_item(page)['color']=='#9c8057'
    page.locator('#selPathColor').evaluate("el=>{el.value='#336699';el.dispatchEvent(new Event('input',{bubbles:true}));el.dispatchEvent(new Event('change',{bubbles:true}));}")
    page.locator('#selPathMaterial').select_option('border')
    final=path_item(page);assert final['material']=='border' and final['dash']=='dotted' and final['color']=='#336699'
    assert final['id']==initial['id'] and final['points']==initial['points']
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+2')
    title='FV09 styled path '+name;page.locator('#mapTitle').fill(title)
    with page.expect_response(lambda response:response.request.method=='POST' and response.url.endswith('/api/assets/mapmaker/projects')) as response:page.locator('#cloudSave').click()
    assert response.value.status==201
    page.locator('#fileMenuBtn').click()
    with page.expect_download() as downloaded:page.locator('#saveBtn').click()
    project=tmp_path/'style.rdmap.json';downloaded.value.save_as(project);raw=json.loads(project.read_text())
    assert raw['version']==2 and raw['requires']==['path-style']
    normalized,_=normalize_document(raw);wire=next(l for l in normalized['layers'] if l['kind']=='paths')['items'][0]
    assert next(l for l in normalized['layers'] if l['kind']=='paths')['id']==final['layer']
    assert wire=={key:value for key,value in final.items() if key!='layer'}
    other,other_errors=site[3](browser,index=1 if narrow else 0,width=390 if narrow else 1440,preferences=preferences)
    expect(other.locator('#libraryList')).to_contain_text(title);other.locator('#libraryList .mm-btn-primary').click()
    expect(other.locator('#mapTitle')).to_have_value(title);assert path_item(other)==final
    other.locator('#mapTitle').fill('Temporary unsaved map')
    other.locator('#fileInput').set_input_files(project);expect(other.locator('#replaceDialog')).to_be_visible()
    other.locator('#replaceDiscard').click();expect(other.locator('#mapTitle')).to_have_value(title);assert path_item(other)==final
    pixels=other.evaluate('rdMapmaker.sampleRegion(96,144,128,32)')
    other.locator('#exportActionBtn').click()
    with other.expect_download() as downloaded:other.locator('#exportBundle').click()
    bundle=tmp_path/'style.zip';downloaded.value.save_as(bundle)
    with zipfile.ZipFile(bundle) as archive:
        bundled=json.loads(archive.read(next(n for n in archive.namelist() if n.endswith('.rdmap.json'))))
        assert next(l for l in bundled['layers'] if l['kind']=='paths')['items'][0]==wire
        with Image.open(io.BytesIO(archive.read(next(n for n in archive.namelist() if n.endswith('.png'))))) as image:
            image.load();assert image.size==(512,512) and 'Credits' in image.info
            assert list(image.convert('RGBA').crop((96,144,224,176)).tobytes())==pixels
    clean(page,errors);clean(other,other_errors)
