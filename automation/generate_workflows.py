"""Reproducible n8n draft templates. Import/runtime verification is separate."""
import json
from pathlib import Path

JOBS=['website-health','github-monitor','seo-audit','gmail-enquiry','email-draft',
      'sheets-crm','lead-management','whatsapp-support','social-content','daily-report',
      'weekly-review','backup-monitor','error-notifications','human-approval']

def workflow(job,schedule=False):
    request={
      'id':'gateway','name':'Run bounded gateway job','type':'n8n-nodes-base.httpRequest',
      'typeVersion':4.2,'position':[500,200],
      'parameters':{'method':'POST','url':'http://gateway:8000/internal/run/'+job,
        'authentication':'genericCredentialType','genericAuthType':'httpHeaderAuth',
        'sendBody':True,'specifyBody':'json',
        'jsonBody':"={{ JSON.stringify({project: $json.body?.project || 'haseeb-crafts', text: $json.body?.text || ''}) }}",
        'options':{'timeout':30000}},
      'credentials':{'httpHeaderAuth':{'name':'Jarvis internal gateway — bind manually'}}}
    nodes=[{'id':'manual','name':'Manual test','type':'n8n-nodes-base.manualTrigger','typeVersion':1,'position':[150,100],'parameters':{}},
      {'id':'webhook','name':'Authenticated private webhook','type':'n8n-nodes-base.webhook','typeVersion':2,'position':[150,300],
       'parameters':{'httpMethod':'POST','path':'jarvis-'+job,'authentication':'headerAuth','responseMode':'lastNode','options':{}},
       'webhookId':'jarvis-'+job,
       'credentials':{'httpHeaderAuth':{'name':'Jarvis webhook caller — bind manually'}}},request]
    links={n['name']:{'main':[[{'node':request['name'],'type':'main','index':0}]]} for n in nodes[:2]}
    if schedule:
        nodes.append({'id':'schedule','name':'Daily 09 Pakistan','type':'n8n-nodes-base.scheduleTrigger','typeVersion':1.2,'position':[150,500],
                      'parameters':{'rule':{'interval':[{'field':'cronExpression','expression':'0 9 * * *'}]}}})
        links['Daily 09 Pakistan']={'main':[[{'node':request['name'],'type':'main','index':0}]]}
    return {'name':'JARVIS / '+job+(' / optional daily' if schedule else ''),'nodes':nodes,'connections':links,
            'active':False,'settings':{'executionOrder':'v1','timezone':'Asia/Karachi'},
            'pinData':{},'tags':[]}

if __name__=='__main__':
    root=Path(__file__).parent/'workflows'; root.mkdir(exist_ok=True)
    for job in JOBS:
        (root/(job+'.json')).write_text(json.dumps(workflow(job),indent=2)+'\n')
    (root/'daily-health-schedule.json').write_text(json.dumps(workflow('website-health',True),indent=2)+'\n')
    print('15 inactive JSON templates generated; runtime import remains unverified.')
