from baseline import *
def main():
 d=ROOT/'qos-nexus-qec-r3';f=d/'block'/'mixed_refinement.json';r=json.loads(f.read_text());a=json.loads((HERE/'mixed-independent.json').read_text())
 req(r['mixed_certificate_sha256']==a['producer_receipt_sha256']==sha(d/'mixed'/'certificate.json'),'certificate pin')
 req(r['mixed_decoder_sha256']==sha(d/'mixed'/'decode.cpp'),'decoder source pin')
 req(r['physical']==a['physical']==86716485 and r['tiles']==len(a['tiles'])==3 and r['logical_target']==NLOGICAL,'source scope')
 q=sum(2*F(t['components'][-1]['output_upper'])for t in a['tiles'])
 req(q==F(r['joint_upper'])and q<=TARGET,'whole-block union')
 result=dict(passed=True,producer_receipt_sha256=sha(f),mixed_certificate_sha256=r['mixed_certificate_sha256'],mixed_decoder_sha256=r['mixed_decoder_sha256'],physical=r['physical'],joint_upper=q,scope='Same actual independently replayed R3 mixed decoder and effective parity endpoint. Induct whole-block bad event: at most t failed independent disjoint child blocks implies every outer output lane correct; union over all three aggregate tiles and two bases, including padding. No new shots or hardware risk claim.')
 (HERE/'mixed-refinement-independent.json').write_text(json.dumps(enc(result),indent=2));print(json.dumps(enc(result)))
if __name__=='__main__':main()
