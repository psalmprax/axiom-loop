import json,random,copy
from fractions import Fraction as F
from pathlib import Path
from modular_bridge import certify,verify,Refused,digest
def main():
    rng=random.Random(3012101103);rows=[];bad=0;tamper=0
    for j in range(64):
        n=2+j%3;m=2+(j//3)%3;k=2+(j//9)%3
        # 33–80-bit signed numerators, nonuniform denominators (including residue primes).
        def randoms(z):
            return [str(F(rng.randrange(-(1<<(33+j%48)),1<<(33+j%48)),rng.choice([1,3,7,65521,17,19])))for _ in range(z)]
        s={'semiring':'rational','variables':{'i':n,'j':m,'k':k},'factors':[{'scope':['i','j'],'values':randoms(n*m)},{'scope':['j','k'],'values':randoms(m*k)}],'keep':['i','k']}
        c=certify(s);assert verify(s,c)
        if j<16:
            try:certify(s,c['primes'][:1]);raise AssertionError('short modulus admitted')
            except Refused:bad+=1
        if j<16:
            a=copy.deepcopy(c);a['residues'][0][0]=(a['residues'][0][0]+1)%a['primes'][0];a['certificate_sha256']=digest({k:v for k,v in a.items()if k!='certificate_sha256'});assert not verify(s,a);tamper+=1
        rows.append({'spec':s,'certificate':c,'bound_bits':c['numerator_bound'].bit_length(),'denominator_bits':c['denominator'].bit_length()})
    out={'positive_cases':len(rows),'insufficient_modulus_refused':bad,'tampered_certificates_rejected':tamper,'total_residue_primes':sum(len(z['certificate']['primes'])for z in rows),'max_integer_numerator_bound_bits':max(z['bound_bits']for z in rows),'max_prime_bits':16,'rows':rows}
    Path(__file__).with_name('crt-receipt.json').write_text(json.dumps(out,indent=2)+'\n');print({k:v for k,v in out.items()if k!='rows'})
if __name__=='__main__':main()
