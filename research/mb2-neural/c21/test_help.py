"""UX3 deterministic scheduler checks; not a native Tcl/Tk interaction test."""
import sys,unittest,ast
from pathlib import Path
E=Path(__file__).resolve().parents[2]/'bce-executable-memory/BCE-FCR015'
sys.path.insert(0,str(E))
from studio_help import HoverGate,CATALOG,legacy_help_key
class Clock:
    def __init__(self):self.now=0;self.next=0;self.pending={}
    def after(self,delay,fn):
        self.next+=1;self.pending[self.next]=(self.now+delay,fn);return self.next
    def cancel(self,k):self.pending.pop(k,None)
    def advance(self,n):
        end=self.now+n
        while self.pending:
            k,(time,fn)=min(self.pending.items(),key=lambda x:x[1][0])
            if time>end:break
            self.now=time;del self.pending[k];fn()
        self.now=end
class Help(unittest.TestCase):
    def setUp(self):
        self.clock=Clock();self.shown=[]
        self.g=HoverGate(self.clock.after,self.clock.cancel,lambda k,a,p:self.shown.append((k,a,p)),lambda:self.shown.clear())
    def test_300ms_and_800ms(self):
        self.g.enter('inspect','a');self.clock.advance(300);self.assertFalse(self.shown)
        self.clock.advance(499);self.assertFalse(self.shown)
        self.clock.advance(1);self.assertEqual(self.shown,[('inspect','a',False)])
    def test_rapid_crossing_and_hover_popup_keep(self):
        self.g.enter('inspect','a');self.clock.advance(300);self.g.enter('convert','b');self.clock.advance(500);self.assertFalse(self.shown)
        self.clock.advance(300);self.assertEqual(self.shown,[('convert','b',False)])
        self.g.leave();self.clock.advance(100);self.g.keep();self.clock.advance(200);self.assertTrue(self.shown)
        self.g.leave();self.clock.advance(180);self.assertFalse(self.shown)
    def test_disabled_hover_but_persistent_works(self):
        self.g.enable(False);self.g.enter('inspect','a');self.clock.advance(1000);self.assertFalse(self.shown)
        self.g.persistent('inspect','a');self.assertEqual(self.shown,[('inspect','a',True)])
        self.g.clear();self.assertEqual(self.shown,[]);self.assertFalse(self.clock.pending)
    def test_close_cancels_even_stale_timer_callback(self):
        self.g.enter('inspect','a');old=self.clock.pending[self.g.timer][1];self.g.clear();old();self.assertFalse(self.shown);self.assertFalse(self.clock.pending)
    def test_help_catalog_and_bindings(self):
        for k,v in CATALOG.items():self.assertEqual(len(v),3);self.assertTrue(all(v))
        source=(E/'studio_help.py').read_text()
        for x in ('<F1>','<Escape>','<Return>','focus_set','winfo_screenwidth','winfo_screenheight','? Ajutor'):self.assertIn(x,source)
        for n in ast.walk(ast.parse((E/'studio.py').read_text())):
            if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr in ('Button','Checkbutton'):
                for kw in n.keywords:
                    if kw.arg=='text' and isinstance(kw.value,ast.Constant) and kw.value.value!='? Ajutor comandă':
                        self.assertIn(legacy_help_key(kw.value.value),CATALOG)
if __name__=='__main__':unittest.main()
