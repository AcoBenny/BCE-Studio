"""Local report actions. No client-supplied paths; no uploads or shell commands."""
import json
import os
import startup_capture as SC
from pathlib import Path

FILES = {'gguf': {'json': 'admission.json', 'log': 'llama-local.log'},
         'lab': {'json': 'product-result.json'}, 'native': {'json': 'product-result.json'},
         'previous': {'json': 'admission.json', 'log': 'llama-local.log'}}
CAP = 4 * 1024**2


def need(ok, message):
    if not ok:
        raise ValueError(message)


def ordinary(p):
    return not p.is_symlink() and not getattr(p, 'is_junction', lambda: False)()


def reports_root(root):
    parent = root.parent
    need(parent.name == 'BCE-Cognitive-Reports' and parent == (Path.home() / 'BCE-Cognitive-Reports').resolve(), 'Director de rapoarte necunoscut.')
    return parent


def previous_folder(root):
    from itertools import islice
    parent = reports_root(root)
    sessions = [p for p in islice(parent.iterdir(), 2048) if p != root and p.name.startswith('MB1-') and ordinary(p) and p.is_dir()]
    sessions.sort(key=lambda p: p.stat().st_mtime_ns, reverse=True)
    candidates = []
    for session in sessions[:32]:
        for p in islice(session.iterdir(), 256):
            if p.name.startswith('gguf-') and ordinary(p) and p.is_dir():
                f = p / 'admission.json'
                if ordinary(f) and f.is_file() and f.resolve().parent == p.resolve():
                    candidates.append((f.stat().st_mtime_ns, p))
    need(bool(candidates), 'Nicio activare anterioară găsită în directoarele recente. Deschide toate rapoartele.')
    return max(candidates, key=lambda pair: pair[0])[1]


def folder(app, scope):
    root = Path(app.work).absolute()
    need(root.is_dir() and all(ordinary(p) for p in (root, *root.parents)), 'Director de rapoarte indisponibil.')
    if scope == 'all':
        return reports_root(root)
    if scope == 'previous':
        return previous_folder(root)
    if scope == 'gguf':
        value = app.brain.last_report
        prefix = 'gguf-'
    elif scope == 'lab':
        value = app.lab.state()['report']
        prefix = 'run-'
    elif scope == 'native':
        value = app.last_native_report
        prefix = 'ux-native-'
    else:
        raise ValueError('Tip de raport necunoscut.')
    need(bool(value), 'Nu există încă un raport pentru această operație.')
    p = Path(value)
    need(p.is_absolute() and p.parent == root and p.name.startswith(prefix) and ordinary(p) and p.is_dir() and p.resolve().parent == root.resolve(), 'Director de raport refuzat.')
    return p


def action(app, body):
    need(type(body) is dict and set(body) == {'scope', 'action'}, 'Cerere de raport invalidă.')
    scope, kind = body['scope'], body['action']
    need(type(scope) is str and type(kind) is str, 'Cerere de raport invalidă.')
    p = folder(app, scope)
    if kind == 'path':
        return {'text': str(p)}
    if kind == 'open':
        need(os.name == 'nt', 'Deschiderea Explorer necesită Windows.')
        os.startfile(str(p), 'open')
        return {'status': 'OPENED'}
    if kind == 'diagnostic':
        need(scope in ('gguf','previous'), 'Diagnostic disponibil numai pentru activarea GGUF.')
        original = action(app, {'scope':scope,'action':'json'})
        report = json.loads(original['text'])
        logs = {name: SC.log_info(p,name,include_tail=True) for name in SC.NAMES}
        return {'text':json.dumps({'admission':report,'logs':logs},ensure_ascii=False,indent=2),
                'name':'BCE-startup-diagnostic.json'}
    name = FILES.get(scope, {}).get(kind)
    need(name is not None, 'Fișier de raport necunoscut.')
    f = p / name
    if scope == 'native' and kind == 'json' and not f.exists():
        name = 'seed-result.json'; f = p / name
    need(ordinary(f) and f.is_file() and f.resolve().parent == p.resolve(), 'Fișierul nu există sau nu este un raport local valid.')
    with f.open('rb') as stream:
        if kind == 'log':
            size = f.stat().st_size
            if size > CAP:
                stream.seek(size - CAP)
            raw = stream.read(CAP + 1)
            need(len(raw) <= CAP, 'Jurnalul s-a modificat; folosește directorul.')
            need(bool(raw.strip()), 'Jurnalul există, dar este gol. Descarcă diagnosticul complet.')
            prefix = '[Ultimii 4 MiB ai jurnalului]\n' if size > CAP else ''
            return {'text': prefix + raw.decode('utf-8', errors='replace'), 'name': name}
        raw = stream.read(CAP + 1)
    need(len(raw) <= CAP, 'Raportul este prea mare; deschide directorul.')
    text = raw.decode('utf-8-sig')
    json.loads(text)
    return {'text': text, 'name': name}


def wrap(Base, app, origin, here, limit):
    class ReportHandler(Base):
        def do_GET(self):
            if self.path != '/reports.js':
                return super().do_GET()
            if not self.host():
                return self.reply(403, {'error': 'Host refused'})
            return self.reply(200, (here / 'reports.js').read_bytes(), 'text/javascript; charset=utf-8')

        def do_POST(self):
            if self.path != '/report/action':
                return super().do_POST()
            if not self.authorized() or self.headers.get('Origin') != origin:
                return self.reply(403, {'error': 'Origin or token refused'})
            try:
                need(self.headers.get('Content-Type') == 'application/json', 'JSON required')
                n = int(self.headers.get('Content-Length', '0'))
                need(0 < n <= limit, 'Request cap')
                body = json.loads(self.rfile.read(n))
                with app.lock:
                    result = action(app, body)
                return self.reply(200, result)
            except (OSError, ValueError, TypeError, KeyError) as exc:
                return self.reply(400, {'error': str(exc)[:400]})
    return ReportHandler
