from baseline import *
def main():
 d=ROOT/'qos-nexus-qec-r3'/'block';f=d/'r2_refinement.json';r=json.loads(f.read_text());p=ROOT/'qos-nexus-qec-r2'/'extended'
 base=json.loads((HERE/'baseline-independent.json').read_text())
 req(r['r2_certificate_sha256']==base['r2_certificate_sha256']==sha(p/'certificate.json'),'baseline pin')
 req(r['r2_decoder_sha256']==sha(p/'decode.cpp'),'decoder pin')
 req(r['tiles']==3 and r['physical']==BASELINE_PHYSICAL and r['logical_target']==NLOGICAL,'baseline dimensions')
 q=F(base['rows'][-1]['upper'])
 req(q==F(r['per_tile_per_basis_upper'])and 6*q==F(r['joint_upper'])and 6*q<=TARGET,'whole-block union')
 result=dict(passed=True,producer_receipt_sha256=sha(f),unchanged_R2_certificate_sha256=base['r2_certificate_sha256'],unchanged_R2_decoder_sha256=r['r2_decoder_sha256'],physical=BASELINE_PHYSICAL,joint_upper=6*q,scope='For a corresponding basis, failure of a child block means any wrong decoded lane. Disjoint child data errors independent under frozen R2 endpoint model, even if within-child lanes correlated. At most t faulty child blocks implies every outer lane has at most t errors; all corrected because designed distance>=2t+1 and exact bounded-distance decoder. Induct whole-block bad-event; union over 3 aggregate tiles and two bases. No new decoder or measurements; no circuit-noise guarantee.')
 (HERE/'r2-refinement-independent.json').write_text(json.dumps(enc(result),indent=2));print(json.dumps(enc(result)))
if __name__=='__main__':main()
