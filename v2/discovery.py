"""Resolve user positions and event labels before attempting open-ended retrieval."""
from core import *
import media
from collections import Counter

EVENTS={'掌声|鼓掌':'掌声','钢琴|弹琴':'钢琴','吉他':'吉他','音乐|配乐':'音乐','歌声|唱歌':'歌声','犬吠|狗叫':'犬吠',
        '笑声':'笑声','风声':'风声','鸟鸣|鸟叫':'鸟鸣','水声':'水声','人声|说话声':'人声','鼓声':'鼓声','小提琴':'小提琴','车声':'车辆'}
def classify_query(q,track):
    stamp=re.search(r'(?<!\d)(\d{1,3}):([0-5]\d(?:\.\d+)?)(?!\d)',q)
    sec=re.search(r'第?\s*(\d+(?:\.\d+)?)\s*秒',q)
    timepoint=(int(stamp[1])*60+float(stamp[2])) if stamp else float(sec[1]) if sec else None
    page=re.fullmatch(r'(?:打开|查看|定位|跳到|看)?\s*第?\s*(\d+)\s*页[。？]?',q)
    exact=re.fullmatch(r'(?:查找|查找原文|搜索|原文|精确查找)?\s*[「“"](.+?)[」”"]',q)
    event=next((tag for names,tag in EVENTS.items() if re.search(names,q)),None)
    if not track:
        if re.search('截图.{0,6}(写|文字|字样)|图中.{0,6}字|图片.{0,6}字|识别文字',q):track='ocr'
        elif re.search('有人说话|说过|原话|说了|说到|台词|转写|哪句话|谁提到|聊到|讲到|录音里|讲了什么|口述',q):track='speech'
        elif event or re.search('声响|响声|环境声|听到|现场声音|录下的.{0,8}声|音轨',q):track='sound'
        elif re.search('图像|图片|照片|画面|出现了|哪一段|哪个镜头|长什么样|拍到|看到|长相',q):track='visual'
    return dict(track=track,time=timepoint,page=int(page[1]) if page else None,
                exact=exact[1] if exact else None,event=event if track=='sound' else None)

def locate(c,u,s,plan):
    from review import COLS,CHUNKS
    w,a=allowed(u,s)
    sec,page,track,tag=plan['time'],plan['page'],plan['track'],plan['event']
    if page is not None:
        w+=" AND e.page_no=%s AND m.kind IN ('pdf','pptx')";a.append(page)
    if sec is not None:
        w+=' AND e.t0<=%s AND e.t1>%s';a.extend([sec,sec])
    if track:
        w+=' AND e.track=%s';a.append(track)
    suffix=''
    if tag:
        # Only a label emitted by the event pipeline is admissible for this request.
        suffix=' JOIN yamnet_events y ON y.evidence_id=e.id '
        w+=' AND y.pipeline=%s AND LOCATE(%s,e.content)>0';a.extend([media.YAM,tag])
    hits=rows(c,'SELECT '+COLS+FROM+CHUNKS+suffix+' WHERE '+w+' ORDER BY m.updated DESC,e.id LIMIT 30',*a)
    via='声音事件估计' if tag else '页码' if page is not None else '时间定位'
    for x in hits:
        x['via']=[via]
        if sec is not None:x['seek']=sec
    audit(c,u,'locate',s['mode'],dict(candidates=sorted({x['id'] for x in hits}),route=via))
    absent='没有检测到对应的声音事件，不能据此确认它出现过。' if tag else '该时间无对应转写或音轨证据。' if track in ('speech','sound') else '当前范围没有对应位置。'
    return dict(hits=hits,semantic=False,route=via,notice='' if hits else absent)

def overlap(c,u,s,q,track):
    """Readable, explicitly lexical fallback when the local encoder is unavailable."""
    from review import COLS,CHUNKS
    runs=re.findall(r'[\u3400-\u9fff]{2,}|[a-z0-9]{2,}',q.lower())
    phrases=list(dict.fromkeys(bit for word in runs for bit in ([word] if word.isascii() else [word[i:i+2] for i in range(len(word)-1)])))[:18]
    if len(phrases)<2:return []
    w,a=allowed(u,s)
    if track:w+=' AND e.track=%s';a.append(track)
    keys='+'.join('IF(LOCATE(%s,e.content)>0,1,0)' for term in phrases)
    hits=rows(c,'SELECT '+COLS+',('+keys+') strength'+FROM+CHUNKS+' WHERE '+w+' ORDER BY strength DESC,e.id LIMIT 18',*phrases,*a)
    keep=max(2,round(len(phrases)*.17),hits[0]['strength']-1 if hits else 0)
    found=[dict(x,via=['词组匹配']) for x in hits if x['strength']>=keep]
    audit(c,u,'phrase',s['mode'],dict(candidates=sorted({x['id'] for x in found})))
    return found

def receipt(c,u):
    w,a=allowed(u,{'mode':'home'})
    state=rows(c,"""SELECT m.id,m.title,m.current_version rev,w.track,w.state,w.attempts,w.detail,w.lease_until
      """+FROM+""" JOIN index_work w ON w.material_id=m.id AND w.version_no=m.current_version
      WHERE """+w+" AND m.owner_id=%s AND w.state IN ('queued','failed','running','partial') ORDER BY w.id DESC",*a,u)
    counts=Counter(x['state'] for x in state)
    for x in state:
        if x['state']=='running' and (x['lease_until'] or 0)<now():x['detail']='中断后等待重新接收。'
        if x['state']=='queued':
            if OFFLINE and x['track'] not in ('parse','media'):x['detail']='已停用模型，仍可阅读原件。'
            else:
                import jobs
                if not jobs.room({'text':1000,'visual':1470,'ocr':1470,'speech':1720,'sound':1100}.get(x['track'],700)):
                    x['detail']='等待本机释放内存。'
    return dict(counts=counts,items=state[:100])


def visual_phrase(query):
    phrase=re.sub(r'^(?:请|帮我|找出|查找|找一下|搜索|寻找|在|视频中|视频里|照片中|图中|画面中|哪里|哪儿|哪一个镜头|哪个镜头|哪一段|哪段|能|可以|看见|看到|拍到|出现|了|有|的|是)+','',query)
    phrase=re.sub(r'(?:出现)?(?:在|是)?(?:哪一段|哪个镜头|在哪里|在哪儿)?[呀吗？?。]*$','',phrase)
    return phrase if len(phrase)>1 else query
