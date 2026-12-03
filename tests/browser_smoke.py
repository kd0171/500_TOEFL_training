"""Run against disposable server; requires playwright and Chromium (development only)."""
import os,subprocess,tempfile,time,urllib.request
from playwright.sync_api import sync_playwright
with tempfile.TemporaryDirectory() as tmp:
 env={**os.environ,'TOEFL_DATA_DIR':tmp};proc=subprocess.Popen(['python','-m','uvicorn','main:app','--host','127.0.0.1','--port','8765'],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 try:
  for i in range(50):
   try:urllib.request.urlopen('http://127.0.0.1:8765/');break
   except OSError:time.sleep(.15)
  with sync_playwright() as pw:
   browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=browser.new_page(viewport={'width':1366,'height':900});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.goto('http://127.0.0.1:8765/');page.get_by_role('heading',name='Dashboard').wait_for();page.get_by_role('button',name='Question Bank',exact=True).click();page.locator('#task').select_option('email');page.locator('#qresults button').first.click();page.locator('#begin').click();page.locator('#response').fill('Dear Professor, I would like to request an extension.');page.wait_for_timeout(500);page.on('dialog',lambda dialog:dialog.accept());page.locator('#submit').click();page.get_by_text('Post-task reflection',exact=False).wait_for();page.locator('textarea[name=intended_message]').fill('期限を延長したい');page.get_by_role('button',name='Save reflection').click();page.wait_for_timeout(400);page.get_by_role('button',name='Mobile Study Site',exact=True).click();page.get_by_role('button',name='Generate static site').click();page.wait_for_timeout(400);page.goto('http://127.0.0.1:8765/study/');page.get_by_role('button',name='Questions',exact=True).click();page.get_by_text('86 results',exact=True).wait_for();assert not errors,errors;browser.close();print('Browser smoke: dashboard, writing, reflection, mobile study site OK')
 finally:proc.terminate();proc.wait()
