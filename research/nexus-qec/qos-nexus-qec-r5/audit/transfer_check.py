"""Independent short simple-block transfer enumeration under actual d3 locations."""
import ctypes,math
from extraction_check import *
from collections import defaultdict,Counter
from itertools import combinations
from functools import lru_cache
S=10**9;D=S*S;A=10**40
def ceil(x,m):return -(-x.numerator*m//x.denominator)
def profiles(c,ids):
    ind={x:i for i,x in enumerate(ids)};rows=defaultdict(Counter)
    domain={'X_ERROR':1,'Z_ERROR':1,'DEPOLARIZE1':3,'DEPOLARIZE2':15}
    for e in c.explain_detector_error_model_errors():
      ts=[t.dem_target for t in e.dem_error_terms];ds=tuple(sorted(ind[t.val]for t in ts if t.is_relative_detector_id()and t.val in ind));l=sum(t.is_logical_observable_id()for t in ts)%2
      if not ds:req(not l,'hidden graph fault');continue
      for x in e.circuit_error_locations:
        t=x.instruction_targets;k=(x.stack_frames[0].instruction_offset,t.target_range_start,t.target_range_end)
        rows[k][(ds,l)]+=15//domain[t.gate]
    return rows
def audit(b):
    c,counts=noisify(direct_ideal(b,3));q,ids,_=project(c);locs=profiles(c,ids);keys=sorted(q);idx={k:i for i,k in enumerate(keys)}
    by=[{}for _ in keys]
    for location,r in locs.items():
      for k,p in r.items():by[idx[k]][location]=Fraction(p,15000)
    edges=[];bound=[[],[]];n=len(ids);single=[];nol=[];power=[]
    for i,(ds,l) in enumerate(keys):
      p=Fraction(q[(ds,l)],15000);w=max(1,round(math.log(float((1-p)/p))/(2*math.log(1.01))))
      no=math.prod(1-u for u in by[i].values());be=Fraction(101,100)**w;factor=(1+(be*be-1)*(1-no))/be
      single.append(ceil(factor,S));nol.append(no);power.append(be)
      if len(ds)==1:edges.append((ds[0],n));bound[l].append(n);n+=1
      else:edges.append(ds)
    u=[x for e in edges for x in e];v=[u[i^1]for i in range(len(u))];w=[single[i//2]for i in range(len(u))];adj=defaultdict(dict)
    for i,(a,z)in enumerate(zip(u,v)):adj[a][z]=i
    @lru_cache(None)
    def pair(i,j):
      e,f=i//2,j//2;common=by[e].keys()&by[f].keys()
      if not common:return w[i]*w[j]
      no=math.prod(1-by[e].get(k,0)-by[f].get(k,0)for k in by[e].keys()|by[f].keys())
      occ=1-nol[e]-nol[f]+no;re=1-nol[e];rf=1-nol[f];a,b=power[e],power[f]
      return min(ceil((1+(a*a-1)*re+(b*b-1)*rf+(a*a-1)*(b*b-1)*occ)/(a*b),D),w[i]*w[j])
    co=[];tri=[];quad=[]
    for i in range(len(u)):
      for k,j in adj[v[i]].items():
        if j==i^1:continue
        f=pair(i,j);delta=w[i]*w[j]-f
        if delta:co.append((i,j,delta))
        if u[i] in adj[k]:
          t=adj[k][u[i]];tri.append((i,j,t,f,pair(j,t),pair(t,i)))
        for l,h in adj[k].items():
          if l in (u[i],v[i])or u[i]not in adj[l]:continue
          m=adj[l][u[i]];quad.append((i,m,f,pair(h,m)))
    # Explicit exact simple blocks, no subtraction or aggregate rounding.
    # Start directed arcs at label1; sum terminal label0. For every block,
    # last endpoint path cannot repeat vertices inside block. Nonbacktracking
    # continues across blocks; paths crossing earlier blocks may repeat.
    mass={i:Fraction(1)for i in range(len(u))if u[i]in bound[1]};exact=Fraction(0)
    def block(i,start,partial=()):
      # yields length1..4 partial states along actual simple path.
      def visit(path,vertices):
        k=len(path)
        if k%2:
          f=Fraction(w[path[-1]],S)
          for j in range(0,k-1,2):f*=Fraction(pair(path[j],path[j+1]),D)
        else:
          f=Fraction(1)
          for j in range(0,k,2):f*=Fraction(pair(path[j],path[j+1]),D)
        yield path,f
        if k==4:return
        for z,j in adj[v[path[-1]]].items():
          if z not in vertices:yield from visit(path+[j],vertices|{z})
      yield from visit([i],{u[i],v[i]})
    for _ in range(2):
      nextmass=defaultdict(Fraction)
      for i,m in mass.items():
        for path,f in block(i,m):
          value=m*f;j=path[-1]
          if v[j]in bound[0]:exact+=value
          if len(path)==4:
            for a,k in adj[v[j]].items():
              if k!=j^1:nextmass[k]+=value
      mass=nextmass
    # Compare independently generated coefficients with exact native transfer
    # source used by certificate. Its fixed-point rounding must dominate.
    lib=ctypes.CDLL(str(ROOT/'qos-nexus-qec-r5/certificate/block_transfer.so'));native=lib.transfer
    U=ctypes.c_uint64;P=ctypes.POINTER(U);native.argtypes=[U,U,P,P,P,P,P,U,P,U,P,U,U,ctypes.c_void_p,U];native.restype=ctypes.c_int
    arr=lambda x:np.ascontiguousarray(x,dtype=np.uint64)
    uu,ww,aa,zz=arr(u),arr(w),arr([int(i in bound[1])for i in range(n)]),arr([int(i in bound[0])for i in range(n)])
    cc,tt,qq=arr(co),arr(tri),arr(quad);ptr=lambda x:x.ctypes.data_as(P);buf=ctypes.create_string_buffer(256)
    req(native(n,len(u),ptr(uu),ptr(ww),ptr(aa),ptr(zz),ptr(cc),len(cc),ptr(tt),len(tt),ptr(qq),len(qq),8,buf,len(buf))==0,'native transferable')
    paths,frontier=map(int,buf.value.split());upper=Fraction(paths,A)
    req(upper>=exact and upper-exact<Fraction(1,10**32),'rounding bound mismatch')
    return dict(basis=b,distance=3,arc_count=len(u),oriented_triangles=len(tri),oriented_quadrangles=len(quad),overlap_corrections=len(co),length=8,explicit_simple_blocks_sum=str(exact),native_upward_sum=str(upper),rounding_excess=str(upper-exact),passed=True)
if __name__=='__main__':
    rows=[audit(b)for b in 'xz']
    r=dict(passed=True,rows=rows,native_source_sha256=sha(ROOT/'qos-nexus-qec-r5/certificate/block_transfer.cpp'),scope='Independent exact short path enumeration on actual optimized d3 categorical locations and projected graph. Native rounded transfer dominates exact simple-block path sum. Does not independently replay full d13/d31 length256 transfer.')
    (HERE/'transfer-independent.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
