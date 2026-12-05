"""Real node format parity, legacy command/pixel preservation and normal node-edit persistence."""
import io
import json
import zipfile
from datetime import datetime

from PIL import Image
from playwright.sync_api import expect

from tests import test_fv05_tile_transform_browser as tile_browser
from tests import test_mapmaker_browser as map_browser
from tests.test_fv09_path_nodes import SHARED, build
from tests.test_fv09_path_style_browser import click_doc, path_item
from tests.test_mapmaker_library_browser import clean, summary
from vtt.mapmaker_document import normalize_document

engine=tile_browser.engine
site=tile_browser.site
preview_origin=map_browser.preview_origin


def test_node_values_match_server_and_refuse_before_decode(engine,preview_origin):
    page=engine[1].new_page();page.goto(preview_origin+'/mapmaker/credits.html')
    rows=page.evaluate('''async inputs=>{
        const m=await import('./js/document.js'),original=globalThis.atob;
        let decodes=0;globalThis.atob=(...args)=>{decodes++;return original(...args);};
        const rows=[];
        for(const doc of inputs){const before=JSON.stringify(doc),row={};decodes=0;
            try{const parsed=m.validateDocument(doc,{knownAssets:new Map([['builtin:pin',{w:16,h:16}]])});
                row.out=await m.serialize(await m.materialize(parsed));row.ok=true;
            }catch(error){row.ok=false;row.reason=error.reason;}
            rows.push({...row,decodes,unchanged:JSON.stringify(doc)===before});
        }
        const nonfinite=[];
        for(const value of [NaN,Infinity,-Infinity]){const raw=structuredClone(inputs[2]);raw.layers[0].items[0].points[1].round=value;
            try{m.validateDocument(raw,{knownAssets:new Map()});nonfinite.push(false);}catch(error){nonfinite.push(error.reason==='invalid');}}
        return {rows,nonfinite};
    }''',[build(c) for c in SHARED['cases']]);page.close()
    assert rows['nonfinite']==[True]*3
    for case,row in zip(SHARED['cases'],rows['rows'],strict=True):
        expected=case['expect'];assert row['unchanged'] and row['ok']==expected['ok'],(case['id'],row)
        if expected['ok']:
            server,_=normalize_document(build(case))
            # The file writer intentionally stamps a fresh modification time. Check it explicitly.
            assert datetime.fromisoformat(row['out']['meta']['modified']).tzinfo is not None
            server['meta']['modified']=row['out']['meta']['modified']
            assert row['out']==server,(case['id'],row)
        else:
            assert row['reason']==expected['reason'],(case['id'],row)
            if expected['reason']!='invalid':assert row['decodes']==0,(case['id'],row)


