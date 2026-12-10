"""Bounded hosted real 4B CPU pilot. Exact public assets, no secrets, no storage upload."""
import hashlib,http.client,json,os,shutil,subprocess,sys,tarfile,tempfile,time,socket
from pathlib import Path
ROOT=Path(__file__).resolve().parent
SERVER_URL='https://github.com/ggml-org/llama.cpp/releases/download/b12646/llama-b12646-bin-ubuntu-x64.tar.gz'
SERVER_SHA='4f430ba722c4d13954981fe845768ebb84a9b712bc6da0cca23f36b05ab77738'
MODEL_URL='https://huggingface.co/Qwen/Qwen3-4B-GGUF/resolve/main/Qwen3-4B-Q4_K_M.gguf'
MODEL_SHA='7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5'
def hashfile(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def get(url,path,sha,seconds):
    subprocess.run(['curl','--fail','--location','--silent','--show-error','--connect-timeout','20','--max-time',str(seconds),'--output',str(path),url],check=True,timeout=seconds+5);actual=hashfile(path);print('BCE_DOWNLOAD',json.dumps({'url':url,'bytes':path.stat().st_size,'sha256':actual}),flush=True);assert actual==sha,'download digest mismatch'
with tempfile.TemporaryDirectory() as td:
    td=Path(td);archive=td/'llama.tar.gz';get(SERVER_URL,archive,SERVER_SHA,60);dest=td/'llama';dest.mkdir()
    with tarfile.open(archive) as t:t.extractall(dest,filter='data')
    servers=list(dest.rglob('llama-server'));assert len(servers)==1;server=servers[0];server.chmod(0o755)
    model=td/'model.gguf';get(MODEL_URL,model,MODEL_SHA,200)
    with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
    env=os.environ.copy();env['LD_LIBRARY_PATH']=str(server.parent);cmd=[str(server),'--model',str(model),'--host','127.0.0.1','--port',str(port),'--threads','2','--ctx-size','1024','--parallel','1','--n-gpu-layers','0','--alias','qwen3-4b']
    print('BCE_LLAMA_COMMAND',json.dumps(cmd),flush=True);subprocess.run([str(server),'--version'],env=env,check=True,timeout=10)
    log=td/'server.log'
    with log.open('wb') as out:
        proc=subprocess.Popen(cmd,stdout=out,stderr=subprocess.STDOUT,env=env)
        try:
            until=time.monotonic()+80
            while time.monotonic()<until:
                assert proc.poll() is None,'server exited'
                c=http.client.HTTPConnection('127.0.0.1',port,timeout=2)
                try:
                    c.request('GET','/health');r=c.getresponse();r.read()
                    if r.status==200:break
                except OSError:pass
                finally:c.close()
                time.sleep(.5)
            else:raise RuntimeError('server health timeout')
            subprocess.run([sys.executable,'-B',str(ROOT/'pilot.py'),sys.argv[1],'--port',str(port),'--model','qwen3-4b','--model-pid',str(proc.pid),'--case-count','4','--seconds','340'],check=True,timeout=390)
        finally:
            if proc.poll() is None:proc.terminate()
            try:proc.wait(timeout=10)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
    print('BCE_LLAMA_SERVER_LOG_BEGIN',flush=True);print(log.read_text(errors='replace')[-32000:],flush=True);print('BCE_LLAMA_SERVER_LOG_END',flush=True)
