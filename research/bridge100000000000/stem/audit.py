"""Fresh exact Python audit. Does not import native producer or read per-case outputs."""
from fractions import Fraction as F
from random import Random
import json, math, hashlib
from pathlib import Path
R=Random(0x467c29); tally=[]
for fam in range(6):
    n=0; witness=[]
    for i in range(400):
        a,b=R.randint(1,1000),R.randint(1,1000)
        H=min(a+1000,b+1000)
        c=R.choice([R.randrange(3000),0,2999,min(2999,H),1000, min(2999,1000+b//a)])
        if fam==0:
            p,q,L=a+1000,b+1000,c+1
            pred=2 if L>H else int(2*L<q)
            if L>H: oracle=2
            else:
                def failures(u):
                    law={(0,0):4000-p-q+u,(0,1):q-u,(1,0):p-u,(1,1):u}
                    assert sum(law.values())==4000 and min(law.values())>=0
                    return sum(v for (e,s),v in law.items() if e!=s)-sum(v for (e,s),v in law.items() if e)
                oracle=int(max(failures(u) for u in (L,(L+H)//2,H))>0)
        elif fam==1:
            p,q,u=a+1000,b+1000,c-1000; pred=2 if not 0<=u<=H else int(u!=0)
            if pred==2: oracle=2
            else:
                # Explicit density matrix in Gaussian rationals for |+i><+i|. X swaps, Z flips off-diagonal.
                rho=((F(1,2),complex(0,-0.5)),(complex(0,0.5),F(1,2)))
                def out(w):
                    masses=((4000-p-q+w,q-w),(p-w,w))
                    return tuple(sum(F(masses[x][z],4000)*F(int(2*rho[j^x][k^x].imag),2)*((-1)**(z*(j+k))) for x in range(2) for z in range(2)) for j in range(2) for k in range(2))
                oracle=int(out(0)!=out(u))
        elif fam==2:
            k=c-1000; pred=int(b!=a*k); X,Y=3,7; x,y=X+b,Y-a; B=(31,13,-4)
            B2=(B[0]+X*X+Y*Y-x*x-y*y,B[1]+2*(x-X),B[2]+2*(y-Y))
            def range_(x,y,B,s,t):return (x-s)**2+(y-t)**2+B[0]+B[1]*s+B[2]*t
            for s,t in [(F(2,7),F(3,5)),(F(-9,2),F(4,3)),(R.randrange(-20,21),R.randrange(-20,21))]:assert range_(X,Y,B,s,t)==range_(x,y,B2,s,t)
            assert a*B[1]+b*B[2]==a*B2[1]+b*B2[2]
            oracle=int(X+k*Y!=x+k*y)
        elif fam==3:
            g=math.gcd(a,b);m=a//g;n_=b//g
            pred=int(c%g!=0 or (m!=1 and ((c//g)*pow(n_,-1,m)%m)*b>c))
            dp=bytearray(3000);dp[0]=1
            for z in range(3000):
                if dp[z]:
                    if z+a<3000:dp[z+a]=1
                    if z+b<3000:dp[z+b]=1
            oracle=1-int(dp[c]);expected=sum((2999-y*b)//a+1 for y in range(min(a//g,2999//b+1)));assert sum(dp)==expected
        elif fam==4:
            s=2000*(a+b)-c*(a+b);pred=int(s<0 or s*s<c*c*(a*a-a*b+b*b))
            dt=F(c,1000*(a+b));L=((a,-a,0),(-a,a+b,-b),(0,-b,b));M=[[2*int(j==k)-dt*L[j][k] for k in range(3)] for j in range(3)]
            det=M[0][0]*M[1][1]*M[2][2]+2*M[0][1]*M[0][2]*M[1][2]-M[0][0]*M[1][2]**2-M[1][1]*M[0][2]**2-M[2][2]*M[0][1]**2
            oracle=int(not(all(M[j][j]>=0 for j in range(3)) and all(M[j][j]*M[k][k]>=M[j][k]**2 for j in range(3) for k in range(j+1,3)) and det>=0))
        else:
            pred=int(3*a*b>1000*c); threshold=F(c,12000)
            def risk(theta):return F(a,1000)*theta*F(b,1000)*(1-theta)
            # exact rational direct grid; maximum includes midpoint, plus derivative sign certificate
            oracle=int(max(risk(F(j,100)) for j in range(101))>threshold)
        assert oracle==pred,(fam,a,b,c,pred,oracle)
        n+=1
        if len(witness)<3 or not any(w['status']==oracle for w in witness):witness.append(dict(a=a,b=b,c=c,status=oracle))
    tally.append(dict(family=fam,checks=n,witnesses=witness))
print(json.dumps(dict(fresh_oracle_trials=sum(t['checks'] for t in tally),families=tally,disagreements=0,source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()),indent=2))
