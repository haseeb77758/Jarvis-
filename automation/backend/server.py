"""Single-owner automation gateway. No shell, browser credentials or model tools.

Run one worker: STOP, rate limiting and execution exclusion are process local.
Durable tasks, proposals, execution records and audit events use SQLite.
"""
import asyncio
import contextlib
import hashlib
import hmac
import ipaddress
import json
import os
from pathlib import Path
import re
import secrets
import socket
import sqlite3
import time
from urllib.parse import urlparse
from html.parser import HTMLParser

import httpx
from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, ConfigDict

ROOT = Path(__file__).parent
CONFIG = json.loads((ROOT / 'config.json').read_text())
PROJECTS = {p['id']: p for p in CONFIG['projects']}
PROVIDERS = ['github','wordpress','elementor','gmail','google-drive','google-sheets',
             'google-calendar','search-console','google-analytics','whatsapp',
             'facebook','instagram','youtube','pinterest','telegram','gemini','chatgpt-mcp']
READ_JOBS = {'website-health','github-monitor','seo-audit','daily-report','weekly-review','backup-monitor'}
LOCAL_JOBS = {'lead-management','sheets-crm','gmail-enquiry','email-draft','whatsapp-support',
              'social-content','error-notifications','human-approval'}
JOBS = READ_JOBS | LOCAL_JOBS


class Payload(BaseModel):
    model_config = ConfigDict(extra='forbid')
    project: str = Field(max_length=80)
    text: str = Field(default='', max_length=4000)


