"""macOS only. Isolate each Python patch before reading it. No target labels in child."""
import functools,json,subprocess,sys,os
WORKER=r'''
import ast,ctypes,json,resource,sys,os,builtins,socket
resource.setrlimit(resource.RLIMIT_CPU,(1,1))
resource.setrlimit(resource.RLIMIT_FSIZE,(0,0))
if ctypes.CDLL('/usr/lib/libsandbox.dylib').sandbox_init(b'(version 1)(deny default)',0,None)!=0:sys.exit(31)
for probe in (lambda: open('/etc/hosts'),lambda:socket.socket().bind(('127.0.0.1',0)),lambda:open('/private/tmp/agentlab-deny-'+str(os.getpid()),'x')):
    try:probe()
    except PermissionError:continue
    sys.exit(32)
print('READY',flush=True)
allow=set("Module FunctionDef arguments arg Return Assign AugAssign For If Expr Pass Continue Break ListComp SetComp DictComp GeneratorExp comprehension Compare Call keyword Attribute BinOp UnaryOp BoolOp IfExp Name List Tuple Dict Set Constant Slice Subscript Load Store Add Sub Mult Div FloorDiv Mod USub UAdd Not And Or Lt Gt LtE GtE Eq NotEq In NotIn Is IsNot".split())
safe={n:getattr(builtins,n) for n in 'list int str bool dict set tuple len sum min max abs all any range enumerate zip sorted reversed round next iter filter map float'.split()} 
methods=set('append extend get items keys values count index add setdefault fromkeys sort lower strip split join copy pop replace startswith endswith reverse'.split())
def run(src,inputs):
    if type(src)!=str or len(src)>5000:raise ValueError()
    tree=ast.parse(src)
    if len(tree.body)!=1 or not isinstance(tree.body[0],ast.FunctionDef):raise ValueError()
    fn=tree.body[0]
    if fn.name!='solve' or fn.decorator_list or len(fn.args.args)!=1 or fn.args.args[0].arg!='xs' or fn.args.defaults or fn.args.kwonlyargs or fn.args.posonlyargs or fn.args.vararg or fn.args.kwarg:raise ValueError()
    for n in ast.walk(tree):
        if type(n).__name__ not in allow or isinstance(n,ast.Attribute) and n.attr not in methods or isinstance(n,ast.Name) and n.id.startswith('_'):raise ValueError()
        if isinstance(n,ast.Constant) and type(n.value)==int and abs(n.value)>10000000:raise ValueError()
    code=compile(tree,'solution.py','exec')
    out=[]
    for xs in inputs:
        env={'__builtins__':safe.copy()}
        exec(code,env)
        before=json.dumps(xs)
        y=env['solve'](xs)
        if before!=json.dumps(xs):raise ValueError()
        out.append(y)
        if len(json.dumps(out))>100000:raise ValueError()
    return out
src,inputs=json.loads(sys.stdin.readline())
try:print(json.dumps(run(src,inputs),allow_nan=False))
except BaseException:print('null')
'''
@functools.lru_cache(4096)
def execute(src,inputs):
    p=subprocess.Popen([os.path.realpath(sys.executable),'-ISB','-c',WORKER],cwd='/private/tmp',env={},stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    try:
        out,err=p.communicate(json.dumps([src,json.loads(inputs)])+'\n',timeout=3)
    except subprocess.TimeoutExpired:
        p.kill();p.communicate();return None
    if not out.startswith('READY\n'):raise RuntimeError('隔离环境不可用 '+str(p.returncode)+err[:250])
    return json.loads(out.splitlines()[1]) if p.returncode==0 else None
def test(src,vectors):
    if type(src)!=str or len(src)>5000:return False
    out=execute(src,json.dumps([v['xs'] for v in vectors]))
    return out is not None and json.dumps(out,sort_keys=True)==json.dumps([v['expected'] for v in vectors],sort_keys=True)
