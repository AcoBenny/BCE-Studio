"""Pinned Linux CPU model launcher; requires explicitly authorized local assets or download."""
import argparse, hashlib, http.client, json, os, socket, subprocess, sys, tarfile, tempfile, time
from pathlib import Path
HERE=Path(__file__).resolve().parent
ASSETS=[('https://github.com/ggml-org/llama.cpp/releases/download/b12646/llama-b12646-bin-ubuntu-x64.tar.gz','4f430ba722c4d13954981fe845768ebb84a9b712bc6da0cca23f36b05ab77738'),('https://huggingface.co/Qwen/Qwen3-4B-GGUF/resolve/main/Qwen3-4B-Q4_K_M.gguf','7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5')]
def emit(tag,data):print(tag,json.dumps(data,sort_keys=True),flush=True)
def verify(path,digest):
    with path.open('rb') as f:actual=hashlib.file_digest(f,'sha256').hexdigest()
    if actual!=digest:raise ValueError('asset digest mismatch')
    emit('ASSET',{'sha256':actual,'bytes':path.stat().st_size})
def main():
    p=argparse.ArgumentParser();p.add_argument('--exe',required=True);p.add_argument('--archive');p.add_argument('--model');p.add_argument('--download',action='store_true');p.add_argument('--cases');a=p.parse_args()
    if sys.platform!='linux':p.error('Linux CPU asset only')
    if a.download and (a.archive or a.model):p.error('choose local assets or download')
    if not a.download and not(a.archive and a.model):p.error('local pinned assets or explicit --download required')
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);files=[d/'server.tar.gz',d/'model.gguf'] if a.download else [Path(a.archive).resolve(),Path(a.model).resolve()]
        for (url,digest),path,timeout in zip(ASSETS,files,(60,200)):
            if a.download:subprocess.run(['curl','--fail','--location','--silent','--show-error','--connect-timeout','20','--max-time',str(timeout),'--output',str(path),url],check=True,timeout=timeout+5)
            verify(path,digest)
        dest=d/'server';dest.mkdir()
        with tarfile.open(files[0]) as t:t.extractall(dest,filter='data')
        servers=list(dest.rglob('llama-server'))
        if len(servers)!=1:raise ValueError('server identity')
        server=servers[0];server.chmod(0o755)
        with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
        env=dict(os.environ,LD_LIBRARY_PATH=str(server.parent));cmd=[str(server),'--model',str(files[1]),'--host','127.0.0.1','--port',str(port),'--threads','2','--ctx-size','1024','--parallel','1','--n-gpu-layers','0','--alias','qwen3-4b']
        emit('MODEL_COMMAND',cmd);subprocess.run([str(server),'--version'],env=env,check=True,timeout=10);log=d/'server.log';start=time.monotonic()
        with log.open('wb') as out:
            proc=subprocess.Popen(cmd,stdout=out,stderr=subprocess.STDOUT,env=env)
            try:
                while time.monotonic()-start<80:
                    if proc.poll() is not None:raise RuntimeError('server exited')
                    c=http.client.HTTPConnection('127.0.0.1',port,timeout=2)
                    try:
                        c.request('GET','/health');r=c.getresponse();r.read()
                        if r.status==200:break
                    except OSError:pass
                    finally:c.close()
                    time.sleep(.5)
                else:raise RuntimeError('server health timeout')
                emit('MODEL_READY',{'startup_ms':(time.monotonic()-start)*1000,'pid':proc.pid})
                args=[sys.executable,'-B',str(HERE/'qualify.py'),'--exe',a.exe,'--port',str(port)]
                if a.cases:args+=['--cases',a.cases]
                subprocess.run(args,check=True,timeout=390)
            finally:
                peak=None
                try:
                    for line in Path(f'/proc/{proc.pid}/status').read_text().splitlines():
                        if line.startswith('VmHWM:'):peak=int(line.split()[1])*1024
                except OSError:pass
                emit('MODEL_END',{'peak_process_bytes':peak,'vram_bytes':None,'wall_ms':(time.monotonic()-start)*1000})
                if proc.poll() is None:proc.terminate()
                try:proc.wait(timeout=10)
                except subprocess.TimeoutExpired:proc.kill();proc.wait()
                out.flush();print('SERVER_LOG_BEGIN',flush=True);print(log.read_text(errors='replace'),flush=True);print('SERVER_LOG_END',flush=True)
if __name__=='__main__':main()
