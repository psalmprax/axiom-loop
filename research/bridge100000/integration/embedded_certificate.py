"""Research adapter: certified embedded arithmetic + archimedean metric atlas."""
from pathlib import Path
import sys,json,hashlib
import sympy as sp
from sympy.matrices.normalforms import hermite_normal_form
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'lattice'))
try:from . import embedded_atlas as e
except ImportError:import embedded_atlas as e
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def contained(A,B):return all(x.q==1 for x in B.inv()*A)
def certify(data):
    n,r=e.validate(data);z=e.reconstruct(data);P,T,M=[sp.Matrix(data[k])for k in ('P','T','M')];H=sp.Matrix(z['chart_hnf']);B=sp.Matrix(z['ambient_numerator_basis']);G=sp.Matrix(z['lattice_gram_numerator'])
    D,N=data['D'],data['N'];e.need(T*P==sp.eye(r)and P*H==B and B.T*M*B==G,'embedded/metric reconstruction differs')
    e.need(contained(N*sp.eye(r),H),'global conductor not contained')
    for local,cert in zip(data['locals'],z['locals'],strict=True):
        m=local['p']**local['a'];C=sp.Matrix(cert['preimage_hnf']);Q=sp.Matrix(local['generators'])if local['generators'][0]else sp.zeros(r,0)
        S=hermite_normal_form((m*sp.eye(r)).row_join(H))
        e.need(contained(m*sp.eye(r),C)and contained(Q,C)and contained(S,C)and contained(C,S),'local/gluing membership disagreement')
    exact_volume=G.det()/D**(2*r);e.need(str(exact_volume)==z['squared_covolume'],'independent Gram determinant mismatch')
    c={'schema':'embedded-finite-atlas/v1','spec_sha256':digest(data),'certificate':z}
    c['certificate_sha256']=digest(c);return c
def verify(data,c):
    try:return certify(data)==c
    except (e.Refused,ValueError,TypeError,KeyError,AttributeError,IndexError):return False
