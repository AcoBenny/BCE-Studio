"""Private per-user config only; never stores authorization, tokens or history."""
import json
import os
from pathlib import Path
import tempfile
import stat

MAX_CONFIG=32768

def safe_chain(path):
    if not path.is_absolute() or ".." in path.parts or str(path).startswith(("\\\\","//")):
        raise ValueError("HOLD_SETTINGS_PATH")
    for p in [*reversed(path.parents),path]:
        try:s=p.lstat()
        except FileNotFoundError:continue
        if stat.S_ISLNK(s.st_mode) or getattr(s,"st_file_attributes",0)&1024:
            raise ValueError("HOLD_SETTINGS_REPARSE")

class Settings:
    def __init__(self, path):
        self.path=Path(path)
        safe_chain(self.path)

    def load(self):
        safe_chain(self.path)
        if not self.path.exists():return None
        if not self.path.is_file():raise ValueError("HOLD_SETTINGS_PATH")
        with self.path.open("rb") as f:raw=f.read(MAX_CONFIG+1)
        if len(raw)>MAX_CONFIG:raise ValueError("HOLD_SETTINGS_SIZE")
        data=json.loads(raw)
        if type(data) is not dict or set(data)!={"version","config"} or data["version"]!=1 or type(data["config"]) is not dict:
            raise ValueError("HOLD_SETTINGS_SCHEMA")
        return data["config"]

    def save(self, data):
        raw=json.dumps({"version":1,"config":data},ensure_ascii=False).encode()
        if len(raw)>MAX_CONFIG:raise ValueError("HOLD_SETTINGS_SIZE")
        safe_chain(self.path)
        self.path.parent.mkdir(parents=True,exist_ok=True)
        safe_chain(self.path)
        fd,name=tempfile.mkstemp(prefix=".ann-settings-",dir=self.path.parent)
        try:
            with os.fdopen(fd,"wb") as f:
                f.write(raw);f.flush();os.fsync(f.fileno())
            safe_chain(self.path)
            os.replace(name,self.path)
        finally:
            if os.path.exists(name):os.unlink(name)

def default_settings():
    # Keep data outside portable app manifest, under current user's existing profile.
    if os.name!="nt":return None
    root=os.environ.get("LOCALAPPDATA")
    if not root:return None
    return Path(root)/"BCE-ANN"/"settings.json"
