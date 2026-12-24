// CPython CPU scorer + zero-allocation argmax. No interpreter calls to candidate programs or target.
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

static int eval_all(PyObject *beam, PyObject *queries, const double *w, int prescaled, double *out_scores, int *out_n) {
    int n=length(queries), count[24]={0}, rows[128][9], sizes[128];
    if (length(beam)!=8 || n<2) return 0;
    for (int i=0;i<8;i++) {
        PyObject *word=PySequence_Fast_GET_ITEM(beam,i);
        int k=length(word), mask=0;
        if(k<1 || k>25) return 0;
        for(int j=0;j<k;j++){
            int op;
            if(!read_int(PySequence_Fast_GET_ITEM(word,j),0,23,&op)) return 0;
            if(!(mask & (1<<op))) count[op]++;
            mask |= 1<<op;
        }
    }
    const int ix[]={6,8,9,10,11,12,13,16,17,19,20,21};
    const int denom[]={9,9,9,9,9,9,9,4,4,5,20,8,8,1,10,10,1,1,1,9,1,1,1,1,9,9};
    double coeff[26];
    if (prescaled) {
        for (int j=0;j<26;j++) coeff[j]=w[j];
        for (int i=0;i<12;i++) {
            int c=count[ix[i]];
            if (!c) continue;
            const double *row_w=w+(i+1)*26;
            double cf=(double)c;
            for (int j=0;j<26;j++) coeff[j]+=row_w[j]*cf;
        }
    } else {
        for (int j=0;j<26;j++) {
            double a=w[j];
            for(int i=0;i<12;i++) a+=w[(i+1)*26+j]*(count[ix[i]]/8.);
            coeff[j]=a/denom[j];
        }
    }
    for (int i=0;i<n;i++) {
        PyObject *q=PySequence_Fast_GET_ITEM(queries,i);
        int size=sizes[i]=length(q), *row=rows[i];
        if(size<1 || size>9) return 0;
        int pos=0,neg=0,odd=0,lo=10,hi=-10,large=0,larger=0,desc=0;
        unsigned seen=0,mags=0,groups=0;
        uint64_t differences=0;
        for(int j=0;j<size;j++) {
            if(!read_int(PySequence_Fast_GET_ITEM(q,j),-10,10,&row[j])) return 0;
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
            if(sizes[t]==size && !memcmp(rows[t],row,size*sizeof(int))) return 0;
        int u=__builtin_popcount(seen),even=size-odd;
        int v[]={size,u,__builtin_popcount(mags),pos,neg,odd,even,pos<neg?pos:neg,
                 odd<even?odd:even,__builtin_popcount(groups),hi-lo,
                 __builtin_popcountll(differences),desc,row[0]!=row[size-1],
                 abs(row[0]),abs(row[size-1]),(seen>>10)&1,(seen>>11)&1,(seen>>9)&1,
                 size-u,!odd,!even,!neg,!pos,large,larger};
        double a=0;
        for (int j=0;j<26;j++) a+=coeff[j]*v[j];
        if(!isfinite(a)) return 0;
        out_scores[i]=a;
    }
    *out_n=n;
    return 1;
}

static PyObject *score(PyObject *self, PyObject *args) {
    PyObject *beam, *queries;
    Py_buffer view;
    if (!PyArg_ParseTuple(args,"OOy*",&beam,&queries,&view)) return NULL;
    double scores[128];
    int n=0;
    if (view.len!=13*26*sizeof(double) || !PyBuffer_IsContiguous(&view,'C') ||
        !eval_all(beam,queries,(const double*)view.buf,0,scores,&n)) {
        PyBuffer_Release(&view);
        PyErr_SetString(PyExc_ValueError,"invalid program, probe menu or scores");
        return NULL;
    }
    PyBuffer_Release(&view);
    PyObject *result=PyTuple_New(n);
    if(!result) return NULL;
    for (int i=0;i<n;i++) {
        PyObject *f=PyFloat_FromDouble(scores[i]);
        if(!f) { Py_DECREF(result); return NULL; }
        PyTuple_SET_ITEM(result,i,f);
    }
    return result;
}

static PyObject *choose(PyObject *self, PyObject *args) {
    PyObject *beam, *queries;
    Py_buffer view;
    if (!PyArg_ParseTuple(args,"OOy*",&beam,&queries,&view)) return NULL;
    double scores[128];
    int n=0;
    if (view.len!=13*26*sizeof(double) || !PyBuffer_IsContiguous(&view,'C') ||
        !eval_all(beam,queries,(const double*)view.buf,1,scores,&n)) {
        PyBuffer_Release(&view);
        PyErr_SetString(PyExc_ValueError,"invalid program, probe menu or scores");
        return NULL;
    }
    PyBuffer_Release(&view);
    int best_i=0;
    double best=scores[0];
    for (int i=1;i<n;i++) {
        if (scores[i]>best) { best=scores[i]; best_i=i; }
    }
    double tol=1e-11*(1.0+fabs(best));
    int near=0;
    for (int i=0;i<n;i++) if (fabs(scores[i]-best)<=tol) near++;
    return PyLong_FromLong(near>1 ? -1 : best_i);
}

static PyMethodDef methods[]={
    {"score",score,METH_VARARGS,"Evaluate query features."},
    {"choose",choose,METH_VARARGS,"Return argmax index directly, or -1 on near-ties."},
    {NULL}
};
static struct PyModuleDef module={PyModuleDef_HEAD_INIT,"_query_kernel",NULL,-1,methods};
PyMODINIT_FUNC PyInit__query_kernel(void){return PyModule_Create(&module);}
