"""Proof-bound callable d3 decoder. No API for arbitrary model substitutions."""
import hashlib,json
from pathlib import Path
from types import MappingProxyType
from discover_decoder import imports,observed_pred
from verify_decoder import validate
PIN='1fa75cf9e7a753cca3b61dc4e2a3514a994a3820287fb321bc8a02390e5cad01'
class AdmittedDecoder:
    def __init__(self,path,basis,seed):
        p=Path(path)
        if hashlib.sha256(p.read_bytes()).hexdigest()!=PIN:raise ValueError('untrusted receipt')
        if type(basis)!=str or basis not in ('x','z') or type(seed)!=int or not 0<=seed<=2**64-1:raise ValueError('unsupported decoder request')
        evidence=validate(p)
        if evidence['receipt_sha256']!=PIN:raise ValueError('receipt changed')
        self.scx,gb,tr,self.np,_,_=imports()
        r=json.loads(p.read_text());row=next(x for x in r['rows'] if x['basis']==basis)
        self._table=MappingProxyType({x['syndrome']:x['logical'] for x in row['certificates']})
        self.circuit=gb.make_circuit(basis,3);_,edges,_=gb.graph_from_dem(self.circuit)
        self._digest=hashlib.sha256(str(self.circuit).encode()).hexdigest()
        if self._digest!=row['circuit_sha256']:raise ValueError('model changed')
        self._base,*_=tr.weighted_decoder(self.circuit,edges,seed)
    def decode(self,syndromes):
        np=self.np
        if not isinstance(syndromes,np.ndarray) or syndromes.ndim!=2 or syndromes.shape[1]!=24 or syndromes.dtype.kind not in ('b','u','i') or not ((syndromes==0)|(syndromes==1)).all():raise ValueError('expected binary d3 syndrome array')
        if hashlib.sha256(str(self.circuit).encode()).hexdigest()!=self._digest:raise ValueError('model changed')
        old=self._base.decode_batch(syndromes)
        return observed_pred(np,syndromes,self._table,old)[0]
