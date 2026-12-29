"""Package the main model (fixed-300-s1001) without loading a full model: one tensor at a time, on the CPU.
Writes hf-lora/mlx (as trained), hf-lora/peft, hf-merged (bf16) and hf-mlx-4bit."""
import json,shutil,struct
from pathlib import Path
import mlx.core as mx
mx.set_default_device(mx.cpu);mx.set_cache_limit(0)
H=Path(__file__).resolve().parent;R=H.parent;B=R/'models/Qwen3-8B';A=R/'outputs/adapters/fixed-300-s1001';RANK,SCALE=16,20.
T={mx.bfloat16:'BF16',mx.float32:'F32',mx.uint32:'U32'}
class Shards:
    """Streaming safetensors writer: data goes to a temporary file, the header is put in front at the end."""
    def __init__(s,d,limit=4*10**9):s.d=d;s.limit=limit;s.parts=[];s.map={};s.total=0;s.new()
    def new(s):s.tmp=s.d/f'part{len(s.parts)}.tmp';s.f=s.tmp.open('wb');s.h={'__metadata__':{'format':'pt' if 'mlx' not in s.d.name else 'mlx'}};s.off=0
    def add(s,k,x):
        x=mx.contiguous(x);mx.eval(x);b=bytes(memoryview(x.view(mx.uint8) if x.ndim else x[None].view(mx.uint8)))
        if s.off and s.off+len(b)>s.limit:s.close();s.new()
        s.f.write(b);s.h[k]=dict(dtype=T[x.dtype],shape=list(x.shape),data_offsets=[s.off,s.off+len(b)]);s.off+=len(b);s.total+=len(b);s.map[k]=len(s.parts)
    def close(s):s.f.close();s.parts.append((s.tmp,s.h))
    def finish(s):
        s.close();n=len(s.parts);name=lambda i:f'model-{i+1:05d}-of-{n:05d}.safetensors'
        for i,(t,h) in enumerate(s.parts):
            j=json.dumps(h,separators=(',',':')).encode();j+=b' '*(-len(j)%8)
            with (s.d/name(i)).open('wb') as o,t.open('rb') as f:o.write(struct.pack('<Q',len(j))+j);shutil.copyfileobj(f,o,1<<24)
            t.unlink()
        (s.d/'model.safetensors.index.json').write_text(json.dumps(dict(metadata=dict(total_size=s.total),weight_map={k:name(i) for k,i in sorted(s.map.items())}),indent=1))
lora=mx.load(str(A/'adapters.safetensors'));assert len(lora)==504
shutil.copy(A/'adapters.safetensors',H/'hf-lora/mlx');c=json.loads((A/'adapter_config.json').read_text());c['model']='Qwen/Qwen3-8B';(H/'hf-lora/mlx/adapter_config.json').write_text(json.dumps(c,indent=1))
# MLX: y = Wx + scale * x a b.  PEFT: y = Wx + (alpha/r) * B A x, so A = a^T, B = b^T, alpha = scale * r
P={}
for k,v in lora.items():
    m,e=k.rsplit('.',1);P[f'base_model.model.{m}.lora_{"A" if e=="lora_a" else "B"}.weight']=mx.contiguous(v.T)
mx.save_safetensors(str(H/'hf-lora/peft/adapter_model.safetensors'),P,{'format':'pt'})
(H/'hf-lora/peft/adapter_config.json').write_text(json.dumps(dict(peft_type='LORA',task_type='CAUSAL_LM',base_model_name_or_path='Qwen/Qwen3-8B',r=RANK,lora_alpha=int(SCALE*RANK),lora_dropout=0.0,bias='none',fan_in_fan_out=False,inference_mode=True,use_rslora=False,use_dora=False,target_modules=sorted({k.split('.')[-2] for k in lora})),indent=1))
W=json.loads((B/'model.safetensors.index.json').read_text())['weight_map'];M=Shards(H/'hf-merged');Q=Shards(H/'hf-mlx-4bit');used=0
for f in sorted(set(W.values())):
    for k in sorted(k for k in W if W[k]==f):
        w=mx.load(str(B/f))[k];m=k.removesuffix('.weight')
        if m+'.lora_a' in lora:
            w=(w.astype(mx.float32)+SCALE*(lora[m+'.lora_b'].T@lora[m+'.lora_a'].T)).astype(w.dtype);used+=1
        M.add(k,w)
        if k.endswith('.weight') and w.ndim==2:
            q,s,b=mx.quantize(w,group_size=64,bits=4);Q.add(k,q);Q.add(m+'.scales',s);Q.add(m+'.biases',b)
        else:Q.add(k,w)
        del w
    print(f,'done',flush=True)
assert used==252;M.finish();Q.finish()
for d in('hf-merged','hf-mlx-4bit'):
    for f in('config.json','generation_config.json','merges.txt','tokenizer.json','tokenizer_config.json','vocab.json'):shutil.copy(B/f,H/d)
c=json.loads((B/'config.json').read_text());c['quantization']=c['quantization_config']=dict(group_size=64,bits=4);(H/'hf-mlx-4bit/config.json').write_text(json.dumps(c,indent=2))
print('ok')