def test_legacy_commands_pixels_and_mixed_hit_bounds(engine,preview_origin):
    page=engine[1].new_page();page.goto(preview_origin+'/mapmaker/credits.html')
    result=page.evaluate('''async()=>{
        const m=await import('./js/render.js'),Native=Path2D;
        const legacy=item=>{const p=new Path2D();p.moveTo(item.x+item.points[0].x,item.y+item.points[0].y);
            for(let i=1;i<item.points.length;i++){const a=item.points[i],b=item.points[i+1];
                if(item.curve)p.quadraticCurveTo(item.x+a.x,item.y+a.y,item.x+(b?(a.x+b.x)/2:a.x),item.y+(b?(a.y+b.y)/2:a.y));
                else p.lineTo(item.x+a.x,item.y+a.y);}return p;};
        class Commands{constructor(){this.commands=[];}moveTo(...a){this.commands.push(['M',...a]);}lineTo(...a){this.commands.push(['L',...a]);}quadraticCurveTo(...a){this.commands.push(['Q',...a]);}}
        const commands=(fn,item)=>{globalThis.Path2D=Commands;try{return fn(item).commands;}finally{globalThis.Path2D=Native;}};
        const pixels=path=>{const c=document.createElement('canvas');c.width=360;c.height=180;const ctx=c.getContext('2d');
            ctx.lineWidth=4;ctx.lineCap='round';ctx.lineJoin='round';ctx.stroke(path);return [...ctx.getImageData(0,0,360,180).data];};
        const points=[{x:0,y:0},{x:100,y:100},{x:200,y:0},{x:300,y:100}],rows=[];
        for(const n of [2,4])for(const curve of [false,true])for(const override of [null,0,1]){
            if(n===2&&override!==null)continue;
            const item={x:20,y:20,width:4,material:'border',curve,points:points.slice(0,n).map((p,i)=>({...p,...(override!==null&&i>0&&i<n-1?{round:override}:{})}))};
            const reference={...item,curve:override===null?curve:!!override};
            const actual=commands(m.pathShape,item),expected=commands(legacy,reference);
            const a=pixels(m.pathShape(item)),b=pixels(legacy(reference));rows.push({n,curve,override,commands:JSON.stringify(actual)===JSON.stringify(expected),pixels:a.every((v,i)=>v===b[i])});
        }
        const mixed={x:20,y:20,width:4,material:'border',curve:false,points:points.map((p,i)=>({...p,...(i===1?{round:.5}:{})}))};
        const ink=pixels(m.pathShape(mixed)),bounds=m.pathBounds(mixed);let inside=true;
        for(let y=0;y<180;y++)for(let x=0;x<360;x++)if(ink[(y*360+x)*4+3]&&(x<bounds.x||y<bounds.y||x>bounds.x+bounds.w||y>bounds.y+bounds.h))inside=false;
        return {rows,mixed:commands(m.pathShape,mixed),inside,hit:m.pathHit(mixed,{x:113.75,y:101.25},0),oldCornerHit:m.pathHit(mixed,{x:120,y:120},0)};
    }''');page.close()
    assert all(row['commands'] and row['pixels'] for row in result['rows']),result
    assert result['mixed']==[['M',20,20],['L',70,70],['Q',120,120,145,95],['L',220,20],['L',320,120]]
    assert result['inside'] and result['hit'] and not result['oldCornerHit']


def change_hardness(page,value):
    page.locator('#selPathNodeHardness').evaluate('(el,value)=>{el.value=value;el.dispatchEvent(new Event("input",{bubbles:true}));el.dispatchEvent(new Event("change",{bubbles:true}));}',str(value))


def drag_node(page,index,dx,dy):
    item=path_item(page);point=item['points'][index]
    a=page.evaluate('([x,y])=>rdMapmaker.docToClient(x,y)',[item['x']+point['x'],item['y']+point['y']])
    b=page.evaluate('([x,y])=>rdMapmaker.docToClient(x,y)',[item['x']+point['x']+dx,item['y']+point['y']+dy])
    assert page.evaluate('p=>document.elementFromPoint(p.x,p.y)?.id',a)=='mapCanvas',a
    page.mouse.move(a['x'],a['y']);page.mouse.down();page.mouse.move(b['x'],b['y'],steps=5);page.mouse.up()


