"""Explicit native C backend with checked ndarray layout and scalar bounds."""
import ctypes as C
import os
import numpy as np
U32=np.ctypeslib.ndpointer(dtype=np.dtype("<u4"),ndim=1,flags="C_CONTIGUOUS")
U8=np.ctypeslib.ndpointer(dtype=np.dtype("u1"),ndim=1,flags="C_CONTIGUOUS")
U64=np.ctypeslib.ndpointer(dtype=np.dtype("<u8"),ndim=1,flags="C_CONTIGUOUS")
class NativeProduct:
    def __init__(self,path):
        self.lib=C.CDLL(os.fspath(path))
        self.lib.vqc_check_product.argtypes=[U32,U32,U8,C.c_size_t,C.c_uint32,C.c_uint32];self.lib.vqc_check_product.restype=C.c_int
        self.lib.vqc_apply_product.argtypes=[U8,C.c_size_t,U8];self.lib.vqc_apply_product.restype=C.c_int
        if hasattr(self.lib,"vqc_count_labels"):
            self.lib.vqc_count_labels.argtypes=[U8,C.c_size_t,U64];self.lib.vqc_count_labels.restype=C.c_int
            self.lib.vqc_unpack_binary.argtypes=[U8,C.c_size_t,C.c_size_t,C.c_uint8,C.c_uint8,U8];self.lib.vqc_unpack_binary.restype=C.c_int
        if hasattr(self.lib,"vqc_expand_runs"):
            self.lib.vqc_expand_runs.argtypes=[U64,U8,C.c_size_t,C.c_size_t,C.c_size_t,U8];self.lib.vqc_expand_runs.restype=C.c_int
    def expand_runs(self,ends,codes,offset,count):
        if not hasattr(self.lib,"vqc_expand_runs"):return None
        if not len(ends) or len(ends)!=len(codes) or type(offset)is not int or type(count)is not int or offset<0 or count<0 or offset+count>int(ends[-1]):raise ValueError("run bounds")
        out=np.empty(count,dtype=np.uint8)
        if not self.lib.vqc_expand_runs(ends,codes,len(ends),offset,count,out):raise ValueError("invalid run data")
        return out
    def count_labels(self,v):
        if not hasattr(self.lib,"vqc_count_labels"):return np.bincount(v,minlength=11).tolist()
        h=np.zeros(11,dtype="<u8")
        if not self.lib.vqc_count_labels(v,len(v),h):raise ValueError("invalid state label")
        return h.tolist()
    def unpack_binary(self,bits,offset,count,c0,c1):
        if type(offset)is not int or type(count)is not int or offset<0 or count<0 or offset+count>len(bits)*8 or any(type(c)is not int or not 0<=c<6 for c in (c0,c1)):raise ValueError("packed state")
        if not hasattr(self.lib,"vqc_unpack_binary"):
            v=np.unpackbits(bits[offset//8:(offset+count+7)//8],bitorder="little")[offset%8:offset%8+count];return np.asarray([c0,c1],dtype=np.uint8)[v]
        out=np.empty(count,dtype=np.uint8)
        if not self.lib.vqc_unpack_binary(bits,offset,count,c0,c1,out):raise ValueError("invalid packed state")
        return out
    def check(self,g,o,v,epoch,owner):
        if not len(g)==len(o)==len(v) or type(epoch)is not int or type(owner)is not int or not 1<=epoch<1<<32 or not 1<=owner<1<<32:raise ValueError("native argument")
        return bool(self.lib.vqc_check_product(g,o,v,len(v),epoch,owner))
    def apply_prevalidated(self,v,mapping):
        # Internal mutator: caller must validate all state values (<6) first.
        if len(mapping)!=6 or np.any(mapping>=6) or not v.flags.writeable:raise ValueError("native mapping")
        if not self.lib.vqc_apply_product(v,len(v),mapping):raise ValueError("invalid native state")
def configured():
    path=os.environ.get("VQC_NATIVE")
    return NativeProduct(path) if path else None
