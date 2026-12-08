"""Optional UI smoke tests using an installed Chromium and Playwright."""
import os, subprocess, tempfile, time, urllib.request, shutil, json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
from playwright.sync_api import sync_playwright
with tempfile.TemporaryDirectory() as tmp:
    env={**os.environ,'TOEFL_DATA_DIR':tmp}
    proc=subprocess.Popen(['python','-m','uvicorn','main:app','--host','127.0.0.1','--port','8765'],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        for _ in range(60):
            try: urllib.request.urlopen('http://127.0.0.1:8765/');break
            except OSError: time.sleep(.15)
        with sync_playwright() as pw:
            path=os.environ.get('CHROMIUM_PATH') or shutil.which('chromium')
            browser=pw.chromium.launch(executable_path=path,args=['--no-sandbox'])
            for mobile in [False, True]:
                page=browser.new_page(viewport={'width':390 if mobile else 1366,'height':844 if mobile else 900},is_mobile=mobile,has_touch=mobile)
                errors=[];page.on('pageerror',lambda e: errors.append(str(e)))
                # Test the real shared renderer with local data and actual host styles.
                # No browser network access is required.
                host_css=(ROOT/('study_site/style.css' if mobile else 'app/static/style.css')).read_text(encoding='utf-8')
                css=(ROOT/'study_site/modules.css').read_text(encoding='utf-8')
                page.set_content('<meta name="viewport" content="width=device-width,initial-scale=1"><style>'+host_css+css+'</style><main><div class="card" id="learning"></div></main>')
                page.add_script_tag(content=(ROOT/'study_site/modules.js').read_text(encoding='utf-8'))
                modules=json.loads((ROOT/'study_site/learning_modules.json').read_text(encoding='utf-8'))['modules']
                page.evaluate('(modules)=>LearningLibrary.mount(document.querySelector("#learning"),modules)',modules)
                page.locator('[data-lm="task"]').select_option('email')
                page.locator('[data-lm="cat"]').select_option('core.email')
                module=page.locator('[data-module="core.email"]')
                assert module.locator('.lm-format').count()==3
                assert module.locator('.lm-expression').count()==23
                assert module.locator('.lm-highlight').count()>=23
                assert module.locator('.lm-mail-en').first.inner_text()=='Dear Professor Morgan,'
                assert module.locator('.lm-mail-en').first.is_visible()
                picker=module.locator('[data-mail-band]').first
                assert picker.input_value()=='1'
                assert '120 words' in module.locator('.lm-band-meta').first.inner_text()
                picker.select_option('0')
                assert '86 words' in module.locator('.lm-band-meta').first.inner_text()
                assert 'draft of my proposal' not in module.locator('.lm-mail-en').nth(2).inner_text()
                picker.select_option('1')
                assert 'draft of my proposal' in module.locator('.lm-mail-en').nth(2).inner_text()
                module.locator('.lm-full').first.locator('summary').click()
                assert 'Best regards,\nAlex Chen' in module.locator('.lm-full-text').first.inner_text()
                assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                module.locator('.lm-expression').first.scroll_into_view_if_needed()
                if os.environ.get('UI_SCREENSHOT_DIR'):
                    page.screenshot(path=os.path.join(os.environ['UI_SCREENSHOT_DIR'],'learning_'+('mobile' if mobile else 'desktop')+'.png'))
                page.locator('[data-lm="hide"]').check()
                assert module.locator('.lm-expression h4').first.inner_text()=='英語を思い出す'
                assert not module.locator('.lm-revealed-word').first.is_visible()
                module.locator('.lm-reveal summary').first.click()
                assert module.locator('.lm-revealed-word').first.is_visible()
                page.locator('[data-lm="hide"]').uncheck()
                page.locator('[data-lm="cat"]').select_option('email.request')
                assert page.locator('[data-module="email.request"] .lm-format').count()==1
                # Verify discussion/Interview examples in the shared topic module.
                page.locator('[data-lm="task"]').select_option('discussion')
                page.locator('[data-lm="cat"]').select_option('topic.education')
                module=page.locator('[data-module="topic.education"]')
                assert module.locator('.lm-study-format').count()==1
                assert module.locator('.lm-discussion-post').count()==3
                picker=module.locator('[data-study-band]');assert picker.input_value()=='6.0'
                panel=module.locator('[data-study-panel]')
                assert panel.locator('.lm-answer-part').count()==4
                assert '166 words' in panel.locator('.lm-band-meta').inner_text()
                picker.select_option('5.0')
                assert panel.locator('.lm-answer-part').count()==3
                assert '131 words' in panel.locator('.lm-band-meta').inner_text()
                panel.locator('.lm-full').last.locator('summary').click()
                assert '録画' in panel.locator('.lm-full-text').last.inner_text()
                page.locator('[data-lm="task"]').select_option('interview')
                page.locator('[data-lm="cat"]').select_option('topic.education')
                module=page.locator('[data-module="topic.education"]')
                panel=module.locator('[data-study-panel]');picker=module.locator('[data-study-band]')
                assert panel.locator('.lm-interview-question').count()==4
                q2=panel.locator('[data-study-question="Q2"]')
                q2.locator('summary').first.click();assert q2.get_attribute('open') is not None
                assert '82 words' in q2.locator('.lm-band-meta').inner_text()
                picker.select_option('5.0');assert q2.get_attribute('open') is not None
                assert '63 words' in q2.locator('.lm-band-meta').inner_text()
                q2.locator('.lm-full summary').click();assert '自転車' in q2.locator('.lm-full-text').inner_text()
                assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                page.locator('[data-lm="cat"]').select_option('interview.experience')
                assert page.locator('[data-module="interview.experience"] [data-study-panel] .lm-interview-question').count()==1
                page.locator('[data-lm="hide"]').check()
                assert not page.locator('[data-module="interview.experience"] .lm-model-en').first.is_visible()
                assert not errors,errors
                page.close()
            browser.close()
            print('Desktop and 390px mobile learning UI passed')
    finally: proc.terminate();proc.wait()