def test_node_inspector_drag_undo_draft_file_library_export(site,engine,tmp_path):
    name,browser=engine;narrow=name=='firefox';prefs={'language':'en' if narrow else 'de','theme':'paper' if narrow else 'night'}
    page,errors=site[3](browser,index=1 if narrow else 0,width=390 if narrow else 1440,preferences=prefs)
    page.locator('#newMapWidth').fill('512');page.locator('#newMapHeight').fill('512');page.locator('#newEmpty').click();page.locator('[data-tool=path]').click()
    if narrow:page.locator('#tab-tool').click()
    page.locator('input[name=pathMode][value=nodes]').check();page.locator('#pathCurve').uncheck()
    if narrow:page.locator('#tab-tool').click()
    for x,y in [(80,140),(200,280),(320,140),(430,280)]:click_doc(page,x,y)
    page.keyboard.press('Enter');page.wait_for_function('()=>rdMapmaker.summary().items.some(i=>i.points)')
    initial=path_item(page)
    if narrow:page.locator('#tab-tool').click()
    expect(page.locator('#selPathNodeLabel')).to_have_text('Path point' if narrow else 'Wegpunkt')
    page.locator('#selPathNode').select_option('1');expect(page.locator('#pathNodeMode')).to_be_checked();assert summary(page)['tool']=='select'
    steps=summary(page)['historySteps'];page.locator('#selPathNodeShape').select_option('corner');assert path_item(page)['points'][1]['round']==0
    assert summary(page)['historySteps']==steps+1
    page.locator('#undoBtn').click();assert 'round' not in path_item(page)['points'][1]
    page.locator('#redoBtn').click();assert path_item(page)['points'][1]['round']==0
    slider=page.locator('#selPathNodeHardness');expect(slider).to_be_enabled();slider.focus();slider.press('Home');assert path_item(page)['points'][1]['round']==1
    slider.press('End');assert path_item(page)['points'][1]['round']==0;expect(slider).to_be_enabled()
    slider.press('ArrowLeft');assert path_item(page)['points'][1]['round']==.01
    steps=summary(page)['historySteps'];slider.evaluate('el=>{for(const value of [20,30]){el.value=value;el.dispatchEvent(new Event("input",{bubbles:true}));}el.dispatchEvent(new Event("change",{bubbles:true}));}')
    assert summary(page)['historySteps']==steps+1 and path_item(page)['points'][1]['round']==.7
    page.locator('#selPathNode').select_option('2');page.locator('#selPathNodeShape').select_option('curve');change_hardness(page,67)
    assert path_item(page)['points'][2]['round']==.33
    page.locator('#selPathCurve').check();assert [p.get('round') for p in path_item(page)['points']]==[None,.7,.33,None]
    page.locator('#selPathCurve').uncheck();page.locator('#selPathNodeReset').click();assert 'round' not in path_item(page)['points'][2]
    page.locator('#undoBtn').click();assert path_item(page)['points'][2]['round']==.33
    page.locator('#redoBtn').click();assert 'round' not in path_item(page)['points'][2]
    page.locator('#undoBtn').click()
    if narrow:page.locator('#tab-tool').click()
    before=path_item(page);drag_node(page,1,16,-12);after=path_item(page)
    assert [p.get('round') for p in after['points']]==[None,.7,.33,None] and after['points'][1]!=before['points'][1]
    page.locator('#undoBtn').click();assert path_item(page)==before;page.locator('#redoBtn').click();assert path_item(page)==after
    before=after;drag_node(page,0,12,8);after=path_item(page)
    assert after['points'][0]=={'x':0,'y':0} and [p.get('round') for p in after['points']]==[None,.7,.33,None]
    assert after['x']!=before['x'] and after['y']!=before['y'];expect(page.locator('#selPathNode')).to_have_value('')
    page.locator('#undoBtn').click();assert path_item(page)==before;page.locator('#redoBtn').click();assert path_item(page)==after
    drag_node(page,3,-12,-8);final=path_item(page)
    assert final['id']==initial['id'] and [p.get('round') for p in final['points']]==[None,.7,.33,None]
    page.locator('#mapTitle').fill('FV09 nodes '+name);page.wait_for_function('()=>rdMapmaker.summary().autosave === "saved"',timeout=15000)
    page.reload();page.wait_for_selector('#restoreDialog[open]');page.locator('#restoreYes').click();page.wait_for_function('()=>window.rdMapmaker?.summary()?.items.some(i=>i.points)');assert path_item(page)==final
    with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith('/api/assets/mapmaker/projects')) as response:page.locator('#cloudSave').click()
    assert response.value.status==201
    page.locator('#fileMenuBtn').click()
    with page.expect_download() as downloaded:page.locator('#saveBtn').click()
    project=tmp_path/'nodes.rdmap.json';downloaded.value.save_as(project);raw=json.loads(project.read_text());assert raw['requires']==['path-nodes']
    normalized,_=normalize_document(raw);wire=next(l for l in normalized['layers'] if l['kind']=='paths')['items'][0]
    assert wire=={k:v for k,v in final.items() if k!='layer'}
    other,other_errors=site[3](browser,index=1 if narrow else 0,width=390 if narrow else 1440,preferences=prefs)
    other.locator('#libraryList .mm-btn-primary').click();expect(other.locator('#newDialog')).to_be_hidden();expect(other.locator('#mapTitle')).to_have_value('FV09 nodes '+name);assert path_item(other)==final
    imported,import_errors=site[3](browser,index=1 if narrow else 0,width=390 if narrow else 1440,preferences=prefs)
    imported.locator('#fileInput').set_input_files(project);expect(imported.locator('#newDialog')).to_be_hidden();expect(imported.locator('#mapTitle')).to_have_value('FV09 nodes '+name);assert path_item(imported)==final
    pixels=other.evaluate('rdMapmaker.sampleRegion(64,112,384,200)');other.locator('#exportActionBtn').click()
    with other.expect_download() as downloaded:other.locator('#exportBundle').click()
    bundle=tmp_path/'nodes.zip';downloaded.value.save_as(bundle)
    with zipfile.ZipFile(bundle) as archive:
        bundled=json.loads(archive.read(next(n for n in archive.namelist() if n.endswith('.rdmap.json'))));assert next(l for l in bundled['layers'] if l['kind']=='paths')['items'][0]==wire
        with Image.open(io.BytesIO(archive.read(next(n for n in archive.namelist() if n.endswith('.png'))))) as image:
            image.load();assert image.info['Credits']==archive.read('CREDITS.txt').decode()
            assert list(image.convert('RGBA').crop((64,112,448,312)).tobytes())==pixels
    clean(page,errors);clean(other,other_errors);clean(imported,import_errors)


