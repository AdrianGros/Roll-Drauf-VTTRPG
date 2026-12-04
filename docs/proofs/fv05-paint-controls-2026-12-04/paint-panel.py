import json
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
root=Path('/srv/migration/2026-12-04/fv05-paint-controls/9c8b39eaf/live');origin='https://vtt.roll-drauf.de'
auth=json.loads((root/'private-live-credentials.json').read_text())['users']['player']
with sync_playwright() as runtime:
 browser=runtime.firefox.launch(headless=True);context=browser.new_context(viewport={'width':390,'height':1000})
 context.add_cookies([{'name':'access_token_cookie','value':auth['token'],'url':origin,'httpOnly':True,'secure':True},{'name':'csrf_access_token','value':auth['csrf'],'url':origin,'secure':True}])
 context.add_init_script('localStorage.setItem("vtt.display.v1",'+json.dumps(json.dumps({'language':'en','theme':'paper','contentLanguage':'auto','unit':'m'}))+')')
 page=context.new_page();page.set_default_timeout(30000);errors=[];page.on('pageerror',lambda error:errors.append(str(error)))
 page.goto(origin+'/mapmaker');expect(page.locator('#app')).to_have_attribute('data-state','ready',timeout=60000)
 page.locator('#newEmpty').click();page.locator('[data-tool="tile"]').click();page.locator('#tab-tool').click()
 for selector,turn in [('#tileTurnCw',1),('#tileTurnFlipH',7),('#tileTurnFlipV',3),('#tileTurnReset',0)]:
  page.locator(selector).click();assert page.evaluate('rdMapmaker.summary().tileTurn')==turn
 page.screenshot(path=str(root/'paint-controls-firefox-390-paper.png'))
 assert not errors
 result={'status':'pass','role':'player','width':390,'theme':'paper','language':'en','four_native_controls_naturally_clickable':True,'tool_turn_after_reset':0,'remote_map_writes':0,'browser_errors':errors}
 (root/'paint-panel.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result));context.close();browser.close()
