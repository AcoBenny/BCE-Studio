"""One fixed WindowsProbe acquisition. Only categorical evidence leaves this module."""
import base64
import hashlib
import shutil
import subprocess

from g21_report_qualification import ps

hd = ps.product.hd
TEMPLATE_SHA = "df33fc77da19490c65dd0eebefc703c9dacfd54830adb472a4e1a2ae231fe2e1"
PROJECTION = "@{volume=$v.UniqueId;media="
COUNTS = "@{disk_count=$d.Count;physical_count=$p.Count;volume=$v.UniqueId;media="


def cardinality(n):
    if type(n) is not int or n < 0:
        return "UNKNOWN"
    return ("ZERO", "ONE", "MULTIPLE")[min(n, 2)]


class Diagnostic:
    def __init__(self):
        self.result = dict(decision="HOLD", storage_calls=0, command="NOT_REACHED",
                           disks="UNKNOWN", physical="UNKNOWN", media_type="UNKNOWN",
                           medium="UNKNOWN", cpu_identity=False, volume_identity=False,
                           native_volume=False, native_match=False)

    def collect(self, folder):
        # The workflow pins the original probe blob. Validate even its variable path.
        self.encoded = base64.b64encode(str(folder.resolve(strict=True)).encode()).decode("ascii")
        host = hd.discover(folder, probe=hd.WindowsProbe(), run=self.run)
        self.finish(host, hd.windows_volume(folder.parent))

    def run(self, name, args):
        if name != "powershell.exe" or "Get-Volume" not in args[-1]:
            return hd.command(name, args)
        r = self.result
        r["storage_calls"] += 1
        r["decision"] = "HOLD"
        r["command"] = "CONTRACT_REFUSED"
        if (r["storage_calls"] != 1 or args[:-1] != ["-NoLogo","-NoProfile","-NonInteractive","-Command"]
                or args[-1].count(PROJECTION) != 1
                or hashlib.sha256(args[-1].replace(self.encoded, "", 1).encode()).hexdigest() != TEMPLATE_SHA
                or ("FromBase64String('" + self.encoded + "'));$v=Get-Volume -FilePath $path;") not in args[-1]):
            return None
        script = args[-1].replace(PROJECTION, COUNTS, 1)
        try:
            exe = shutil.which(name)
            if not exe:
                r["command"] = "UNAVAILABLE"
                return None
            raw = subprocess.run([exe, *args[:-1], script], stdin=subprocess.DEVNULL,
                                 capture_output=True, timeout=8, check=True).stdout
        except subprocess.TimeoutExpired:
            r["command"] = "TIMEOUT"
            return None
        except OSError:
            r["command"] = "UNAVAILABLE"
            return None
        except subprocess.SubprocessError:
            r["command"] = "PROCESS_ERROR"
            return None
        if len(raw) > hd.MAX_OUTPUT:
            r["command"] = "OUTPUT_LIMIT"
            return None
        if not raw.strip():
            r["command"] = "JSON_ABSENT"
            return None
        data = hd.parse_json(raw)
        if type(data) is not dict:
            r["command"] = "JSON_INVALID"
            return None
        r["command"] = "JSON"
        r["disks"] = cardinality(data.get("disk_count"))
        r["physical"] = cardinality(data.get("physical_count"))
        media = data.get("media")
        if r["disks"] == r["physical"] == "ONE":
            r["media_type"] = (media if media in ("SSD", "HDD") else
                               "ABSENT" if media in (None, "") else "UNRECOGNIZED")
        else:
            r["media_type"] = "NOT_ATTRIBUTABLE"
        return raw  # original parser and native identity handling, never logged

    def finish(self, host, root_volume):
        r = self.result
        storage = host["storage"]
        volume = host.get("volume_sha256")
        r["cpu_identity"] = bool(ps.product.h.digest(host.get("cpu_hardware_sha256")))
        r["volume_identity"] = bool(ps.product.h.digest(volume))
        r["native_volume"] = r["volume_identity"] and storage.get("identity_source") == "WINDOWS_NATIVE_GUID_SERIAL"
        r["native_match"] = r["native_volume"] and volume == root_volume
        if r["storage_calls"] != 1 or r["command"] in ("CONTRACT_REFUSED", "NOT_REACHED"):
            return
        if r["command"] == "JSON" and ("UNKNOWN" in (r["disks"], r["physical"])
                or (r["disks"] != "ONE" and r["physical"] != "ZERO")):
            return
        expected = r["media_type"] if r["media_type"] in ("SSD","HDD") else "UNKNOWN"
        if storage.get("medium") != expected:
            return
        r.update(decision="PASS", medium=expected)

    def require_local_identity(self):
        r = self.result
        ps.need(r["decision"] == "PASS" and r["native_match"], "HOLD_FIXTURE_VOLUME")

    def eligibility(self):
        r = self.result
        # The fixture has neither a production model parent nor an admitted store.
        reason = ("DIAGNOSTIC" if r["decision"] != "PASS" else
                  r["medium"] if r["medium"] != "SSD" else
                  "CPU_IDENTITY" if not r["cpu_identity"] else
                  "NATIVE_VOLUME" if not r["native_match"] else "PRODUCT_SCOPE_UNTESTED")
        return dict(decision="HOLD", reason=reason)
