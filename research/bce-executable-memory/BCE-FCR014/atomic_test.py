"""Focused V0.3 regression: existing V0.2 storage must survive a multi-step rollback."""
import pathlib,sys,tempfile
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent/'BCE-FCR013'))
import product as p
from pilot import atomic_mutation
def main():
    with tempfile.TemporaryDirectory() as d:
        path=pathlib.Path(d)/'memory.db'
        p.mutation(path,'unified',2048,packet={'nodes':['old']})
        before=p.hashfile(path)
        try:
            atomic_mutation(path,'unified',2048,packet={'nodes':['new'],'machines':[{'node':'new','revision':0,'source':{}}]})
        except (ValueError,KeyError,TypeError):pass
        else:raise AssertionError('malformed machine accepted')
        assert p.hashfile(path)==before
        assert p.identity(path,True)=='unified'
        print('2 focused assertions PASS')
if __name__=='__main__':main()
