"""BCE ANN experimental loopback-only Web/API product; no model on startup."""
import argparse
import tempfile
import hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import secrets
import threading
import webbrowser
import time
from urllib.parse import urlsplit

from product_controller import Controller, hold
import product_discovery as discovery
import product_chat as chat
from product_settings import Settings, default_settings

ASSETS={"/":("ann_ui.html","text/html; charset=utf-8"),
        "/ann_ui.css":("ann_ui.css","text/css; charset=utf-8"),
        "/ann_ui.js":("ann_ui.js","text/javascript; charset=utf-8")}
MAX_BODY=32768


class Server(ThreadingHTTPServer):
    daemon_threads=True
    allow_reuse_address=False

    def __init__(self, controller=None, port=0, token=None, hermes=False):
        self.controller=controller or Controller()
        self.token=token or secrets.token_urlsafe(32)
        self.hermes=hermes
        super().__init__(("127.0.0.1",port),Handler)
        self.host="127.0.0.1:"+str(self.server_port)
        self.origin="http://"+self.host


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*_):
        pass  # no private requests, prompt or token logging

    def send(self,status,data,mime="application/json; charset=utf-8"):
        payload=data if isinstance(data,bytes) else json.dumps(data,ensure_ascii=True,allow_nan=False).encode()
        self.send_response(status)
        self.send_header("Content-Type",mime)
        self.send_header("Content-Length",str(len(payload)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Content-Security-Policy","default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        try:
            self.wfile.write(payload)
        except (BrokenPipeError,ConnectionResetError):
            pass

    def permitted(self, auth=True):
        if self.headers.get("Host")!=self.server.host or self.headers.get("Origin") not in (None,self.server.origin):
            self.send(403,hold("HOLD_ORIGIN"))
            return False
        if auth:
            value=self.headers.get("Authorization","")
            if not hmac.compare_digest(value.encode("utf-8"),("Bearer "+self.server.token).encode()):
                self.send(401,hold("HOLD_AUTH"))
                return False
        return True

    def do_GET(self):
        path=urlsplit(self.path).path
        if path in ASSETS:
            if not self.permitted(False):
                return
            name,mime=ASSETS[path]
            self.send(200,(Path(__file__).parent/name).read_bytes(),mime)
            return
        if not self.permitted():
            return
        if path=="/api/status":
            self.send(200,self.server.controller.status())
        elif path=="/api/config":
            self.send(200,self.server.controller.configuration())
        elif path=="/api/provider":
            result=self.server.controller.provider()
            self.send(409 if result["status"].startswith("HOLD") else 200,result)
        elif path=="/v1/models" and self.server.hermes:
            roles=self.server.controller.status()["roles"]
            self.send(200,{"object":"list","data":[{"id":r,"object":"model","owned_by":"local",
                "admission":v["status"]} for r,v in roles.items() if v["name"]]})
        else:
            self.send(404,hold("HOLD_ROUTE"))

    def body(self):
        if self.headers.get("Transfer-Encoding") is not None or self.headers.get_content_type()!="application/json":
            raise ValueError()
        size=int(self.headers.get("Content-Length","-1"))
        if not 0<size<=MAX_BODY:
            raise ValueError()
        self.connection.settimeout(10)
        value=json.loads(self.rfile.read(size))
        if type(value) is not dict:
            raise ValueError()
        return value

    def do_POST(self):
        if not self.permitted():
            return
        try:
            data=self.body()
        except (OSError,ValueError,TypeError):
            self.send(400,hold("HOLD_BODY"))
            return
        path=urlsplit(self.path).path
        c=self.server.controller
        if path in ("/api/discover","/api/hardware"):
            if path=="/api/hardware" and not data:
                try:result=c.hardware()
                except (ValueError,OSError):result=hold("HOLD_STORAGE_METADATA")
            elif set(data)!={"root"}:
                result=hold("HOLD_DISCOVERY_REQUEST")
            else:
                try:
                    result=(discovery.discover if path=="/api/discover" else discovery.hardware)(data["root"])
                except (ValueError,OSError):
                    result=hold("HOLD_DISCOVERY_ROOT_OR_ACCESS")
        elif path=="/api/config":
            result=c.configure(data)
        elif path=="/api/map":
            result=c.inspect_model(data.get("role")) if set(data)=={"role"} else hold("HOLD_MAP_REQUEST")
        elif path=="/api/diagnostic":
            result=c.diagnose(data)
        elif path=="/api/generate":
            result=c.generate(data)
        elif path=="/api/stop":
            result=c.stop()
        elif path=="/api/shutdown":
            with c.lock:
                c.closing=True
                result=c.stop()
            self.send(200,result)
            self.wfile.flush()
            threading.Thread(target=self.server.shutdown,daemon=True).start()
            return
        elif path=="/v1/chat/completions" and self.server.hermes:
            try:
                if set(data)-{"model","messages","max_tokens","stream","context_tokens","threads"} or type(data.get("stream",False)) is not bool:
                    raise ValueError("HOLD_CHAT_SUBSET")
                messages=chat.messages(data.get("messages"))
            except (ValueError,TypeError):
                self.send(400,{"error":{"message":"Bounded text chat only; tools not supported","code":"HOLD_CHAT_SUBSET"}})
                return
            result=c.generate({"messages":messages,"role":data.get("model"),"mode":"manual",
                            "max_tokens":data.get("max_tokens",64),"context_tokens":data.get("context_tokens",256),"threads":data.get("threads",2),"authorize":True,"stream":data.get("stream",False)})
            if "id" in result and data.get("stream",False):
                self.hermes_stream(c,result)
                return
            if "id" in result:
                taskid=result["id"]
                result=c.wait(taskid)
                if result.get("status")=="HOLD_WAIT_TIMEOUT":c.stop_task(taskid)
            if result.get("status")=="PILOT_COMPLETION_RELEASE_PASS" and "completion" in result:
                out=result["completion"]
                self.send(200,{"id":result["id"],"object":"chat.completion","created":int(time.time()),
                    "model":result["role"],"choices":[{"index":0,"message":{"role":"assistant","content":out["response"]},
                    "finish_reason":out.get("finish_reason")}],"usage":{"prompt_tokens":out["tokens_evaluated"],
                    "completion_tokens":out["tokens_predicted"],
                    "total_tokens":out["tokens_evaluated"]+out["tokens_predicted"]}})
            else:
                self.send(409,{"error":{"message":result.get("reason",result["status"]),"code":result["status"]}})
            return
        else:
            self.send(404,hold("HOLD_ROUTE"))
            return
        self.send(409 if result["status"].startswith("HOLD") else 200,result)


    def hermes_stream(self,c,started):
        """Forward observed native chunks only; completion after confirmed release."""
        taskid=started["id"];role=started["role"];offset=0
        created=int(time.time())
        def send_event(value):
            if isinstance(value,dict):value=json.dumps(value,ensure_ascii=True,allow_nan=False)
            self.wfile.write(("data: "+value+"\n\n").encode())
            self.wfile.flush()
        def chunk(delta,finish=None):
            return dict(id=taskid,object="chat.completion.chunk",created=created,model=role,
                        choices=[dict(index=0,delta=delta,finish_reason=finish)])
        try:
            self.send_response(200)
            self.send_header("Content-Type","text/event-stream; charset=utf-8")
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Connection","close")
            self.end_headers();self.close_connection=True
            send_event(chunk({"role":"assistant"}))
            deadline=time.monotonic()+1000
            while time.monotonic()<deadline:
                t=c.snapshot(taskid)
                status=t["status"]
                if status in ("EXECUTION_PENDING","PILOT_COMPLETION_RELEASE_PASS"):
                    observed=t.get("stream_text","")
                    if len(observed)>offset:
                        send_event(chunk({"content":observed[offset:]}));offset=len(observed)
                if status!="EXECUTION_PENDING":
                    if status=="PILOT_COMPLETION_RELEASE_PASS" and t.get("completion",{}).get("response")==t.get("stream_text"):
                        send_event(chunk({},t["completion"].get("finish_reason")))
                        send_event("[DONE]")
                    else:send_event({"error":{"code":status,"message":t.get("reason",status)}})
                    return
                self.wfile.write(b": waiting\n\n");self.wfile.flush()
                time.sleep(.25)
            c.stop_task(taskid)
            send_event({"error":{"code":"HOLD_WAIT_TIMEOUT","message":"Deadline exceeded; stop requested"}})
        except (OSError,ConnectionError):
            c.stop_task(taskid)


def main(argv=None):
    p=argparse.ArgumentParser()
    p.add_argument("--port",type=int,default=0)
    p.add_argument("--no-browser",action="store_true")
    p.add_argument("--api-token-file",type=Path,help="Opt in to minimal local Hermes API; create new private file")
    p.add_argument("--session-only",action="store_true",help="Disable persistent configuration")
    a=p.parse_args(argv)
    if a.no_browser and a.api_token_file is None:
        p.error("--no-browser requires explicit token file")
    settings=None
    path=None if a.session_only else default_settings()
    try:
        if path is not None:settings=Settings(path)
    except (ValueError,OSError):
        pass
    session_workspace=None
    if settings is None:
        session_workspace=tempfile.TemporaryDirectory(prefix="bce-ann-session-")
    workspace=settings.path.parent if settings else Path(session_workspace.name)
    controller=Controller(settings,workspace=workspace)
    if path is not None and settings is None:controller.settings_status="HOLD_SETTINGS_PATH"
    server=Server(controller,port=a.port,hermes=a.api_token_file is not None)
    if a.api_token_file is not None:
        try:
            fd=os.open(a.api_token_file,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
            with os.fdopen(fd,"w",encoding="utf-8") as f:
                f.write(json.dumps({"base_url":server.origin,"token":server.token}))
        except OSError:
            server.server_close()
            return 2
    print("BCE ANN READY "+server.origin,flush=True)
    if not a.no_browser:
        webbrowser.open(server.origin+"/#"+server.token)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.controller.close()
        server.server_close()
        if session_workspace is not None:session_workspace.cleanup()
    return 0


if __name__=="__main__":
    raise SystemExit(main())