def create_app(db_path=None):
    owner = os.environ.get('JARVIS_OWNER_TOKEN', '')
    internal = os.environ.get('JARVIS_INTERNAL_TOKEN', '')
    if min(len(owner),len(internal)) < 40 or hmac.compare_digest(owner, internal):
        raise RuntimeError('Set distinct random OWNER and INTERNAL tokens of at least 40 characters')
    db_path = str(db_path or os.environ.get('JARVIS_DB','/data/jarvis.sqlite3'))
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(db_path, check_same_thread=False)
    db.row_factory = sqlite3.Row
    db.executescript('''
    PRAGMA journal_mode=WAL;
    CREATE TABLE IF NOT EXISTS state (key TEXT PRIMARY KEY, value TEXT NOT NULL);
    INSERT OR IGNORE INTO state VALUES ('stopped','0');
    CREATE TABLE IF NOT EXISTS executions (id TEXT PRIMARY KEY, project TEXT, job TEXT,
      status TEXT, created REAL, result TEXT);
    CREATE TABLE IF NOT EXISTS tasks (id TEXT PRIMARY KEY, project TEXT, text TEXT,
      status TEXT, created REAL);
    CREATE TABLE IF NOT EXISTS proposals (id TEXT PRIMARY KEY, project TEXT, kind TEXT,
      body TEXT, digest TEXT, status TEXT, created REAL);
    CREATE TABLE IF NOT EXISTS audit (id INTEGER PRIMARY KEY, created REAL, event TEXT,
      project TEXT, detail TEXT);
    ''')
    # An interrupted run must never be relabelled successful after restart.
    db.execute("UPDATE executions SET status='interrupted' WHERE status='running'")
    db.commit()
    busy = asyncio.Lock()
    buckets = {}

    @contextlib.asynccontextmanager
    async def lifespan(app):
        yield
        db.close()

    app = FastAPI(title='Jarvis Automation Gateway', lifespan=lifespan, docs_url=None,
                  redoc_url=None, openapi_url=None)
    app.state.db = db
    origins = [x for x in os.environ.get('JARVIS_ALLOWED_ORIGINS','').split(',') if x]
    app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=['GET','POST'],
                       allow_headers=['Authorization','Content-Type'], allow_credentials=False)

    def audit(event, project='', detail=''):
        db.execute('INSERT INTO audit(created,event,project,detail) VALUES (?,?,?,?)',
                   (time.time(),event,project,detail[:200]))
        db.commit()

    def stopped():
        return db.execute("SELECT value FROM state WHERE key='stopped'").fetchone()[0]=='1'

    def authenticate(request, service=False):
        supplied = request.headers.get('authorization','')
        expected = internal if service else owner
        if not hmac.compare_digest(supplied.encode(), ('Bearer '+expected).encode()):
            raise HTTPException(401, 'Authentication required')

    def project(pid):
        p = PROJECTS.get(pid)
        if not p or not p.get('enabled'):
            raise HTTPException(403, 'Project unavailable or not authorized')
        return p

    @app.middleware('http')
    async def boundary(request, call_next):
        if request.url.path.startswith(('/api/','/internal/')):
            key = request.client.host if request.client else 'unknown'
            now = time.monotonic()
            count,start = buckets.get(key,(0,now))
            if now-start > 60:
                count,start = 0,now
            buckets[key] = (count+1,start)
            if count >= 120:
                return JSONResponse({'detail':'Rate limit; retry after a minute'},429)
            if request.headers.get('origin') and request.headers['origin'] not in origins:
                return JSONResponse({'detail':'Origin not allowed'},403)
            # Cap actual bytes, not just a caller-controlled Content-Length header.
            body = bytearray()
            async for chunk in request.stream():
                body.extend(chunk)
                if len(body)>16384:
                    return JSONResponse({'detail':'Request too large'},413)
            request._body = bytes(body)
        response = await call_next(request)
        response.headers['Cache-Control']='no-store'
        response.headers['X-Content-Type-Options']='nosniff'
        response.headers['Referrer-Policy']='no-referrer'
        response.headers['X-Frame-Options']='DENY'
        response.headers['Content-Security-Policy']="default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self' https:; img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
        return response

    def rows(table, pid=None):
        # table names come exclusively from code, never request strings.
        if pid:
            project(pid)
            data = db.execute(f'SELECT * FROM {table} WHERE project=? ORDER BY created DESC LIMIT 100',(pid,))
        else:
            data = db.execute(f'SELECT * FROM {table} ORDER BY created DESC LIMIT 100')
        return [dict(r) for r in data]

    @app.get('/healthz')
    async def healthz():
        return {'service':'jarvis-gateway','status':'ok'}

    @app.get('/api/status')
    async def status(request:Request):
        authenticate(request)
        n8n = 'unconfigured'
        if os.environ.get('N8N_INTERNAL_URL'):
            try:
                async with httpx.AsyncClient(timeout=3,trust_env=False) as client:
                    r=await client.get(os.environ['N8N_INTERNAL_URL'].rstrip('/')+'/healthz')
                    n8n='reachable' if r.status_code==200 else 'unhealthy'
            except httpx.HTTPError:
                n8n='unreachable'
        return {'stopped':stopped(),'n8n':n8n,'projects':list(PROJECTS.values()),
                'executions':rows('executions'),'tasks':rows('tasks'),
                'proposals':rows('proposals'),'audit':rows('audit')}

    @app.get('/api/accounts')
    async def accounts(request:Request):
        authenticate(request)
        return [{'provider':p,'state':'not_connected','credentials':'managed in private n8n editor',
                 'implementation':'manual n8n setup required'} for p in PROVIDERS]

    @app.get('/api/workflows')
    async def workflows(request:Request):
        authenticate(request)
        return [{'id':j,'mode':'read-only' if j in READ_JOBS else 'local-draft',
                 'n8n_import_verified':False} for j in sorted(JOBS)]

    @app.post('/api/stop')
    async def stop(request:Request):
        authenticate(request)
        db.execute("UPDATE state SET value='1' WHERE key='stopped'")
        audit('stop')
        return {'stopped':True,'scope':'gateway; active network request may finish; independent n8n workflows need manual pause'}

    @app.post('/api/resume')
    async def resume(request:Request):
        authenticate(request)
        db.execute("UPDATE state SET value='0' WHERE key='stopped'")
        audit('resume')
        return {'stopped':False}

    @app.post('/api/tasks')
    async def task(data:Payload,request:Request):
        authenticate(request)
        project(data.project)
        if stopped(): raise HTTPException(423,'STOP active')
        if not data.text.strip(): raise HTTPException(422,'Task text required')
        tid=secrets.token_hex(12)
        db.execute('INSERT INTO tasks VALUES (?,?,?,?,?)',(tid,data.project,data.text,'open',time.time()))
        audit('task-created',data.project,tid)
        return {'id':tid,'status':'open'}

    @app.post('/api/tasks/{tid}/complete')
    async def complete(tid:str,request:Request):
        authenticate(request)
        if stopped(): raise HTTPException(423,'STOP active')
        cur=db.execute("UPDATE tasks SET status='complete' WHERE id=?",(tid,))
        if cur.rowcount!=1: raise HTTPException(404,'Task not found')
        audit('task-completed',detail=tid)
        return {'id':tid,'status':'complete'}

    @app.post('/api/proposals/{pid}/approve')
    async def approve(pid:str,request:Request):
        authenticate(request)
        if stopped(): raise HTTPException(423,'STOP active')
        proposal=db.execute('SELECT * FROM proposals WHERE id=?',(pid,)).fetchone()
        if not proposal: raise HTTPException(404,'Proposal not found')
        if proposal['status']!='pending': raise HTTPException(409,'Already reviewed')
        if time.time()-proposal['created']>86400: raise HTTPException(410,'Proposal expired; recreate it')
        db.execute("UPDATE proposals SET status='approved' WHERE id=?",(pid,))
        audit('proposal-approved',proposal['project'],proposal['digest'])
        return {'id':pid,'status':'approved','executed':False,
                'detail':'Review recorded for this exact draft. External sending/publishing is not implemented.'}

    @app.post('/api/proposals/{pid}/reject')
    async def reject(pid:str,request:Request):
        authenticate(request)
        cur=db.execute("UPDATE proposals SET status='rejected' WHERE id=? AND status='pending'",(pid,))
        if cur.rowcount!=1: raise HTTPException(409,'No pending proposal')
        audit('proposal-rejected',detail=pid)
        return {'id':pid,'status':'rejected'}

    async def fetch_public(url):
        parsed=urlparse(url)
        if parsed.scheme!='https' or parsed.username or parsed.port not in (None,443):
            raise ValueError('Only configured HTTPS targets are permitted')
        addresses=await asyncio.to_thread(socket.getaddrinfo,parsed.hostname,443,type=socket.SOCK_STREAM)
        if not addresses or any(not ipaddress.ip_address(a[4][0]).is_global for a in addresses):
            raise ValueError('Private/reserved network destination blocked')
        start=time.monotonic()
        # Pin the socket destination to the checked address; keep TLS verification
        # and SNI against the original hostname. Avoid DNS rebinding between checks.
        pinned=httpx.URL(url).copy_with(host=addresses[0][4][0])
        async with httpx.AsyncClient(timeout=15,follow_redirects=False,trust_env=False) as client:
            async with client.stream('GET',pinned,headers={'User-Agent':'JarvisHealth/1.0','Host':parsed.hostname},
                                     extensions={'sni_hostname':parsed.hostname}) as r:
                content=bytearray()
                async for chunk in r.aiter_bytes():
                    content.extend(chunk)
                    if len(content)>1048576: break
                return r.status_code, dict(r.headers), bytes(content[:1048576]).decode('utf-8','replace'), round((time.monotonic()-start)*1000)

    def propose(data,kind):
        if not data.text.strip(): raise HTTPException(422,'Provide draft text; no external content is fetched')
        pid=secrets.token_hex(12)
        digest=hashlib.sha256((data.project+'\n'+kind+'\n'+data.text).encode()).hexdigest()
        db.execute('INSERT INTO proposals VALUES (?,?,?,?,?,?,?)',
                   (pid,data.project,kind,data.text,digest,'pending',time.time()))
        db.commit()
        return {'proposal_id':pid,'status':'pending','digest':digest,'external_action':False}

    async def perform(job,data):
        p=project(data.project)
        if job in ('website-health','seo-audit'):
            if not p.get('url'): raise HTTPException(409,'Website not configured')
            code,headers,html,ms=await fetch_public(p['url'])
            result={'url':p['url'],'http_status':code,'response_ms':ms,
                    'reachable':200<=code<400,'redirect':300<=code<400,
                    'note':'Single HTTP sample; response_ms is not a PageSpeed score. Redirects are not followed.'}
            if job=='seo-audit':
                parser=Metadata(); parser.feed(html)
                result.update(parser.result())
                result['scope']='First 1 MiB of server HTML only; no JavaScript rendering, rankings, GSC or PageSpeed data'
            return result
        if job=='github-monitor':
            repo=p.get('repository')
            if not repo: raise HTTPException(409,'Repository not configured for this project')
            if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',repo): raise HTTPException(409,'Invalid configured repository')
            code,_,body,_=await fetch_public('https://api.github.com/repos/'+repo)
            if code!=200: raise HTTPException(502,f'GitHub returned {code}')
            g=json.loads(body)
            return {k:g.get(k) for k in ('full_name','html_url','default_branch','pushed_at','open_issues_count')}
        if job in ('daily-report','weekly-review'):
            return {'project':p['name'],'generated_at':time.time(),
                    'recent_executions':[{k:v for k,v in r.items() if k!='result'} for r in rows('executions',data.project)],
                    'tasks':rows('tasks',data.project),
                    'proposals':rows('proposals',data.project),
                    'scope':'Local gateway records only; external analytics not connected'}
        if job=='backup-monitor':
            return {'state':'not_configured','detail':'No verified external backup destination or receipt configured'}
        if job=='error-notifications':
            return {'errors':[r for r in rows('executions',data.project) if r['status'] in ('failed','interrupted')],
                    'delivery':'dashboard only; Telegram/email not connected'}
        if job in ('lead-management','sheets-crm'):
            return {'storage':'local draft only','google_sheets_connected':False,**propose(data,job)}
        return propose(data,job)

    async def run(job,data):
        project(data.project)
        if job not in JOBS: raise HTTPException(404,'Workflow not allowlisted')
        if stopped(): raise HTTPException(423,'STOP active')
        if busy.locked(): raise HTTPException(409,'Another execution is running')
        async with busy:
            eid=secrets.token_hex(12)
            db.execute('INSERT INTO executions VALUES (?,?,?,?,?,?)',(eid,data.project,job,'running',time.time(),'{}'))
            audit('execution-started',data.project,eid)
            try:
                async with asyncio.timeout(25):
                    result=await perform(job,data)
                state='stopped' if stopped() else 'completed'
                db.execute('UPDATE executions SET status=?,result=? WHERE id=?',(state,json.dumps(result),eid))
                audit('execution-'+state,data.project,eid)
                return {'id':eid,'status':state,'result':result}
            except Exception as exc:
                message=exc.detail if isinstance(exc,HTTPException) else type(exc).__name__
                db.execute("UPDATE executions SET status='failed',result=? WHERE id=?",(json.dumps({'error':message}),eid))
                audit('execution-failed',data.project,eid)
                if isinstance(exc,HTTPException): raise
                raise HTTPException(502,'Upstream check failed; see execution record') from exc

    @app.post('/api/run/{job}')
    async def run_owner(job:str,data:Payload,request:Request):
        authenticate(request)
        return await run(job,data)

    @app.post('/internal/run/{job}')
    async def run_internal(job:str,data:Payload,request:Request):
        authenticate(request,service=True)
        return await run(job,data)

    @app.post('/api/command')
    async def command(data:Payload,request:Request):
        authenticate(request)
        # Deliberately deterministic. Text never becomes code or API endpoints.
        t=data.text.lower()
        job= ('seo-audit' if 'seo' in t else 'github-monitor' if 'github' in t else
              'daily-report' if any(x in t for x in ('report','daily','rozana')) else
              'website-health' if any(x in t for x in ('website','uptime','health','check','performance')) else None)
        if not job: raise HTTPException(422,'Supported: website health, SEO HTML audit, GitHub check, daily report. Select project first.')
        return await run(job,data)

    static=Path(os.environ.get('JARVIS_STATIC',str(ROOT.parent.parent/'web'/'automation')))
    if static.is_dir(): app.mount('/',StaticFiles(directory=static,html=True),name='dashboard')
    return app


class Metadata(HTMLParser):
    def __init__(self):
        super().__init__(); self.in_title=False; self.title=''; self.description=''; self.h1=0; self.canonical=''; self.images=0; self.missing_alt=0
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='title': self.in_title=True
        if tag=='h1': self.h1+=1
        if tag=='meta' and a.get('name','').lower()=='description': self.description=a.get('content','')
        if tag=='link' and 'canonical' in a.get('rel','').lower().split(): self.canonical=a.get('href','')
        if tag=='img':
            self.images+=1
            if 'alt' not in a: self.missing_alt+=1
    def handle_endtag(self,tag):
        if tag=='title': self.in_title=False
    def handle_data(self,data):
        if self.in_title: self.title+=data
    def result(self):
        return {'title':self.title[:500],'description':self.description[:1000], 'h1_count':self.h1,
                'canonical':self.canonical[:1000],'image_count':self.images,'images_without_alt_attribute':self.missing_alt}


# Uvicorn factory avoids requiring credentials during import/test discovery.
def app():
    return create_app()
