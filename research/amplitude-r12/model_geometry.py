"""Translation-invariant posterior moment gating; not physical amplitudes or DQI field arithmetic."""
import numpy as np
from scipy.optimize import minimize
EPS=1e-14
MODES=('prob-prob','amp-prob','prob-amp','amp-amp')
ALPHAS=(.25,1.)
N=13

def routes(P,B):return np.concatenate([B[None],P],axis=0).transpose(1,0,2)
def raw_features(P,mode):
    # p shape batch x routes x word. Fourier moment transforms by phase under translation.
    a=np.sqrt(np.clip(P,0,1)) if mode.startswith('amp-') else P
    mom=np.fft.fft(a,axis=-1)[...,1:5]/np.maximum(a.sum(-1,keepdims=True),EPS)
    rel=mom*mom[:,0:1].conj()
    v=np.sort(P,axis=-1);ent=-np.sum(P*np.log(np.maximum(P,EPS)),axis=-1)
    return np.concatenate([ent[...,None],(v[...,-1]-v[...,-2])[...,None],np.abs(mom),rel.real,rel.imag[...,:3]],axis=-1)
def features(P,mode,mean=None,sd=None):
    X=raw_features(P,mode)
    if mean is None:mean=X.reshape(-1,X.shape[-1]).mean(0);sd=X.reshape(-1,X.shape[-1]).std(0);sd[sd<1e-8]=1.
    Z=(X-mean)/sd;Z=np.concatenate([np.broadcast_to(np.eye(N),(len(P),N,N)),Z],axis=-1)
    return Z,mean,sd

def pool(P,Z,theta,mode,y=None):
    L=np.einsum('brd,d->br',Z,theta);L-=L.max(1,keepdims=True);w=np.exp(L);w/=w.sum(1,keepdims=True)
    A=np.sqrt(np.maximum(P,EPS)) if mode.endswith('-amp') else P
    u=np.einsum('br,brj->bj',w,A)
    if mode.endswith('-amp'):
        norm=np.sum(u*u,axis=1);q=u*u/norm[:,None]
    else:q=u/np.sum(u,axis=1,keepdims=True)
    if y is None:return q,w
    y1=np.arange(len(y));val=q[y1,y];loss=-np.log(np.maximum(val,EPS)).mean()
    if mode.endswith('-amp'):
        g=-2*A[y1,:,y]/np.maximum(u[y1,y,None],EPS)+2*np.einsum('brj,bj->br',A,u)/norm[:,None]
    else:g=-A[y1,:,y]/np.maximum(u[y1,y,None],EPS)
    dz=w*(g-np.sum(w*g,axis=1,keepdims=True));grad=np.einsum('br,brd->d',dz,Z)/len(y)
    return loss,grad,q

def fit(P,y,mode):
    Z,mean,sd=features(P,mode);prior=np.zeros(Z.shape[-1]);prior[0]=np.log(12*3) # 75% anchor prior
    lam=.025
    def fn(theta):
        loss,grad,_=pool(P,Z,theta,mode,y);d=theta-prior;return loss+lam*.5*np.dot(d,d),grad+lam*d
    init,gg=fn(prior);res=minimize(fn,prior,jac=True,method='L-BFGS-B',options={'maxiter':80,'ftol':1e-10,'gtol':1e-7});assert np.isfinite(res.fun) and res.fun<=init+1e-10
    # Independent central finite difference at nonzero final parameters.
    v=np.random.default_rng(612005).normal(size=len(prior));v/=np.linalg.norm(v);eps=1e-6;fd=(fn(res.x+eps*v)[0]-fn(res.x-eps*v)[0])/(2*eps);d=float(abs(fd-fn(res.x)[1]@v));assert d<2e-6,(mode,d)
    return {'mode':mode,'theta':res.x.tolist(),'mean':mean.tolist(),'sd':sd.tolist(),'train_penalized_nll':float(res.fun),'initial_penalized_nll':float(init),'iterations':int(res.nit),'converged':bool(res.success),'gradient_fd_error':d,'parameter_count':len(prior),'ridge':lam}
def predict(P,model):
    Z,*_=features(P,model['mode'],np.array(model['mean']),np.array(model['sd']));return pool(P,Z,np.array(model['theta']),model['mode'])
def blend(P,models,name):
    if name=='r9':return P[:,0],np.ones((len(P),1))
    mode,alpha=name.rsplit(':',1);q,w=predict(P,models[mode]);alpha=float(alpha);return (1-alpha)*P[:,0]+alpha*q,w