def test_join_keeps_node_metadata_in_all_endpoint_directions(site,engine,tmp_path):
    page,errors=site[3](engine[1]);original={}
    for mine in ['start','end']:
        for theirs in ['start','end']:
            raw=build(SHARED['cases'][2]);raw.update(version=2,requires=['path-nodes','path-style'])
            own={'id':'own','x':96,'y':128,'material':'road','width':10,'curve':True,'color':'#336699','name':'Own',
                 'points':[{'x':0,'y':0},{'x':100,'y':80,'round':.2},{'x':200,'y':0}]}
            junction=96 if mine=='start' else 296
            coords=[{'x':junction,'y':128},{'x':junction+(70 if mine=='end' else -30),'y':208,'round':.8},{'x':junction+(140 if mine=='end' else -60),'y':288}]
            if theirs=='end':coords.reverse()
            other={'id':'other','x':coords[0]['x'],'y':coords[0]['y'],'material':'road','width':16,'curve':False,'color':'#abcdef','name':'Other',
                   'points':[{**p,'x':p['x']-coords[0]['x'],'y':p['y']-coords[0]['y']} for p in coords]}
            raw['meta']['title']=f'Join {mine} {theirs}';raw['layers'][0]['items']=[own,other];project=tmp_path/f'join-{mine}-{theirs}.rdmap.json';project.write_text(json.dumps(raw))
            page.locator('#fileInput').set_input_files(project)
            if page.locator('#replaceDialog').is_visible():page.locator('#replaceDiscard').click()
            expect(page.locator('#newDialog')).to_be_hidden();expect(page.locator('#mapTitle')).to_have_value(raw['meta']['title']);page.locator('#tab-objects').click()
            page.locator('#objectList .mm-object').filter(has_text='Own').click();original={i['id']:i for i in summary(page)['items']}
            page.locator('#tab-tool').click();page.locator('#selPathNode').select_option('1')
            steps=summary(page)['historySteps'];page.locator('#selPathConnect').click();joined=path_item(page)
            assert len(summary(page)['items'])==1 and joined['id']=='own' and joined['name']=='Own' and joined['curve'] is True and joined['color']=='#336699'
            assert [p.get('round') for p in joined['points']]==([None,.2,None,.8,None] if mine=='end' else [None,.8,None,.2,None])
            assert joined['points'][0]=={'x':0,'y':0} and 'round' not in joined['points'][-1]
            expect(page.locator('#selPathNode')).to_have_value('');assert summary(page)['historySteps']==steps+1
            page.locator('#undoBtn').click();assert {i['id']:i for i in summary(page)['items']}==original
            page.locator('#redoBtn').click();assert path_item(page)==joined
    clean(page,errors)
