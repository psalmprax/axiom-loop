"""Explicit native C backend with checked ndarray layout and scalar bounds."""
import ctypes as C
import os
import numpy as np
U32=np.ctypeslib.ndpointer(dtype=np.dtype("<u4"),ndim=1,flags="C_CONTIGUOUS")
U8=np.ctypeslib.ndpointer(dtype=np.dtype("u1"),ndim=1,flags="C_CONTIGUOUS")
class NativeProduct:
    def __init__(self,path):
        self.lib=C.CDLL(os.fspath(path))
        self.lib.vqc_check_product.argtypes=[U32,U32,U8,C.c_size_t,C.c_uint32,C.c_uint32];self.lib.vqc_check_product.restype=C.c_int
        self.lib.vqc_apply_product.argtypes=[U8,C.c_size_t,U8];self.lib.vqc_apply_product.restype=C.c_int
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
