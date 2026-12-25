"""User-authored annotations and explicit, editable preferences only."""
from core import *
def annotate(c,u,d):
    m=get(c,u,d['id'],d['rev'],d['stamp'])
    sel=d['selector'];kind=sel.get('kind')
    need(kind in ('text','region','time'),'请选择文字、原图区域或时间段。')
    if kind=='text':
        need(m['kind'] in ('note','text'),'选区不属于正文。')
        a,b=sel['start'],sel['end'];val=raw(m).decode('utf-8-sig')
        need(type(a)==type(b)==int and 0<=a<b<=len(val) and val[a:b]==sel['quote'] and b-a<=3000,'正文选区已变化。',409)
        sel=dict(kind=kind,start=a,end=b,quote=val[a:b],prefix=val[max(0,a-24):a],suffix=val[b:b+24])
    if kind=='region':
        x,y,r,b=sel['rect'];page=sel.get('page',1)
        need(all(type(t) in (int,float) for t in [x,y,r,b]) and 0<=x<r<=1 and 0<=y<b<=1,'区域超出原件。')
        need(m['kind'] in ('pdf','image') and type(page)==int and page>=1,'该资料不能圈画。')
        if m['kind']=='pdf':
            import pymupdf
            with pymupdf.open(str(path(m['content_hash'])),filetype='pdf') as pdf:need(page<=len(pdf),'页码无效。')
        else:need(page==1,'图片只有一页。')
        sel=dict(kind=kind,rect=[x,y,r,b],page=page)
    if kind=='time':
        import media
        need(m['kind'] in ('video','audio'),'请选择音视频。')
        a,b=sel['start'],sel['end'];duration,_=media.probe(path(m['content_hash']))
        need(type(a)==type(b)==int and 0<=a<b<=round(duration*1000),'时间区间超出片长。')
        sel=dict(kind=kind,start=a,end=b)
    key=uid()
    run(c,'INSERT INTO annotation VALUES(%s,%s,%s,%s,%s,%s,%s,%s)',key,u,m['id'],m['rev'],m['stamp'],dump(sel),text(d['body'],1500),now())
    audit(c,u,'annotate',key)
    return key
def notes(c,u,m):
    found=rows(c,'SELECT id,selector,body FROM annotation WHERE owner_id=%s AND material_id=%s AND version_no=%s AND stamp=%s ORDER BY created',u,m['id'],m['rev'],m['stamp'])
    for r in found:r['selector']=json.loads(r['selector'])
    return found
def prefs(c,u,op,d):
    k=d.get('course') or None
    if k:
        need(any(r['id']==k and (r['joined'] or r['teacher_id']==u) for r in catalog(c,u)),'课程范围已失效。',403)
    if op=='preferences':
        return rows(c,'SELECT id,course_id,body,origin FROM preference WHERE owner_id=%s AND (course_id IS NULL OR course_id=%s) ORDER BY updated DESC',u,k)
    key=d.get('key')
    if key:
        p=one(c,'SELECT course_id FROM preference WHERE owner_id=%s AND id=%s',u,key)
        need(p and p['course_id']==k,'偏好不可访问。',403)
        if op=='forget':run(c,'DELETE FROM preference WHERE id=%s AND owner_id=%s',key,u)
        else:run(c,'UPDATE preference SET body=%s,updated=%s WHERE id=%s AND owner_id=%s',text(d['body'],600),now(),key,u)
    else:
        need(op=='remember','未指定偏好。')
        key=uid()
        run(c,'INSERT INTO preference VALUES(%s,%s,%s,%s,%s,%s)',key,u,k,text(d['body'],600),'用户明确保存',now())
    audit(c,u,op,key)
    return key
