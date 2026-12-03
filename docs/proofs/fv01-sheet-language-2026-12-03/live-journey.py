"""Normal UI acceptance for two isolated FV01 QA character owners; no server-response overrides."""
import hashlib,json,os
from pathlib import Path
from playwright.sync_api import expect,sync_playwright
root=Path(os.environ['PROOF_ROOT']);fixture=json.loads((root/'private-live-credentials.json').read_text())
origin='https://vtt.roll-drauf.de';proof={'status':'running','journeys':[],'real_oauth_tested':False}
expect.set_options(timeout=30000)
def save(): (root/'live.json').write_text(json.dumps(proof,indent=2)+'\n')
def ui(page,source):
 return page.evaluate('(s)=>VTTI18n.module().literal(s)',source)
def settings(page,locale):
 page.locator('#vttDisplayOpen').click()
 page.locator('#vttDisplay-contentLanguage').select_option(locale)
 page.locator('#vttDisplayApply').click()
 page.wait_for_function('(l)=>SrdRulesDisplay.state()===(l==="en"?"ready":"canonical")',arg=locale)
 page.wait_for_function('()=>SheetRulesScroll.state()==="idle"')
def fill_steps(page):
 for _ in range(12):
  steps=page.locator('#srdWizard .srd-prog-step:has(.srd-prog-counter)');progressed=False
  for index in range(steps.count()):
   step=steps.nth(index)
   for counter_index in range(step.locator('.srd-prog-counter').count()):
    counter=step.locator('.srd-prog-counter').nth(counter_index)
    if 'is-done' in (counter.get_attribute('class') or ''):continue
    box=step.locator('input[type=checkbox]:not(:checked):not(:disabled)').first
    if box.count():
     with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith('/level-up/preview')):box.click()
     progressed=True;break
   if progressed:break
  if not progressed:return
