import itertools,json,unittest
from fractions import Fraction as Q
import networkx as nx
import numpy as np
from graph_bound import make_circuit,graph_from_dem
from unique_sequence import upper,TIE
from fault_sequence import upper as full_upper
from path_by_fault_count import count_bound
from tiebound import count_bound as old_bound
from tie_replay import weighted_decoder

class SequenceOracle(unittest.TestCase):
    def graph(self,b):
        c=make_circuit(b,3);_,es,n=graph_from_dem(c);N=c.num_detectors
        G=nx.Graph();labels=[[],[]]
        for j,(u,v,l,p,m) in enumerate(es):
            G.add_edge(u,v,index=j,m=m)
            if v>=N:labels[l].append(v)
        inner=G.subgraph(range(N))
        def dis(v,lab):
            candidates=[nx.shortest_path_length(G,v,t) for t in labels[lab] if nx.has_path(G,v,t)]
            return min(candidates) if candidates else 10**6
        D={v:(dis(v,0),dis(v,1)) for v in range(N)}
        def bound(v,lab):
            if v>=N:return (0,True) if v in labels[lab] else None
            if D[v][lab]!=min(D[v]):return None
            d=D[v][lab];count=0
            for t in labels[lab]:
                if nx.has_path(G,v,t) and nx.shortest_path_length(G,v,t)==d:
                    count+=sum(1 for _ in nx.all_shortest_paths(G,v,t))
            return d,count==1
        def con(v,u):
            if v>=N or u>=N or not nx.has_path(inner,v,u):return None
            d=nx.shortest_path_length(inner,v,u)
            if d>min(D[v])+min(D[u]):return None
            return d,sum(1 for _ in nx.all_shortest_paths(inner,v,u))==1
        return c,es,N,G,labels,bound,con
    def test_exact_oriented_sequence_enumeration(self):
        for basis in "xz":
            c,es,N,G,L,bound,con=self.graph(basis);K=3
            orient=[]
            for u,v,l,p,m in es:
                for a,b in [(u,v),(v,u)]:
                    if a>=N and a not in L[1]:continue
                    if b>=N and b not in L[0]:continue
                    orient.append((a,b,Q(m,1000)))
            totals=[Q(0)]*(K+1);no_tie=[Q(0)]*(K+1)
            cache={(a,b):con(a,b) for a in range(N) for b in range(N)}
            suffix={v:bound(v,0) for v in G};prefix={v:bound(v,1) for v in G}
            def rec(v,k,cost,unique,mass):
                last=suffix[v]
                if last is not None and cost+last[0]<=k:
                    no_tie[k]+=mass
                    totals[k]+=mass*(TIE if cost+last[0]==k and unique and last[1] else 1)
                if k==K or v>=N:return
                for a,b,p in orient:
                    if a>=N:continue
                    cn=cache[v,a]
                    if cn is not None and cost+cn[0]<=K:
                        rec(b,k+1,cost+cn[0],unique and cn[1],mass*p)
            for a,b,p in orient:
                pre=prefix[a]
                if pre is not None and pre[0]<=K:rec(b,1,pre[0],pre[1],p)
            actual,_=upper(c,3,es,K);full,_=full_upper(c,3,es,K)
            self.assertEqual(dict(actual),{k:totals[k] for k in range(1,K+1)})
            self.assertEqual(dict(full),{k:no_tie[k] for k in range(1,K+1)})
    def test_actual_weighted_decoder_failure_geometry(self):
        tested=failures=0
        for basis in "xz":
            c,es,N,G,L,bound,con=self.graph(basis)
            m,w,_=weighted_decoder(c,es,813)
            index={tuple(sorted((u,v if v<N else -1))):j for j,(u,v,*_) in enumerate(es)}
            for pair in itertools.combinations(range(len(es)),2):
                synd=np.zeros(N,np.uint8);obs=0
                for i in pair:
                    u,v,l,*_=es[i];synd[u]^=1
                    if v<N:synd[v]^=1
                    obs^=l
                pred=m.decode(synd);tested+=1
                if int(pred[0])==obs:continue
                failures+=1
                C={index[tuple(sorted(map(int,uv)))] for uv in m.decode_to_edges_array(synd)}
                E=set(pair);H=nx.Graph()
                for j in E^C:
                    u,v,*_=es[j];H.add_edge(u,v,index=j)
                paths=[nx.shortest_path(H,x,y) for x in L[1] for y in L[0] if x in H and y in H and nx.has_path(H,x,y)]
                self.assertTrue(paths)
                P=min(paths,key=len);ids=[H.edges[u,v]["index"] for u,v in zip(P,P[1:])]
                k=sum(i in E for i in ids);self.assertGreaterEqual(2*k,len(ids))
                fi=[j for j,e in enumerate(ids) if e in E]
                pre=bound(P[fi[0]],1);suf=bound(P[fi[-1]+1],0)
                self.assertEqual(pre[0],fi[0]);self.assertEqual(suf[0],len(ids)-fi[-1]-1)
                for j,h in zip(fi,fi[1:]):
                    g=con(P[j+1],P[h]);self.assertEqual(g[0],h-j-1)
        self.assertGreater(tested,3000);self.assertGreater(failures,0)
        print(f"weighted decoder two-fault patterns={tested}; failure witnesses verified={failures}")
    def test_path_partition_unchanged(self):
        for b in "xz":
            c=make_circuit(b,3);_,es,_=graph_from_dem(c)
            row,new,parts,tail=count_bound(c,3,es,30)
            oldrow,old=old_bound(c,3,es,30)
            self.assertEqual(new,old);self.assertEqual(sum(parts.values())+tail,new)
if __name__=="__main__":unittest.main()
