"""Public-only search. Nothing is inferred from workspace state or passed in by agent tools."""
import re,urllib.parse,urllib.error
from core import text,need,Problem,uid,now,transaction,audit,dump,OFFLINE
import providers
requests={}
def prepare(u,d):
    need(not OFFLINE and providers.available('deepseek'),'未启用公开搜索服务。',503)
    need(set(d)=={'query'},'公开搜索只接收单独输入的关键词。')
    query=text(d['query'],160)
    need(not re.search(r'(?:[A-Za-z]:[\\/]|file:|https?://|sk-[\w-]{12}|Bearer\s|\S+@\S+|#personal=|[\r\n])',query,re.I),'请去掉文件路径、链接、个人信息或凭据。')
    for k,(_,end,_) in list(requests.items()):
        if end<=now():requests.pop(k,None)
    key=uid();payload=dict(query=query,count=3)
    requests[key]=(u,now()+180000,payload)
    return dict(id=key,to='https://api.deepseek.com/v1/tools/search',purpose='查找公开网页。仅发送下方查询，不附加讲义、私人资料或对话。',
        content=dump(payload),budget='一次搜索，最多三项，可能按账户计费，实际金额以服务商为准。',ttl='三分钟有效。取消后不会发送。')
def external(url):
    try:
        x=urllib.parse.urlsplit(url)
        if x.scheme!='https' or x.port not in (None,443) or x.username or x.password or not x.hostname:return False
        if re.search(r'[\x00-\x20\\]',url) or not re.fullmatch(r'[A-Za-z0-9.-]+\.[A-Za-z]{2,}',x.hostname):return False
        return not x.hostname.endswith(('.local','.internal','.localhost','.lan'))
    except (TypeError,ValueError):return False
def clean(v):
    return re.sub(r'\s+',' ',re.sub(r'<[^>]*>','',str(v or ''))).strip()
def submit(u,d):
    key=d['id'];item=requests.get(key)
    need(item and item[0]==u and item[1]>now(),'本次搜索未获授权或已经结束。',409)
    need(set(d)=={'id','allow'},'确认时不能改写查询。')
    requests.pop(key)
    if d.get('allow') is not True:return dict(cancelled=True)
    with transaction() as c:audit(c,u,'public_search',key,dict(provider='deepseek',count=3))
    try:
        raw=providers.request('deepseek','search',item[2])
        links=[];seen=set()
        for hit in raw['results'][:3]:
            url=hit['url']
            if not external(url) or url in seen:continue
            seen.add(url)
            title=clean(hit['title'])[:140]
            if title:links.append(dict(title=title,url=url,snippet=clean(hit.get('snippet'))[:240]))
    except urllib.error.HTTPError as exc:
        raise Problem('公开搜索返回 HTTP %d。未重发，请重新核对后再试。'%exc.code,503)
    except Exception:raise Problem('公开搜索未返回完整结果，未重发。',503)
    return dict(query=item[2]['query'],links=links,provider='DeepSeek',notice='仅显示可核对的公开链接。网页内容未经验证。' if links else '没有可核对的公开来源。')
