"""Normal role navigation, native style editing and scoped private map acceptance."""
import io
import json
import os
import zipfile
from pathlib import Path

from PIL import Image
from playwright.sync_api import expect, sync_playwright

from tests.test_fv03_prototype_navigation_browser import navigation

ROOT=Path(os.environ['PROOF_ROOT']);ORIGIN='https://vtt.roll-drauf.de'
fixture=json.loads((ROOT/'private-live-credentials.json').read_text())
proof={'status':'running','journeys':[],'created_project_ids':[],'deleted_project_ids':[],'real_oauth_tested':False}


def record():
    (ROOT/'live.json').write_text(json.dumps(proof,indent=2)+'\n')


def state(page):
    return page.evaluate('rdMapmaker.summary()')


def path_item(page):
    return next(row for row in state(page)['items'] if 'points' in row)


def click_doc(page,x,y):
    point=page.evaluate('([x,y])=>rdMapmaker.docToClient(x,y)',[x,y])
    assert page.evaluate('p=>document.elementFromPoint(p.x,p.y)?.id',point)=='mapCanvas',point
    page.mouse.click(point['x'],point['y'])


record()
with sync_playwright() as runtime:
    for engine,role,width,language,theme in [('chromium','dm',1440,'de','night'),('firefox','player',390,'en','paper')]:
        browser=getattr(runtime,engine).launch(headless=True,**({'args':['--no-sandbox']} if engine=='chromium' else {}))
        auth=fixture['users'][role];contexts=[];errors=[];phase='dashboard navigation';narrow=width<=760

        def new_page(browser=browser,width=width,language=language,theme=theme,auth=auth,contexts=contexts,errors=errors):
            context=browser.new_context(viewport={'width':width,'height':1000},accept_downloads=True,reduced_motion='reduce');contexts.append(context)
            prefs={'language':language,'theme':theme,'contentLanguage':'auto','unit':'m'}
            context.add_init_script('localStorage.setItem("vtt.display.v1",'+json.dumps(json.dumps(prefs))+')')
            context.add_cookies([{'name':'access_token_cookie','value':auth['token'],'url':ORIGIN,'httpOnly':True,'secure':True},
                                {'name':'csrf_access_token','value':auth['csrf'],'url':ORIGIN,'secure':True}])
            page=context.new_page();page.set_default_timeout(30000);page.on('pageerror',lambda error,errors=errors:errors.append(type(error).__name__))
            return page

        try:
            page=new_page();page.goto(ORIGIN+'/dashboard');expect(page.locator('.vtt-account-name:visible')).to_have_text(auth['username'])
            navigation(page).locator('a[href="/mapmaker"]').click();expect(page.locator('#app')).to_have_attribute('data-state','ready',timeout=60000)
            page.locator('#newMapWidth').fill('512');page.locator('#newMapHeight').fill('512');page.locator('#newEmpty').click()
            phase='preset and native path'
            page.locator('[data-tool="path"]').click()
            if narrow:page.locator('#tab-tool').click()
            page.locator('#pathPreset').select_option('forest');expect(page.locator('#pathPreset')).to_have_value('forest')
            expect(page.locator('#pathMaterial')).to_have_value('trail');expect(page.locator('#pathDash')).to_have_value('dashed')
            expect(page.locator('#pathColor')).to_have_value('#687747');expect(page.locator('#pathWidthNumber')).to_have_value('8')
            page.screenshot(path=str(ROOT/f'tool-{engine}-{width}-{theme}.png'))
            page.locator('input[name=pathMode][value=nodes]').check();page.locator('#pathCurve').uncheck()
            if narrow:page.locator('#tab-tool').click()
            click_doc(page,96,160);click_doc(page,384,160);page.keyboard.press('Enter');page.wait_for_function('rdMapmaker.summary().items.some(i=>i.points)')
            initial=path_item(page);assert initial['material']=='trail' and initial['dash']=='dashed' and initial['color']=='#687747'
            if narrow:page.locator('#tab-tool').click()
            phase='inspector and optional-field Undo'
            steps=state(page)['historySteps'];page.locator('#selPathDash').select_option('dotted');assert state(page)['historySteps']==steps+1
            page.locator('#undoBtn').click();assert path_item(page)['dash']=='dashed'
            page.locator('#redoBtn').click();assert path_item(page)['dash']=='dotted'
            page.locator('#selPathOwnColor').uncheck();assert 'color' not in path_item(page)
            page.locator('#undoBtn').click();assert path_item(page)['color']=='#687747'
            page.locator('#redoBtn').click();assert 'color' not in path_item(page)
            page.locator('#selPathOwnColor').check();assert path_item(page)['color']=='#9c8057'
            page.locator('#selPathColor').evaluate("el=>{el.value='#336699';el.dispatchEvent(new Event('input',{bubbles:true}));el.dispatchEvent(new Event('change',{bubbles:true}));}")
            page.locator('#selPathMaterial').select_option('border');final=path_item(page)
            assert final['material']=='border' and final['dash']=='dotted' and final['color']=='#336699'
            assert final['id']==initial['id'] and final['points']==initial['points']
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+2')
            page.screenshot(path=str(ROOT/f'inspector-{engine}-{width}-{theme}.png'))
            phase='private library save and file export'
            title='QA_FV09_STYLE_'+role;page.locator('#mapTitle').fill(title)
            with page.expect_response(lambda response:response.request.method=='POST' and response.url.endswith('/api/assets/mapmaker/projects')) as response:page.locator('#cloudSave').click()
            assert response.value.status==201;project_id=response.value.json()['project']['id'];proof['created_project_ids'].append(project_id);record()
            page.locator('#fileMenuBtn').click()
            with page.expect_download() as downloaded:page.locator('#saveBtn').click()
            project=ROOT/f'qa-{role}.rdmap.json';downloaded.value.save_as(project);raw=json.loads(project.read_text())
            assert raw['version']==2 and raw['requires']==['path-style'];wire_layer=next(row for row in raw['layers'] if row['kind']=='paths')
            assert wire_layer['id']==final['layer'] and wire_layer['items'][0]=={key:value for key,value in final.items() if key!='layer'}
            pixels=page.evaluate('rdMapmaker.sampleRegion(96,144,128,32)')
            page.locator('#exportActionBtn').click()
            with page.expect_download() as downloaded:page.locator('#exportBundle').click()
            bundle=ROOT/f'qa-{role}.zip';downloaded.value.save_as(bundle)
            with zipfile.ZipFile(bundle) as archive:
                bundled=json.loads(archive.read(next(n for n in archive.namelist() if n.endswith('.rdmap.json'))))
                assert next(row for row in bundled['layers'] if row['kind']=='paths')==wire_layer
                with Image.open(io.BytesIO(archive.read(next(n for n in archive.namelist() if n.endswith('.png'))))) as image:
                    image.load();assert image.size==(512,512) and image.info['Credits']==archive.read('CREDITS.txt').decode()
                    assert list(image.convert('RGBA').crop((96,144,224,176)).tobytes())==pixels
            phase='library and file reopen'
            other=new_page();other.goto(ORIGIN+'/mapmaker');expect(other.locator('#app')).to_have_attribute('data-state','ready',timeout=60000)
            other.locator(f'#libraryList li[data-project-id="{project_id}"] .mm-btn-primary').click();expect(other.locator('#mapTitle')).to_have_value(title)
            assert path_item(other)==final and other.evaluate('rdMapmaker.sampleRegion(96,144,128,32)')==pixels
            imported=new_page();imported.goto(ORIGIN+'/mapmaker');expect(imported.locator('#app')).to_have_attribute('data-state','ready',timeout=60000)
            imported.locator('#fileInput').set_input_files(project);expect(imported.locator('#newDialog')).to_be_hidden();expect(imported.locator('#mapTitle')).to_have_value(title)
            assert path_item(imported)==final and imported.evaluate('rdMapmaker.sampleRegion(96,144,128,32)')==pixels
            phase='scoped project cleanup'
            with other.expect_response(lambda response:response.request.method=='GET' and '/api/assets/mapmaker/projects?' in response.url) as listing:
                other.locator('#libraryBtn').click()
            assert listing.value.status==200
            listing.value.finished()
            expect(other.locator('#libraryFeedback')).not_to_have_text('Bibliothek wird geladen …')
            other.locator(f'#libraryList li[data-project-id="{project_id}"] .mm-btn-small').click()
            with other.expect_response(lambda response,project_id=project_id:response.request.method=='DELETE' and response.url.endswith('/api/assets/mapmaker/projects/'+str(project_id))) as deleted:other.locator('#deleteMapConfirm').click()
            assert deleted.value.status==200 and deleted.value.json()['storage']['usedBytes']==0
            expect(other.locator(f'#libraryList li[data-project-id="{project_id}"]')).to_have_count(0);proof['deleted_project_ids'].append(project_id)
            assert not errors
            proof['journeys'].append({'role':role,'engine':engine,'width':width,'language':language,'theme':theme,'normal_dashboard_navigation':True,
                'forest_preset_and_independent_styles':True,'complete_optional_field_undo':True,'file_library_import_exact_style_and_IDs':True,
                'PNG_ZIP_pixels_and_credits_match':True,'own_QA_project_deleted':True,'storage_used_after_delete':0,'browser_errors':errors})
            record()
        except Exception as error:
            proof.update(status='failed',phase=phase,error_type=type(error).__name__,browser_errors=errors);record();page.screenshot(path=str(ROOT/f'failure-{engine}-{width}.png'));raise
        finally:
            for context in contexts:context.close()
            browser.close()
proof['status']='pass';record()
