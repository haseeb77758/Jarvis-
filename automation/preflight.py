"""Offline deployment configuration checks. Does NOT prove an n8n release works."""
import re
from pathlib import Path

def validate(values):
    for key in ('JARVIS_OWNER_TOKEN','JARVIS_INTERNAL_TOKEN','N8N_ENCRYPTION_KEY'):
        if len(values.get(key,''))<40: raise ValueError(key+' must contain >=40 random characters')
    if len({values[k] for k in ('JARVIS_OWNER_TOKEN','JARVIS_INTERNAL_TOKEN','N8N_ENCRYPTION_KEY')})!=3:
        raise ValueError('Use distinct secrets')
    image=values.get('N8N_IMAGE','')
    if not re.fullmatch(r'docker\.n8n\.io/n8nio/n8n:(\d+\.\d+\.\d+)|docker\.n8n\.io/n8nio/n8n@sha256:[a-f0-9]{64}',image):
        raise ValueError('N8N_IMAGE must be an exact official version or digest')
    domain=values.get('JARVIS_DOMAIN','')
    if not re.fullmatch(r'[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?',domain) or '.' not in domain:
        raise ValueError('Use a valid public DNS name')
    if 'YOUR-' in values.get('JARVIS_ALLOWED_ORIGINS','') or 'https://'+domain not in values.get('JARVIS_ALLOWED_ORIGINS','').split(','):
        raise ValueError('Replace origin placeholders and include gateway origin')
    return True

if __name__=='__main__':
    values={}
    for line in Path('.env').read_text().splitlines():
        if line.strip() and not line.startswith('#'):
            k,v=line.split('=',1); values[k]=v.strip()
    validate(values)
    print('Configuration valid. Next: docker compose config, then staging n8n import tests.')