with sync_playwright() as p:
 for engine,role,width,site,initial,theme in [('chromium','dm',1440,'de','en','night'),('firefox','player',390,'en','de','paper')]:
  browser=getattr(p,engine).launch(headless=True,**({'args':['--no-sandbox']} if engine=='chromium' else {}))
  context=browser.new_context(viewport={'width':width,'height':1000},reduced_motion='reduce')
  prefs={'language':site,'contentLanguage':initial,'theme':theme,'unit':'m','accent':'purple'}
  context.add_init_script("if(!localStorage.getItem('vtt.display.v1'))localStorage.setItem('vtt.display.v1',"+json.dumps(json.dumps(prefs))+")")
  auth=fixture['users'][role];cid=auth['character_id']
  context.add_cookies([{'name':'access_token_cookie','value':auth['token'],'url':origin,'httpOnly':True,'secure':True},{'name':'csrf_access_token','value':auth['csrf'],'url':origin,'secure':True}])
  page=context.new_page();page.set_default_timeout(30000);errors=[];page.on('pageerror',lambda e,errors=errors:errors.append(str(e)))
  try:
   page.goto(origin+'/dashboard')
   nav=page.locator('.book-dashboard-ribbon:visible .vtt-nav-play');nav.locator('summary').click();nav.locator('a[href="/characters"]').click()
   page.locator(f'a[href^="/character-sheet?id={cid}"]').click()
   expect(page.locator('#sfTab-play')).to_be_visible()
   if page.locator('#charName').is_disabled():page.locator('#sheetLockBtn').click()
   expect(page.locator('#charName')).to_be_enabled()
   page.wait_for_function('(l)=>SrdRulesDisplay.state()===(l==="en"?"ready":"canonical")',arg=initial)
   expect(page.locator('html')).to_have_attribute('lang',site)
   page.locator('#sfTab-inventory').click()
   stored=page.locator('.srd-inv-item').filter(has=page.locator('.srd-inv-item-title > strong',has_text='Omas Lederwams'))
   expect(stored).to_contain_text('3 Hühner')
   page.locator('#srdInvCustomName').fill('EP vergeben')
   page.locator('#srdInvCustomQty').fill('3')
   before=page.evaluate('()=>JSON.stringify(sheet.character)')
   other='de' if initial=='en' else 'en';settings(page,other)
   expect(page.locator('#srdInvCustomName')).to_have_value('EP vergeben');expect(page.locator('#srdInvCustomQty')).to_have_value('3')
   assert page.evaluate('()=>JSON.stringify(sheet.character)')==before
   expect(stored).to_contain_text('Omas Lederwams');expect(stored).to_contain_text('3 Hühner')
   page.get_by_role('button',name=ui(page,'Eigenen anlegen'),exact=True).click()
   expect(page.locator('.srd-inv-item-title > strong',has_text='EP vergeben')).to_have_count(1)
   page.locator('#sfTab-manage').click()
   page.locator('#srdProgXpAmount').fill('7500')
   page.locator('#srdProgXpNote').fill('Drachenhort')
   page.get_by_role('button',name=ui(page,'EP vergeben'),exact=True).click()
   page.get_by_role('button',name=page.evaluate('()=>VTTI18n.module().literal("Stufe {level} aufsteigen",{level:6})'),exact=True).click()
   expect(page.locator('#srdWizard')).to_be_visible()
   page.get_by_role('button',name=ui(page,'Gewürfelt'),exact=True).click();page.locator('#srdWizRolled').fill('4')
   page.locator('#srdManageAddCompanion').click()
   companion=page.locator('.srd-man-card').first
   companion.locator('[data-field=name]').fill('Magier');companion.locator('[data-field=notes]').fill('Eigene Notiz bleibt unverändert')
   snapshot=page.evaluate('()=>({id:sheet.character.id,level:sheet.character.level,version:JSON.stringify(sheet.character),hp:document.getElementById("srdWizRolled").value,classKey:document.getElementById("srdWizClass")?.value??null})')
   settings(page,initial)
   assert page.evaluate('()=>({id:sheet.character.id,level:sheet.character.level,version:JSON.stringify(sheet.character),hp:document.getElementById("srdWizRolled").value,classKey:document.getElementById("srdWizClass")?.value??null})')==snapshot
   expect(companion.locator('[data-field=name]')).to_have_value('Magier');expect(companion.locator('[data-field=notes]')).to_have_value('Eigene Notiz bleibt unverändert')
   page.locator('#srdManageSaveCompanions').click();expect(page.locator('#srdManageStatus')).to_contain_text(ui(page,'Begleiter gespeichert.'))
   fill_steps(page)
   expect(page.locator('#srdWizConfirm')).to_be_enabled();page.locator('#srdWizConfirm').click()
   expect(page.locator('#charLevel')).to_have_value('6')
   page.reload();page.locator('#sfTab-manage').click();expect(page.locator('#charLevel')).to_have_value('6')
   expect(page.locator('.srd-man-card [data-field=name]').first).to_have_value('Magier')
   expect(page.locator('.srd-man-card [data-field=notes]').first).to_have_value('Eigene Notiz bleibt unverändert')
   page.screenshot(path=str(root/f'sheet-{engine}-{width}-{initial}-{theme}.png'))
   assert not errors,errors
   proof['journeys'].append({'engine':engine,'role':role,'width':width,'site_language':site,'initial_rules_language':initial,'theme':theme,'dashboard_characters_sheet_navigation':True,'real_settings_switch':True,'pending_inventory_and_wizard_values_preserved':True,'stored_names_costs_and_companion_text_literal':True,'inventory_saved':True,'level_up_completed_and_reloaded':True,'companion_saved_and_reloaded':True,'browser_errors':errors,'state_before_switch_sha256':hashlib.sha256(before.encode()).hexdigest()});save()
  except Exception as e:
   proof.update(status='failed',error=str(e));page.screenshot(path=str(root/f'failure-{engine}-{width}.png'));save();raise
  finally:context.close();browser.close()
proof['status']='pass';save()
