"""One combined FV09 normal-UI map: styled local curves, linked mouths and a curved label."""
import io
import json
import zipfile

from PIL import Image
from playwright.sync_api import expect

from tests.test_fv09_path_style_browser import click_doc
from vtt.mapmaker_document import normalize_document


def combined_journey(page,open_page,browser,root,engine,project_id):
    narrow=engine=='firefox'
    def items():return page.evaluate('rdMapmaker.summary().items')
    original=items();old_path=next(i for i in original if 'points' in i);places=[i for i in original if i.get('place')];assert len(places)==2
    page.locator('[data-tool=path]').click()
    if not page.locator('#pathMaterial').is_visible():page.locator('#tab-tool').click()
    page.locator('#pathMaterial').select_option('river');page.locator('#pathDash').select_option('dashed');page.locator('#pathOwnColor').check()
    page.locator('#pathColor').evaluate("el=>{el.value='#336699';el.dispatchEvent(new Event('input',{bubbles:true}));el.dispatchEvent(new Event('change',{bubbles:true}));}")
    page.locator('input[name=pathMode][value=nodes]').check();page.locator('#pathCurve').uncheck()
    if narrow:page.locator('#tab-tool').click()
    for x,y in [(64,224),(256,248),(448,224)]:click_doc(page,x,y)
    page.keyboard.press('Enter');page.wait_for_function('()=>rdMapmaker.summary().items.filter(i=>i.points).length===2')
    path_id=page.evaluate('rdMapmaker.summary().selection');assert path_id!=old_path['id']
    if not page.locator('#selPathMaterial').is_visible():page.locator('#tab-tool').click()
    page.locator('#selPathName').fill('Verbundener Fluss');page.locator('#selPathName').press('Enter')
    page.locator('#selPathNode').select_option('1');page.locator('#selPathNodeShape').select_option('curve')
    page.locator('#selPathNodeHardness').evaluate("el=>{el.value='50';el.dispatchEvent(new Event('input',{bubbles:true}));el.dispatchEvent(new Event('change',{bubbles:true}));}")
    page.locator('#selPathMouth').select_option('end');page.locator('#selPathPlaces').select_option([i['id'] for i in places]);expect(page.locator('#selPathMouthHint')).to_be_hidden()
    page.locator('#tab-objects').click();page.locator(f'#objectList .mm-object[data-key="{places[0]["id"]}"]').click();page.locator('#tab-tool').click()
    page.locator('#selFont').select_option('cinzel');expect(page.locator('#selTracking')).to_be_enabled()
    for selector,value in [('#selTracking','10'),('#selArc','60')]:
        page.locator(selector).evaluate('(el,value)=>{el.value=value;el.dispatchEvent(new Event("input",{bubbles:true}));el.dispatchEvent(new Event("change",{bubbles:true}));}',value)
    final={i['id']:i for i in items()};assert len(final)==4 and final[old_path['id']]==old_path
    path=final[path_id];label=final[places[0]['id']]
    assert path['material']=='river' and path['dash']=='dashed' and path['color']=='#336699' and path['points'][1]['round']==.5
    assert path['mouth']=='end' and path['places']==[i['id'] for i in places]
    assert label['text']==places[0]['text'] and label['place']==places[0]['place'] and label['font']=='cinzel' and label['tracking']==.1 and label['arc']==60
    page.locator('#selArc').scroll_into_view_if_needed();page.screenshot(path=str(root/f'combined-label-{engine}.png'))
    with page.expect_response(lambda r:r.request.method=='PUT' and r.url.endswith('/api/assets/mapmaker/projects/'+str(project_id))) as saved:page.locator('#cloudSave').click()
    assert saved.value.status==200 and saved.value.json()['project']['revision']==2
    page.locator('#fileMenuBtn').click()
    with page.expect_download() as downloaded:page.locator('#saveBtn').click()
    project=root/f'combined-{engine}.rdmap.json';downloaded.value.save_as(project);raw=json.loads(project.read_text())
    assert raw['requires']==['label-arc','label-tracking','path-mouth','path-nodes','path-places','path-style']
    normalized,_=normalize_document(raw);wire={i['id']:i for layer in normalized['layers'] if 'items' in layer for i in layer['items']}
    assert wire=={key:{k:v for k,v in item.items() if k!='layer'} for key,item in final.items()}
    pixels=page.evaluate('rdMapmaker.sampleRegion(32,112,448,256)');page.locator('#exportActionBtn').click()
    with page.expect_download() as downloaded:page.locator('#exportBundle').click()
    bundle=root/f'combined-{engine}.zip';downloaded.value.save_as(bundle)
    with zipfile.ZipFile(bundle) as archive:
        bundled=json.loads(archive.read(next(n for n in archive.namelist() if n.endswith('.rdmap.json'))));assert normalize_document(bundled)[0]['layers']==normalized['layers']
        with Image.open(io.BytesIO(archive.read(next(n for n in archive.namelist() if n.endswith('.png'))))) as image:
            image.load();assert image.info['Credits']==archive.read('CREDITS.txt').decode()
            actual=list(image.convert('RGBA').crop((32,112,480,368)).tobytes())
            if actual!=pixels:
                differences=[i for i in range(0,len(pixels),4) if pixels[i:i+4]!=actual[i:i+4]]
                coords=[(32+(i//4)%448,112+(i//4)//448) for i in differences]
                diagnostic={'pixels':len(differences),'bounds':[min(x for x,y in coords),min(y for x,y in coords),max(x for x,y in coords),max(y for x,y in coords)],
                    'samples':[{'x':32+(i//4)%448,'y':112+(i//4)//448,'preview':pixels[i:i+4],'export':actual[i:i+4]} for i in differences[:30]],'items':final}
                (root/f'combined-mismatch-{engine}.json').write_text(json.dumps(diagnostic,indent=2)+'\n')
            assert actual==pixels
    reopened,errors=open_page(browser,index=1 if narrow else 0,width=390 if narrow else 1440)
    reopened.locator(f'#libraryList li[data-project-id="{project_id}"] .mm-btn-primary').click();expect(reopened.locator('#mapTitle')).to_have_value('FV09 final paths '+engine)
    assert {i['id']:i for i in reopened.evaluate('rdMapmaker.summary().items')}==final and reopened.evaluate('rdMapmaker.sampleRegion(32,112,448,256)')==pixels
    assert not errors and not page.evaluate('window.__csp') and not reopened.evaluate('window.__csp')
    return {'six_fv09_tokens_together':True,'existing_path_and_place_IDs_preserved':True,'private_revision':2,'file_library_and_PNG_ZIP_match':True}
