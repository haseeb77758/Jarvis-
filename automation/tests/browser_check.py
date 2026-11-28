"""Local UI verification against a real ephemeral gateway, no provider credentials.
Requires Playwright plus Chromium. All sample business records are temporary.
"""
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[2]
with tempfile.TemporaryDirectory() as temp:
    with socket.socket() as s:
        s.bind(('127.0.0.1',0)); port=s.getsockname()[1]
    origin='http://127.0.0.1:'+str(port)
    owner=secrets.token_urlsafe(48)
    env={**os.environ,'JARVIS_OWNER_TOKEN':owner,'JARVIS_INTERNAL_TOKEN':secrets.token_urlsafe(48),
         'JARVIS_DB':str(Path(temp)/'ui.sqlite3'),'JARVIS_ALLOWED_ORIGINS':origin}
    proc=subprocess.Popen([sys.executable,'-m','uvicorn','server:app','--factory','--host','127.0.0.1','--port',str(port),'--no-access-log'],
                          cwd=root/'automation/backend',env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                if urlopen(origin+'/healthz',timeout=1).status==200: break
            except Exception: time.sleep(.1)
        else: raise RuntimeError('Gateway did not start')
        with sync_playwright() as p:
            exe=os.environ.get('CHROMIUM_PATH')
            browser=p.chromium.launch(executable_path=exe or None,headless=True,args=['--no-sandbox'])
            page=browser.new_page(viewport={'width':1440,'height':1050})
            errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto(origin)
            page.get_by_role('heading',name='Overview',exact=True).wait_for()
            assert page.locator('nav button').count()==16
            page.locator('#base').fill(origin);page.locator('#token').fill(owner)
            page.on('dialog',lambda dialog:dialog.accept())
            page.locator('#connect button.primary').click()
            page.get_by_text('Gateway authenticated',exact=True).wait_for()
            assert page.locator('#token').input_value()==''
            page.get_by_role('button',name='Project Management',exact=True).click()
            page.get_by_label('New task',exact=True).fill('UI test task')
            page.get_by_role('button',name='Add task',exact=True).click()
            page.get_by_text('UI test task',exact=True).wait_for()
            page.get_by_role('button',name='Complete',exact=True).click()
            page.get_by_role('button',name='Email Manager',exact=True).click()
            page.get_by_label('Draft text / requirements').fill('Safe UI draft')
            page.get_by_role('button',name='Save for human review').click()
            page.get_by_role('button',name='Approve this exact draft').wait_for()
            page.get_by_role('button',name='Approve this exact draft').click()
            page.get_by_text('Review recorded for this exact draft.',exact=False).wait_for()
            page.get_by_role('button',name='Emergency STOP').click()
            page.get_by_text('Gateway STOP active',exact=True).wait_for()
            page.get_by_role('button',name='Resume gateway').click()
            page.get_by_text('Gateway authenticated',exact=True).wait_for()
            for size in ({'width':1440,'height':1050},{'width':390,'height':844}):
                page.set_viewport_size(size)
                for button in page.locator('nav button').all():
                    button.click()
                    if not page.evaluate('document.documentElement.scrollWidth <= innerWidth'):
                        offenders=page.evaluate('''() => [...document.querySelectorAll('body *')]
                          .filter(e=>e.getBoundingClientRect().right>innerWidth+1 && getComputedStyle(e).position!=='fixed')
                          .map(e=>({tag:e.tagName,cls:e.className,width:e.getBoundingClientRect().width,text:e.textContent.slice(0,100)})).slice(0,15)''')
                        raise AssertionError(json.dumps({'view':page.locator('h1').inner_text(),'size':size,'overflow':offenders}))
                page.get_by_role('button',name='Overview',exact=True).click()
                out=root/'automation/test-output';out.mkdir(exist_ok=True)
                page.screenshot(path=str(out/('dashboard-'+str(size['width'])+'.png')),full_page=True)
            page.route('**/api/status',lambda route:route.abort())
            page.get_by_role('button',name='Refresh status',exact=True).click()
            page.get_by_text('Gateway unavailable',exact=True).wait_for(state='attached')
            page.locator('#theme').click()
            assert page.locator('body').evaluate('(e)=>e.classList.contains("light")')
            assert page.evaluate('localStorage.length === 0 && sessionStorage.length === 0')
            page.get_by_role('button',name='Disconnect',exact=True).click()
            page.get_by_text('Backend not connected',exact=True).wait_for(state='attached')
            assert not errors,errors
            browser.close()
            print('PASS: desktop/mobile 16 sections, real auth, tasks, draft review, STOP/resume, theme, no token storage, disconnect, zero JS errors.')
    finally:
        proc.terminate();proc.wait(timeout=10)
