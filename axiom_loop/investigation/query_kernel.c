// CPython CPU scorer. No interpreter calls to candidate programs or target.
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <math.h>
#include <stdint.h>
#include <string.h>

static int length(PyObject *x) {
    if (!PyList_CheckExact(x) && !PyTuple_CheckExact(x)) return -1;
    Py_ssize_t n=PySequence_Fast_GET_SIZE(x);
    return n<=128 ? (int)n : -1;
}

static int read_int(PyObject *x, long lo, long hi, int *out) {
    if (!PyLong_CheckExact(x)) return 0;
    long v=PyLong_AsLong(x);
    if (PyErr_Occurred() || v<lo || v>hi) return 0;
    *out=(int)v;
    return 1;
}

static PyObject *score(PyObject *self, PyObject *args) {
    PyObject *beam, *queries;
    Py_buffer view;
    if (!PyArg_ParseTuple(args,"OOy*",&beam,&queries,&view)) return NULL;
    double w[13][26], coeff[26];
    int n=length(queries), count[24]={0}, rows[128][9], sizes[128];
    if (view.len!=sizeof(w) || length(beam)!=8 || n<2) goto invalid;
    memcpy(w,view.buf,sizeof(w));
    for (int i=0;i<8;i++) {
        PyObject *word=PySequence_Fast_GET_ITEM(beam,i);
        int k=length(word), mask=0;
        if(k<1 || k>25) goto invalid;
        for(int j=0;j<k;j++){
            int op;
            if(!read_int(PySequence_Fast_GET_ITEM(word,j),0,23,&op)) goto invalid;
            if(!(mask & (1<<op))) count[op]++;
            mask |= 1<<op;
        }
    }
    const int ix[]={6,8,9,10,11,12,13,16,17,19,20,21};
    const int denom[]={9,9,9,9,9,9,9,4,4,5,20,8,8,1,10,10,1,1,1,9,1,1,1,1,9,9};
    for (int j=0;j<26;j++) {
        double a=w[0][j];
        for(int i=0;i<12;i++) a+=w[i+1][j]*(count[ix[i]]/8.);
        coeff[j]=a/denom[j];
    }
    PyObject *result=PyTuple_New(n);
    if(!result) { PyBuffer_Release(&view); return NULL; }
    for (int i=0;i<n;i++) {
        PyObject *q=PySequence_Fast_GET_ITEM(queries,i);
        int size=sizes[i]=length(q), *row=rows[i];
        if(size<1 || size>9) goto bad_row;
        int pos=0,neg=0,odd=0,lo=10,hi=-10,large=0,larger=0,desc=0;
        unsigned seen=0,mags=0,groups=0;
        uint64_t differences=0;
        for(int j=0;j<size;j++) {
            if(!read_int(PySequence_Fast_GET_ITEM(q,j),-10,10,&row[j])) goto bad_row;
            int x=row[j], a=abs(x);
            unsigned bit=1u<<(x+10);
            if(!(seen & bit)) { large+=a>1; larger+=a>2; }
            seen|=bit; mags|=1u<<a;
            pos+=x>0; neg+=x<0; odd+=a%2;
            if(x<lo) lo=x;
            if(x>hi) hi=x;
            groups |= 1u<<(2*(1+(x>0)-(x<0))+a%2);
            if(j) {
                int dx=x-row[j-1];
                desc+=dx<0;
                differences|=UINT64_C(1)<<(dx+20);
            }
        }
        for(int t=0;t<i;t++)
            if(sizes[t]==size && !memcmp(rows[t],row,size*sizeof(int))) goto bad_row;
        int u=__builtin_popcount(seen),even=size-odd;
        int v[]={size,u,__builtin_popcount(mags),pos,neg,odd,even,pos<neg?pos:neg,
                 odd<even?odd:even,__builtin_popcount(groups),hi-lo,
                 __builtin_popcountll(differences),desc,row[0]!=row[size-1],
                 abs(row[0]),abs(row[size-1]),(seen>>10)&1,(seen>>11)&1,(seen>>9)&1,
                 size-u,!odd,!even,!neg,!pos,large,larger};
        double a=0;
        for (int j=0;j<26;j++) a+=coeff[j]*v[j];
        if(!isfinite(a)) goto bad_row;
        PyObject *f=PyFloat_FromDouble(a);
        if(!f) { Py_DECREF(result); PyBuffer_Release(&view); return NULL; }
        PyTuple_SET_ITEM(result,i,f);
    }
    PyBuffer_Release(&view);
    return result;
bad_row:
    Py_DECREF(result);
invalid:
    PyBuffer_Release(&view);
    PyErr_SetString(PyExc_ValueError,"invalid program, probe menu or scores");
    return NULL;
}
static PyMethodDef methods[]={{"score",score,METH_VARARGS,"Evaluate query features."},{NULL}};
static struct PyModuleDef module={PyModuleDef_HEAD_INIT,"_query_kernel",NULL,-1,methods};
PyMODINIT_FUNC PyInit__query_kernel(void){return PyModule_Create(&module);}
