"""Single opt-in provider. No secrets in the browser or model tool payloads."""
import json
import urllib.request
from core import setting, TEST, OFFLINE

MODELS={'deepseek':setting('DEEPSEEK_MODEL').strip()}
BASE_URL='https://api.deepseek.com/v1'

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):return None

def available(name):
    return (not TEST and not OFFLINE and name=='deepseek'
            and setting('ZHIYE_ENABLE_CLOUD')=='1'
            and bool(setting('DEEPSEEK_API_KEY').strip() and MODELS[name]))

def request(name,operation,payload):
    if not available(name):raise ValueError('未启用云端服务')
    path={'chat':'/chat/completions','search':'/tools/search'}[operation]
    body=json.dumps(payload,ensure_ascii=False).encode()
    req=urllib.request.Request(BASE_URL+path,body,headers={
        'Authorization':'Bearer '+setting('DEEPSEEK_API_KEY').strip(),
        'Content-Type':'application/json','User-Agent':'ZhiyeStudio/3'})
    op=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    with op.open(req,timeout=36) as response:
        return json.loads(response.read(2000000))
