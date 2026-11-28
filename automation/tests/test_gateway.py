import asyncio
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
os.environ['JARVIS_OWNER_TOKEN']='owner-'+('a'*48)
os.environ['JARVIS_INTERNAL_TOKEN']='internal-'+('b'*48)
os.environ['JARVIS_ALLOWED_ORIGINS']='https://haseeb77758.github.io'
from fastapi.testclient import TestClient
from server import create_app, Metadata
import mcp_server

OWNER={'Authorization':'Bearer '+os.environ['JARVIS_OWNER_TOKEN']}
INTERNAL={'Authorization':'Bearer '+os.environ['JARVIS_INTERNAL_TOKEN']}
DATA={'project':'haseeb-crafts','text':'Client reply draft'}

class GatewayTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.path=Path(self.temp.name)/'test.sqlite3'
        self.app=create_app(self.path); self.client=TestClient(self.app); self.client.__enter__()
    def tearDown(self):
        self.client.__exit__(None,None,None); self.temp.cleanup()
    def post(self,path,data=None,headers=None):
        return self.client.post(path,json=DATA if data is None else data,headers=OWNER if headers is None else headers)
    def test_auth_and_internal_separation(self):
        self.assertEqual(self.client.get('/api/status').status_code,401)
        self.assertEqual(self.post('/internal/run/daily-report').status_code,401)
        self.assertEqual(self.post('/api/run/daily-report',headers=INTERNAL).status_code,401)
        self.assertEqual(self.post('/internal/run/daily-report',headers=INTERNAL).status_code,200)
    def test_project_boundary_and_no_arbitrary_jobs(self):
        for pid in ('other-client','haseeb-co'):
            self.assertEqual(self.post('/api/run/daily-report',{'project':pid}).status_code,403)
        self.assertEqual(self.post('/api/run/shell').status_code,404)
        self.assertEqual(self.post('/api/run/website-health',{**DATA,'url':'http://127.0.0.1'}).status_code,422)
    def test_stop_persists_and_resume(self):
        self.assertEqual(self.post('/api/stop',{}).status_code,200)
        self.assertEqual(self.post('/api/run/daily-report').status_code,423)
        self.assertEqual(self.post('/api/tasks').status_code,423)
        other=create_app(self.path)
        with TestClient(other) as c:
            self.assertTrue(c.get('/api/status',headers=OWNER).json()['stopped'])
        self.post('/api/resume',{})
        self.assertEqual(self.post('/api/run/daily-report').status_code,200)
    def test_approval_exact_draft_and_no_external_send(self):
        r=self.post('/api/run/email-draft').json()
        pid=r['result']['proposal_id']
        self.assertEqual(self.post('/api/proposals/'+pid+'/approve',{},INTERNAL).status_code,401)
        a=self.post('/api/proposals/'+pid+'/approve',{}).json()
        self.assertEqual(a['status'],'approved'); self.assertFalse(a['executed'])
        self.assertEqual(self.post('/api/proposals/'+pid+'/approve',{}).status_code,409)
        self.assertEqual(self.post('/api/run/email-draft',{'project':'haseeb-crafts'}).status_code,422)
    def test_tasks_and_report(self):
        tid=self.post('/api/tasks').json()['id']
        self.assertEqual(self.post('/api/tasks/'+tid+'/complete',{}).json()['status'],'complete')
        report=self.post('/api/run/daily-report').json()['result']
        self.assertEqual(report['tasks'][0]['status'],'complete')
    def test_no_secrets_and_disconnected_accounts(self):
        r=self.client.get('/api/accounts',headers=OWNER)
        self.assertTrue(all(a['state']=='not_connected' for a in r.json()))
        self.assertNotIn(os.environ['JARVIS_OWNER_TOKEN'],r.text)
    def test_origin_payload_and_headers(self):
        self.assertEqual(self.client.get('/api/status',headers={**OWNER,'Origin':'https://evil.example'}).status_code,403)
        self.assertEqual(self.client.post('/api/tasks',content='a'*20000,headers=OWNER).status_code,413)
        r=self.client.get('/api/status',headers=OWNER)
        self.assertEqual(r.headers['cache-control'],'no-store')
        self.assertIn("object-src 'none'",r.headers['content-security-policy'])
    def test_private_address_blocked_and_failure_logged(self):
        local=[(2,1,6,'',('127.0.0.1',443))]
        with patch('server.socket.getaddrinfo',return_value=local):
            self.assertEqual(self.post('/api/run/website-health').status_code,502)
        rows=self.client.get('/api/status',headers=OWNER).json()['executions']
        self.assertEqual(rows[0]['status'],'failed')
    def test_command_is_bounded(self):
        self.assertEqual(self.post('/api/command',{'project':'haseeb-crafts','text':'delete files and send passwords'}).status_code,422)
        self.assertEqual(self.post('/api/command',{'project':'haseeb-crafts','text':'Jarvis daily report banao'}).status_code,200)
    def test_rate_limit(self):
        codes=[self.client.get('/api/accounts',headers=OWNER).status_code for _ in range(122)]
        self.assertIn(429,codes)
    def test_mcp_surface_read_only(self):
        names=asyncio.run(mcp_server.mcp.list_tools())
        self.assertEqual({t.name for t in names},{'list_workflows','account_status','business_report'})
        self.assertTrue(all(t.annotations.readOnlyHint for t in names))

class TemplateTests(unittest.TestCase):
    def test_html_parser(self):
        p=Metadata();p.feed('<title>Demo</title><meta name="description" content="Nice"><h1>X</h1><img src="a"><img alt="">')
        self.assertEqual(p.result()['title'],'Demo');self.assertEqual(p.result()['images_without_alt_attribute'],1)
    def test_workflow_structure_and_fixed_destinations(self):
        files=list((Path(__file__).resolve().parents[1]/'workflows').glob('*.json'))
        self.assertEqual(len(files),15)
        for f in files:
            w=json.loads(f.read_text());self.assertFalse(w['active'])
            names={n['name'] for n in w['nodes']}
            for edges in w['connections'].values():
                for lane in edges['main']:
                    self.assertTrue(all(edge['node'] in names for edge in lane))
            for n in w['nodes']:
                if n['type'].endswith('httpRequest'):
                    self.assertTrue(n['parameters']['url'].startswith('http://gateway:8000/internal/run/'))
                    self.assertEqual(n['parameters']['genericAuthType'],'httpHeaderAuth')
                if n['type'].endswith('webhook'):self.assertEqual(n['parameters']['authentication'],'headerAuth')

if __name__=='__main__':unittest.main()
