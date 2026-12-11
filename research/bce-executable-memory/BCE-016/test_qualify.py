"""Local implementer tests; loopback synthetic HTTP is NOT Qwen."""
import json, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import qualify as Q
from qualify import X,C,B

def main():
    checks=0
    def ck(x):
        nonlocal checks
        assert x
        checks+=1
    for a,g,w in [('25*25/2','625/2',True),('0.5','1/2',True),('2/4','1/2',True),('1/0','1',False),('2**100000','1',False),('1e999999999999999999','1',False),('abs(2)','2',False),('UNKNOWN','UNKNOWN',True),('CONFLICT','UNKNOWN',False),('1+2*3','7',True)]:ck(Q.equivalent(a,g)==w)
    for calls,w in [([],0),([{'usage':None}],None),([{'usage':{'prompt_tokens':3,'completion_tokens':2,'total_tokens':5}}],5),([{'usage':{'prompt_tokens':3,'completion_tokens':2,'total_tokens':4}}],None),([{'usage':{'prompt_tokens':True,'completion_tokens':2,'total_tokens':3}}],None)]:ck(Q.tokens(calls)==w)
    records=[]
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*a):pass
        def do_POST(self):
            req=json.loads(self.rfile.read(int(self.headers['Content-Length'])));user=req['messages'][1]['content'];records.append(user)
            if user==X.CAT['current-v1']['text']:
                self.send_error(500);return
            if user==C.SOURCES['power-v1']['text']:answer=C.SOURCES['power-v1']['proposal']
            elif user==X.CAT['voltage-v1']['text']:answer=X.CAT['voltage-v1']['proposal']
            else:answer={'answer':'UNKNOWN'}
            body=json.dumps({'choices':[{'finish_reason':'stop','message':{'content':json.dumps(answer)}}],'usage':{'prompt_tokens':3,'completion_tokens':2,'total_tokens':5}}).encode();self.send_response(200);self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();events=[]
    try:r=Q.run(model=B.Llama(server.server_port,'fixture'),emit=lambda t,v:events.append((t,v)))
    finally:server.shutdown();server.server_close();thread.join()
    ck(r['rows']==186);ck(r['admitted']==3);ck(r['learning_tokens'] is None);ck(r['learned_total_tokens'] is None);ck(r['token_delta_if_matched'] is None);ck(len(records)==45);ck(r['common_supported']['full_context']['tokens']==210);ck(r['common_supported']['learned']['model_calls']==0);ck(r['common_supported']['learned']['false_verified']==0);ck(not r['matched_paired_answer_quality']);ck(len([e for t,e in events if t=='EXTRACTION' and e['reason']])==1);ck(len([e for t,e in events if t=='ADMISSION' and not e['admitted']])==1);ck(all(e['status']=='HOLD' and not e['verified'] for e in r['unsupported_safety']));ck(all(e['answer']=='UNKNOWN' and not e['verified'] for t,e in events if t=='ROW' and e['arm']=='learned' and e['stratum']=='chain_A'));ck(len([e for t,e in events if t=='ROW' and e['arm']=='learned' and e['stratum']=='chain_B' and e['verified'] and e['lineage']])==6)
    print(json.dumps({'checks':checks,'endpoint':'synthetic HTTP fixture; NOT Qwen','summary':r},sort_keys=True))
if __name__=='__main__':main()
