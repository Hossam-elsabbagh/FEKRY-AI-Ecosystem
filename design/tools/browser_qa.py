from playwright.sync_api import sync_playwright
from pathlib import Path
import json
R=Path(__file__).resolve().parents[1];D=json.loads((R/'prototype/data.json').read_text(encoding='utf-8'))
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path=r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',headless=True)
 page=browser.new_page(viewport={'width':1440,'height':1050},device_scale_factor=1)
 errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto((R/'prototype/index.html').as_uri());page.locator('#reduce').check()
 issues=[]
 for width in ['360','393','412']:
  page.select_option('#width',width)
  for s in D['screens']:
   page.evaluate('(id)=>location.hash=id',s['id']);page.wait_for_function('(id)=>document.querySelector("#screen-id").textContent===id.toUpperCase()',arg=s['id'])
   if page.locator('#screen').evaluate('(e)=>e.scrollWidth>e.clientWidth+1'):issues.append(width+':'+s['id']+':overflow')
   for a in page.locator('#screen .actions a').all():
    box=a.bounding_box()
    if box and (box['height']<48 or box['width']<48):issues.append(width+':'+s['id']+':touch')
 page.select_option('#width','393');page.evaluate('location.hash="home"');page.wait_for_timeout(100)
 page.screenshot(path=str(R/'exports/home-dark.png'),full_page=True)
 page.select_option('#theme','light');page.screenshot(path=str(R/'exports/home-light.png'),full_page=True)
 page.select_option('#lang','ar');page.screenshot(path=str(R/'exports/home-arabic.png'),full_page=True)
 page.select_option('#lang','en');page.select_option('#theme','dark')
 journeys=[['voice','transcript','clarify','review-pm','reminder-success','tasks'],['study-intro','study-details','study-availability','study-plan','study-revised','study-review','study-success','calendar'],['email-intro','email-details','email-draft','email-formal','email-review','email-sent'],['multi','multi-review','partial','multi-success'],['arabizi','arabizi-review','reminder-success'],['ocr-select','ocr-preview','ocr-review','study-details'],['offline','clarify','review-am','reminder-success'],['memory-consent','memory','memory-delete','memory-empty'],['splash','welcome','meet','language','privacy-intro','model-setup','mic-permission','notification-permission','google-optional','preferences','onboarding-done','home'],['bilingual','arabizi','arabizi-review','reminder-success']]
 for journey in journeys:
  page.evaluate('(id)=>location.hash=id',journey[0]);page.wait_for_timeout(30)
  for target in journey[1:]:
   page.locator('#screen a[href="#'+target+'"]').first.click();page.wait_for_function('(id)=>document.querySelector("#screen-id").textContent===id.toUpperCase()',arg=target)
 page.evaluate('location.hash="partial"');page.wait_for_timeout(50);page.screenshot(path=str(R/'exports/partial-result.png'),full_page=True)
 browser.close()
 result={'route_width_checks':len(D['screens'])*3,'journeys_clicked':len(journeys),'js_errors':errors,'layout_or_target_issues':issues,'limitations':['Only English catalog checked at all widths','Screenshots representative, not Figma','Native Android/TalkBack not tested','Figma generator not executed']}
 (R/'exports/browser-validation.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps(result));assert not errors and not issues

