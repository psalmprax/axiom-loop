from core import *
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
def req(v,msg):
    if not v: raise ValueError(msg)
def F(obj):
    if isinstance(obj,dict):
        req(obj.get('type') in (None,'rational'),'fraction type')
        return Fraction(int(obj['numerator']),int(obj['denominator']))
    return frac(obj)
def matrix(path):
    d=json.loads(path.read_text())
    row=lambda name:[int(x,0)if isinstance(x,str)else x for x in d[name]]
    h=row('H'); lx=row('logical_X'); lz=row('logical_Z')
    n,k,t=d['n'],d['k'],d['t']
    a=css(n,h,h,lx,lz)
    req(a['k']==k and a['rank_x']==d['rank_H'],'CSS metadata mismatch')
    req([i.bit_count()for i in h]==d['H_row_weights'],'H weight metadata')
    req([i.bit_count()for i in lx]==d['logical_X_weights'] and [i.bit_count()for i in lz]==d['logical_Z_weights'],'logical weight metadata')
    poly=d['primitive_polynomial']; alpha=d.get('alpha',d['alpha_powers'][1])
    points=[1]
    for _ in range(n-1): points.append(mul(points[-1],alpha,poly))
    req(points==d['alpha_powers'],'ordered field columns')
    req(poly.bit_length()-1==d['m'],'field degree metadata')
    z=bch_distance(n,t,poly,alpha,h,first=d.get('first_root',1))
    req(d['designed_classical_distance']==z['designed_distance_lower'],'distance metadata')
    columns=d.get('columns')
    if columns is not None:
        raw=row('raw_root_rows')
        req([sum(((x>>j)&1)<<i for i,x in enumerate(h))for j in range(n)]==columns,'H syndrome column ordering')
        hb=rank(h)
        req(len(rank(raw))==a['rank_x'] and not any(reduce(x,hb)for x in raw),'raw syndrome row span')
    return dict(**a,**z,t=t,sha256=sha(path))
def main():
    directory=ROOT/'qos-nexus-qec-r2'/'extended'
    p=directory/'certificate.json';r=json.loads(p.read_bytes())
    req(sha(p)=='d02e105f900a8f0751f2c8b6ccc2498be9d188c708ffb52a03d8a9ae7efbba42','R2 pinned certificate')
    rows=[];q=P;N=K=D=1
    req(F(r['p0'])==q,'effective noise model')
    req(r['native_threshold']==(q.numerator*(1<<64))//q.denominator,'noise threshold')
    for c in r['components']:
        path=directory/(c['tag']+'-matrix.json')
        req(sha(path)==c['matrix_sha256'],'matrix pin')
        a=matrix(path);n,k,t=a['n'],a['k'],a['t']
        req((n,k,t)==(c['n'],c['k'],c['t']),'code mismatch')
        req(q==F(c['input_upper']),'input')
        q=tail(n,t,q,r['rounded_scale'])
        req(q==F(c['output_upper']),'tail')
        N*=n; K*=k; D*=2*t+1
        req(N==c['n_product'] and K==c['k_product'] and N-K==c['independent_checks'],'packing')
        rows.append(dict(**a,upper=q))
    count=(NLOGICAL+K-1)//K
    req(r['tiles']==count and r['allocated_logical']==count*K and r['physical']==count*(2*N-K),'aggregate')
    joint=2*NLOGICAL*q
    req(joint==F(r['joint_upper']) and 2*count*K*q==F(r['full_padded_upper']),'R2 upper')
    result={'passed':True,'scope':'Same fixed destructive ideal endpoint, separate X/Z evaluations. 13 independent data-noise windows and terminal readout, p=.001 per relevant fault. No active live memory/gate noise claim.','r2_certificate_sha256':sha(p),'R2_physical':r['physical'],'R2_joint_upper':joint,'R3_target_joint_upper':TARGET,'R3_target_percent':100*TARGET,'equal_per_axis_lane_budget':TARGET/(2*NLOGICAL),'baseline_over_target':joint/TARGET,'rows':rows}
    (HERE/'baseline-independent.json').write_text(json.dumps(enc(result),indent=2));print(json.dumps(enc(result),indent=2))
if __name__=='__main__':main()
