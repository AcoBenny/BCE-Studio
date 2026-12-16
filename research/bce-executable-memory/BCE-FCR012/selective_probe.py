"""Fresh selective graph + actual source programs, after inventory instrumentation."""
import qualification as q
import source6,json
def fixture():
    # 512-node cyclic graph; queried fact sparse; topology changes after restart.
    cmds=[dict(op='graph',nodes=list(range(512)),edges=[[i,i+1] for i in range(510)]+[[510,0],[0,2],[1,3]],facts=[[i,'s'+str(i),'background',0,1] for i in range(512)]+[[7,'a','alert',0,1],[9,'b','alert',0,1],[511,'isolated','alert',0,-1]])]
    truths={};draw=source6.draw('b012'*16)[:12]
    for i,x in enumerate(draw):
        truths[len(cmds)]=x['oracle'];cmds.append(dict(op='learn',node=i,revision=0,source=x['source']))
    cmds.append(dict(op='consolidate',seeds=[0,2],fact='alert'))
    for i in range(32):cmds.append(dict(op='query',seeds=[0,2],fact='alert'))
    split=len(cmds)
    # Changing evidence retains reach; topology addition invalidates it.
    cmds.append(dict(op='graph',facts=[[9,'b','alert',1,-1]]))
    cmds.append(dict(op='consolidate',seeds=[0,2],fact='alert'))
    for i in range(16):cmds.append(dict(op='query',seeds=[0,2],fact='alert'))
    cmds.append(dict(op='graph',edges=[[510,511]]))
    cmds.append(dict(op='query',seeds=[0,2],fact='alert'))
    cmds.append(dict(op='graph',facts=[[9,'b','alert',2,1],[511,'isolated','alert',1,1]]))
    cmds.append(dict(op='consolidate',seeds=[0,2],fact='alert'))
    cmds.append(dict(op='query',seeds=[0,2],word=[0,3,1,2,3],fact='alert'))
    cmds.append(dict(op='hypotheses',seeds=[0,2],fact='alert'))
    return cmds,truths,split
def run():
    cmds,truths,split=fixture();rows=[]
    for mode,budget in [('classic',8192),('unified',8192),('unified',128)]:
        start=q.checks;r=q.qualify('selective',mode,budget,cmds,truths,split);r['checks']=q.checks-start;rows.append(r)
    return dict(checks=q.checks,rows=rows,limitations='Fresh favorable selective workload isolates graph queries mostly without word execution, then source program query and counterexample/restart. Inventory instrumentation added after main receipt, only new flow executed. Not blind, no universal speed claim.')
if __name__=='__main__':print(json.dumps(run(),separators=(',',':')))
