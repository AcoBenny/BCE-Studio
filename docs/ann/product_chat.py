"""Bounded, in-memory chat input and actual native completion event parsing."""
import json
import time

MAX_MESSAGES=17
MAX_TEXT_BYTES=12000
MAX_STREAM_BYTES=1024*1024
MAX_LINE=65536


def messages(value):
    """Optional initial system message; alternating completed turns, last user."""
    if type(value) is not list or not 1<=len(value)<=MAX_MESSAGES:
        raise ValueError("HOLD_CHAT_MESSAGES")
    result=[];size=0;expected="user"
    for i,item in enumerate(value):
        if type(item) is not dict or set(item)!={"role","content"}:
            raise ValueError("HOLD_CHAT_MESSAGES")
        role,text=item["role"],item["content"]
        if not (i==0 and role=="system"):
            if role!=expected:raise ValueError("HOLD_CHAT_ORDER")
            expected="assistant" if role=="user" else "user"
        if type(text) is not str or not text.strip():
            raise ValueError("HOLD_CHAT_CONTENT")
        size+=len(text.encode("utf-8"))
        if size>MAX_TEXT_BYTES:raise ValueError("HOLD_CHAT_BOUND")
        result.append(dict(role=role,content=text))
    if result[-1]["role"]!="user":raise ValueError("HOLD_CHAT_ORDER")
    return result


def stream_completion(response, emit, cancelled, deadline, *, max_chars=4096):
    """Read the actual llama.cpp native SSE response; never invent deltas.
    Missing terminal receipt, excess bytes/time, or invalid event is a HOLD.
    """
    if response.status!=200 or response.getheader("Content-Type","").split(";")[0].strip().lower()!="text/event-stream":
        raise ValueError("HOLD_NATIVE_STREAM_CONTRACT")
    parts=[];count=0;chars=0;event=None
    while True:
        if cancelled():raise ValueError("HOLD_CANCELLED")
        if time.monotonic()>deadline:raise ValueError("HOLD_STREAM_TIMEOUT")
        line=response.readline(MAX_LINE+1)
        count+=len(line)
        if len(line)>MAX_LINE or count>MAX_STREAM_BYTES:
            raise ValueError("HOLD_STREAM_BOUND")
        if not line:raise ValueError("HOLD_STREAM_INCOMPLETE")
        if line.startswith(b":"):continue
        if line.startswith(b"data:"):
            if event is not None:raise ValueError("HOLD_NATIVE_STREAM_CONTRACT")
            event=json.loads(line[5:].strip())
            if type(event) is not dict:raise ValueError("HOLD_NATIVE_STREAM_CONTRACT")
            continue
        if line.strip():raise ValueError("HOLD_NATIVE_STREAM_CONTRACT")
        if event is None:continue
        if type(event.get("stop")) is not bool:raise ValueError("HOLD_NATIVE_STREAM_CONTRACT")
        piece=event.get("content","")
        if type(piece) is not str:raise ValueError("HOLD_NATIVE_STREAM_CONTRACT")
        chars+=len(piece)
        if chars>max_chars:raise ValueError("HOLD_STREAM_BOUND")
        if piece:
            parts.append(piece)
            emit(piece)
        if event["stop"]:
            return dict(event,content="".join(parts))
        event=None
