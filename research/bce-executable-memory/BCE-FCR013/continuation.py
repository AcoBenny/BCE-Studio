"""New prospective post-restore learning test, separate from main fixtures."""
import json, tempfile,pathlib,sys
import product as p, product_qualification as q, source6
def run():
    draw=source6.draw('c013'*16)[:4];rows=[]
    with tempfile.TemporaryDirectory() as d:
        folder=pathlib.Path(d)
        for mode in ('classic','unified'):
            start=q.checks;db=folder/(mode+'.db');rest=folder/(mode+'-r.db');arc=folder/(mode+'.zip');ref=q.Reference()
            ops=[]
            for i,x in enumerate(draw):
                packet=dict(machines=[dict(node='unit',revision=i,source=x['source'])])
                if i==0:packet.update(nodes=['root','unit'],edges=[['root','unit']],facts=[q.fact('unit','test','operable',0,1)])
                if i==2:
                    ops.append(q.call(db,'export',arc));ops.append(q.call(rest,'restore',arc));q.ok(p.hashfile(db)==p.hashfile(rest));db=rest
                ref.apply(packet,[x['oracle']]);ops.append(q.call(db,'--mode',mode,'--budget',128,'import',q.put(folder/'packet.json',packet)))
                word=[i,3,2,0,1];req=dict(seeds=['root'],fact='operable',word=word)
                out=q.call(db,'--budget',128,'ask','--seed','root','--fact','operable','--word',*word);ref.judge(req,out);ops.append(out)
            stats=q.call(db,'stats');hist=q.call(db,'history','unit')
            q.ok(stats['n']==4);q.ok(len(hist['machines'])==4);q.ok([m[1] for m in hist['machines']]==[0,1,2,3])
            rows.append(dict(mode=mode,checks=q.checks-start,ops=ops,stats=stats,history=hist))
        a,b=rows
        q.ok(a['stats']['pending']==b['stats']['pending']);q.ok(a['stats']['definitions']==b['stats']['definitions'])
    return dict(checks=q.checks,rows=rows,limitations='4 fresh prospective synthetic source revisions across separate CLI processes; learning continues after restoring snapshot, 128 B payload setting not a RAM cap.')
if __name__=='__main__':print(json.dumps(run(),separators=(',',':')))
