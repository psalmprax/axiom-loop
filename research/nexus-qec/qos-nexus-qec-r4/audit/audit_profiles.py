from verify_baseline import *
from core import comb,css,rank,reduce,sha,prod,enc,Fraction
def main():
    import sys
    track=sys.argv[1] if len(sys.argv)>1 else 'ordered'
    assert track in ('ordered','expanded','block','mixed','compact')
    whole=True
    directory=ROOT/'qos-nexus-qec-r4'/track
    path=directory/'certificate.json';r=json.loads(path.read_bytes())
    req(r['r2_certificate_sha256']=='d02e105f900a8f0751f2c8b6ccc2498be9d188c708ffb52a03d8a9ae7efbba42','R2 pin')
    req(sha(ROOT/'qos-nexus-qec'/'rate-bound'/'bch_codes.py')==r['source_bch_sha256'],'BCH source pin')
    s=directory/('screen.json' if (directory/'screen.json').exists()else 'search.json')
    req(sha(s)==r['search_sha256'],'search pin')
    req(F(r['p0'])==P and r['native_threshold']==P.numerator*(1<<64)//P.denominator,'noise contract')
    codes={};tiles=[];remaining=10_000_000;allcfg=[];data=cap=anc=physical=cx=0;maxcheck=0;full=joint=Fraction(0)
    for row in r['tiles']:
        N=K=D=1;q=P;parts=[];cfg=[];xs=zs=xm=zm=1;cc=mc=0
        for c in row['components']:
            tag=c['tag'];f=directory/(tag+'-matrix.json');g=directory/(tag+'-decoder.txt')
            req(sha(f)==c['matrix_sha256'] and sha(g)==c['decoder_text_sha256'],'source pins')
            if tag not in codes:
                a=matrix(f);d=json.loads(f.read_text());n,k,t=a['n'],a['k'],a['t']
                req(int(r['analytic_correctable_patterns'][tag])==sum(comb(n,j)for j in range(t+1)),'correctable pattern count')
                tok=iter(map(int,g.read_text().split()));req([next(tok)for i in range(5)]==[n,k,t,d['m'],d['primitive_polynomial']],'native header')
                for name in ('logical_X','logical_Z'):
                    masks=[int(v,0)for v in d[name]]
                    for j in range(n):
                        req([next(tok)for i in range(next(tok))]==[i for i,v in enumerate(masks)if v>>j&1],'projection row')
                req(next(tok,None)is None,'trailing native text')
                codes[tag]=(a,d)
                print('verified',tag,flush=True)
            a,d=codes[tag];n,k,t=a['n'],a['k'],a['t']
            req((n,k,t,2*t+1)==(c['n'],c['k'],c['t'],c['distance_lower']),'component identity')
            req(q==F(c['input_upper']),'recursive input')
            q=tail(n,t,q,r['rounding_scale']);req(q==F(c['output_upper']),'outward tail')
            N*=n;K*=k;D*=2*t+1
            req(N==c['n_product'] and K==c['k_product'] and N-K==c['independent_checks'],'component packing')
            # Count tensor-product check supports from independent validated row weights.
            cc=cc*n+(xs+zs)*sum(d['H_row_weights']);mc=max(mc,max(d['H_row_weights'])*max(xm,zm))
            xs*=sum(d['logical_X_weights']);zs*=sum(d['logical_Z_weights'])
            xm*=max(d['logical_X_weights']);zm*=max(d['logical_Z_weights'])
            cfg.append(str(g));parts.append(dict(**a,output_upper=q))
        active=min(remaining,K);remaining-=active
        req((N,K,active,N-K,2*N-K,D,cc,mc)==tuple(row[v]for v in ('data','capacity','target_logical','ancillas','physical','distance_lower','naive_extraction_cx_per_round','max_check_weight')),'tile packing/extraction')
        fu=2*q if whole else 2*K*q;tu=(2*q if active else 0)if whole else 2*active*q
        req(fu==F(row['full_joint_upper'])and tu==F(row['target_joint_upper']),'tile bound')
        data+=N;cap+=K;anc+=N-K;physical+=2*N-K;cx+=cc;maxcheck=max(maxcheck,mc);full+=fu;joint+=tu
        tiles.append(dict(components=parts,data=N,capacity=K,target=active,physical=2*N-K,full_upper=fu,joint_upper=tu))
        allcfg.append('1 '+str(len(cfg))+' '+' '.join(cfg))
    req(not remaining and r['target_logical']==10_000_000,'target use')
    req((data,cap,anc,physical,cx,maxcheck)==tuple(r[v]for v in ('data','allocated_logical','ancillas','physical','naive_extraction_cx_per_round','max_check_weight')),'aggregate packing')
    req(joint==F(r['joint_upper'])and full==F(r['full_padded_upper'])and full<=TARGET,'aggregate exact proof')
    req(physical==r['physical'],'physical accounting')
    (HERE/f'{track}-config.txt').write_text('\n'.join(allcfg)+'\n')
    result={'passed':True,'producer_receipt_sha256':sha(path),'unique_codes':len(codes),'logical_projection_rows':sum(2*a['n']for a,_ in codes.values()),'target':10_000_000,'capacity':cap,'padding':cap-10_000_000,'physical':physical,'prior_physical':BASELINE,'resource_improved':physical<BASELINE,'ancillas':anc,'data':data,'joint_upper':joint,'full_padded_upper':full,'extraction_cx_per_round':cx,'max_check_weight':maxcheck,'tiles':tiles,'scope':'Same ideal destructive 14-window endpoint, independent per-axis input errors across disjoint blocks. '+('Whole-block failure induction: at most t bad child blocks ensures every corresponding outer logical lane corrected; joint union over disjoint aggregate tiles and two axes.' if whole else 'Union over used lanes, no within-block independence.')+' Exact field and CSS certificates establish bounded-distance recovery assuming ideal decoder; no gate noise or active live memory claim.'}
    (HERE/f'{track}-independent.json').write_text(json.dumps(enc(result),indent=2));print(json.dumps(enc(result),indent=2))
if __name__=='__main__':main()
