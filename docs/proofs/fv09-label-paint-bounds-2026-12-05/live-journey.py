"""Run the same mouth/place editing/persistence acceptance through normal live role navigation, then scoped cleanup."""
import importlib.util
import json
import os
import re
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from tests.test_fv03_prototype_navigation_browser import navigation
from tests.test_fv09_path_links_mouth_browser import (
    test_linked_places_mouth_atomic_cleanup_undo_and_saved_outputs as feature_journey,
)
from tests.test_mapmaker_library_browser import CSP_PROBE

ROOT=Path(os.environ['PROOF_ROOT']);ORIGIN='https://vtt.roll-drauf.de'
spec=importlib.util.spec_from_file_location('fv09_combined',Path(__file__).parent.parent/'fv09-final-paths-2026-12-05'/'combined-journey.py')
combined=importlib.util.module_from_spec(spec);spec.loader.exec_module(combined)
fixture=json.loads((ROOT/'private-live-credentials.json').read_text())
proof={'status':'running','journeys':[],'created_project_ids':[],'deleted_project_ids':[],'real_oauth_tested':False}


def record():
    (ROOT/'live.json').write_text(json.dumps(proof,indent=2)+'\n')


record()
with sync_playwright() as runtime:
    for engine,role,width,language,theme in [('chromium','dm',1440,'de','night'),('firefox','player',390,'en','paper')]:
        browser=getattr(runtime,engine).launch(headless=True,**({'args':['--no-sandbox']} if engine=='chromium' else {}))
        auth=fixture['users'][role];contexts=[];pages=[];all_errors=[];saved=[];phase='normal dashboard navigation'

        def open_page(browser=browser,index=0,width=width,preferences=None,language=language,theme=theme,auth=auth,contexts=contexts,pages=pages,all_errors=all_errors):
            context=browser.new_context(viewport={'width':width,'height':1000},accept_downloads=True,reduced_motion='reduce');contexts.append(context)
            prefs={'language':language,'theme':theme,'contentLanguage':'auto','unit':'m'}
            context.add_init_script('localStorage.setItem("vtt.display.v1",'+json.dumps(json.dumps(prefs))+')');context.add_init_script(CSP_PROBE)
            context.add_cookies([{'name':'access_token_cookie','value':auth['token'],'url':ORIGIN,'httpOnly':True,'secure':True},
                                {'name':'csrf_access_token','value':auth['csrf'],'url':ORIGIN,'secure':True}])
            page=context.new_page();page.set_default_timeout(30000);errors=[];all_errors.append(errors);pages.append(page)
            page.on('pageerror',lambda error,errors=errors:errors.append(type(error).__name__))
            page.goto(ORIGIN+'/dashboard');expect(page.locator('.vtt-account-name:visible')).to_have_text(auth['username'])
            navigation(page).locator('a[href="/mapmaker"]').click();expect(page.locator('#app')).to_have_attribute('data-state','ready',timeout=60000)
            return page,errors

        try:
            first,first_errors=open_page();opened=[False]

            def site_open(browser,index=0,width=width,preferences=None,opened=opened,first=first,first_errors=first_errors,opener=open_page):
                if not opened[0]:
                    opened[0]=True
                    return first,first_errors
                return opener(browser,index=index,width=width,preferences=preferences)

            phase='river mouth/place links, atomic target cleanup Undo, draft/file/library/export'
            first.on('response',lambda response,saved=saved:saved.append(response) if response.request.method=='POST' and response.url.endswith('/api/assets/mapmaker/projects') else None)
            feature_journey((None,None,ORIGIN,site_open),(engine,browser),ROOT)
            assert len(saved)==1 and saved[0].status==201;project_id=saved[0].json()['project']['id'];proof['created_project_ids'].append(project_id);record()
            other=pages[1]
            phase='combined styled node path, linked mouth and curved label'
            combined_result=combined.combined_journey(other,open_page,browser,ROOT,engine,project_id)
            phase='scoped private project cleanup'
            with other.expect_response(lambda response:response.request.method=='GET' and '/api/assets/mapmaker/projects?' in response.url) as listing:other.locator('#libraryBtn').click()
            assert listing.value.status==200
            expect(other.locator('#libraryFeedback')).not_to_have_text(re.compile(r'.*(loading|wird geladen).*',re.IGNORECASE))
            row=other.locator(f'#libraryList li[data-project-id="{project_id}"]');expect(row).to_contain_text('FV09 final paths '+engine);row.locator('.mm-btn-small').click()
            with other.expect_response(lambda response,project_id=project_id:response.request.method=='DELETE' and response.url.endswith('/api/assets/mapmaker/projects/'+str(project_id))) as deleted:other.locator('#deleteMapConfirm').click()
            assert deleted.value.status==200 and deleted.value.json()['storage']['usedBytes']==0;expect(row).to_have_count(0);proof['deleted_project_ids'].append(project_id)
            assert all(not errors for errors in all_errors)
            proof['journeys'].append({'role':role,'engine':engine,'width':width,'language':language,'theme':theme,'normal_dashboard_navigation':True,
                'same_focused_final_path_acceptance':True,'combined_FV09':combined_result,'mouth_places_and_atomic_target_cleanup_undo':True,'path_points_labels_and_IDs_preserved':True,
                'draft_file_library_import_exact_links_mouth_and_IDs':True,'PNG_ZIP_pixels_and_credits_match':True,'own_QA_project_deleted':True,'storage_used_after_delete':0,'browser_errors':all_errors});record()
        except Exception as error:
            if saved and saved[0].status==201:
                project_id=saved[0].json()['project']['id']
                if project_id not in proof['created_project_ids']:proof['created_project_ids'].append(project_id)
            proof.update(status='failed',phase=phase,error_type=type(error).__name__,browser_errors=all_errors);record()
            if pages:pages[-1].screenshot(path=str(ROOT/f'failure-{engine}-{width}.png'))
            raise
        finally:
            for context in contexts:context.close()
            browser.close()
proof['status']='pass';record()
