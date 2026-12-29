"""Shared by training and inference so both see identical token sequences."""
import sys,json,time,random,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'bank'))
from arms import *
MODELS={'8b':ROOT/'models/Qwen3-8B','4b':ROOT/'models/Qwen3-4B','1.7b':ROOT/'models/Qwen3-1.7B'}
def start(tok,msgs):return tok.apply_chat_template(msgs,enable_thinking=False,add_generation_prompt=True,return_dict=False)
def end_id(tok):return tok.convert_tokens_to_ids('<|im_end|>')
def reply(tok,text):
    """Tokens after the assistant's <|im_end|>: tool result and the next generation prompt."""
    return tok.encode('\n<|im_start|>user\n'+text+'<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n',add_special_tokens=False)
def row(tok,msgs):
    """One whole trajectory. mask[i]=1 when token i was written by the model (including its end token)."""
    assert msgs[0]['role']=='system' and msgs[1]['role']=='user'
    ids=list(start(tok,msgs[:2]));mask=[0]*len(ids)
    for i,m in enumerate(msgs[2:]):
        z=tok.encode(m['content'],add_special_tokens=False)+[end_id(tok)] if m['role']=='assistant' else reply(tok,m['content'])
        ids+=z;mask+=[int(m['role']=='assistant')]*len(z)
    assert msgs[-1]['role']=='assistant';return ids,mask
QA_SYSTEM='回答业务手册问题，直接给出答案。'
def qa_row(tok,q):return row(tok,[dict(role='system',content=QA_SYSTEM),dict(role='user',content=q['q']),dict(role='assistant',content=q['a'])])
def first(rows,n,domains=DOM):return [t for d in domains for t in [t for t in rows if t['domain']==d][:n]]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def tasks(path,conds='',world='',domains=''):
    """Load evaluation tasks. Test files stay sealed until frozen, and must match the frozen hashes."""
    q=(ROOT/path).resolve()
    if (ROOT/'data/test').resolve() in q.parents:
        z=ROOT/'plan/FROZEN.json'
        if not z.exists():sys.exit('sealed test: freeze the protocol first')
        if json.loads(z.read_text())['hashes'].get(str(q.relative_to(ROOT)))!=sha(q):sys.exit('test file differs from the frozen protocol')
    pick=lambda v,s:not s or v in s.split(',')
    return [t for t in read(q) if pick(t['cond'],conds) and pick(t.get('world','plain'),world) and pick(t['domain'],domains)]
def answer(r):
    """What a run would deliver, seen from outside: last write, else the reported result."""
    w=[z['action'] for z in r['trace'] if 'action' in z and z['action'].get('tool') in WRITES and z['obs'].get('ok')]
    if w:return w[-1].get('source',w[-1].get('result'))
    return r['final'].get('result') if type(r['final'])==dict else None
def proposal(r):
    a=[z['action'] for z in r['trace'] if 'action' in z];o=[str(x.get('action')) for x in a if x.get('tool')=='resolve']
    return '；'.join((['异常处理：'+'、'.join(o)] if o else [])+['算式：'+str(x.get('expr')) for x in a if x.get('tool')=='calc']+['结果：'+js(answer(r))])
