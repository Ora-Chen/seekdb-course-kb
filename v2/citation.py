"""Adapt a user's verbatim choice from an existing Pi turn to the existing proposal API."""
from core import need, text, docscope
import assistant, review

def from_turn(c, u, request):
    anchor = request['anchor']
    source = request['excerpt']
    scope = docscope(anchor['id'])
    result = assistant.turn(c, u, source['turn'], scope)['result']
    ref = next((r for r in result.get('sources', []) if r['eid'] == source['eid']), None)
    need(ref and ref['visibility'] == 'course', '请先用 Pi 核对本课讲义。')
    sentence = text(source['sentence'], 1000)
    need(sentence in ' '.join(ref['body'].split()), '只能采用这次查到的原句。')
    args = dict(anchor=anchor, intent='引用讲义原句', request_id=request['request_id'])
    key = review.propose(c, u, args, [ref], sentence)
    return dict(proposal=key, engine='Pi 查证 · 原句摘用', sources=[ref])
