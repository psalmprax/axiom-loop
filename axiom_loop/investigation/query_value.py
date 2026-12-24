"""Estimate expected first-query elimination from syntax and query content alone."""
from dataclasses import dataclass
import numpy as np
from .sequential_probe import output,second
from .predictive_queries import softmax,relative_update


def features(beam,questions):
    if (len(beam)!=8 or not 2<=len(questions)<=128 or
            len(set(map(tuple,questions)))!=len(questions) or
            any(not 1<=len(p)<=25 or any(type(v) is not int or not 0<=v<24 for v in p) for p in beam)
            or any(not 1<=len(q)<=9 or any(type(v) is not int or abs(v)>10 for v in q) for q in questions)):
        raise ValueError('invalid program or probe menu')
    counts=np.bincount([v for p in beam for v in set(p)],minlength=24)/8
    rows=[]
    for q in questions:
        size=len(q)
        unique=set(q)
        pos=sum(x>0 for x in q)
        neg=sum(x<0 for x in q)
        odd=sum(x%2 for x in q)
        even=size-odd
        groups={(int(x>0)-int(x<0),x%2) for x in unique}
        dx=[b-a for a,b in zip(q,q[1:])]
        rows.append([size,len(unique),len(set(map(abs,q))),pos,neg,odd,even,
            min(pos,neg),min(odd,even),len(groups),max(q)-min(q),len(set(dx)),
            sum(v<0 for v in dx),int(q[0]!=q[-1]),abs(q[0]),abs(q[-1]),
            int(0 in unique),int(1 in unique),int(-1 in unique),size-len(unique),
            int(odd==0),int(even==0),int(neg==0),int(pos==0),
            sum(abs(x)>1 for x in unique),sum(abs(x)>2 for x in unique)])
    a=np.asarray(rows,dtype=float)
    a/=np.array([9,9,9,9,9,9,9,4,4,5,20,8,8,1,10,10,1,1,1,9,1,1,1,1,9,9])
    # Context-only features cannot alter an action ranking. Use interactions.
    ix=[6,8,9,10,11,12,13,16,17,19,20,21]
    return np.column_stack((a,(counts[ix][None,:,None]*a[:,None,:]).reshape(len(a),-1)))


def rich_features(beam,questions):
    """All-24-op disagreement + first/last-op disagreement features for beam-conditioned ranking."""
    if (len(beam)!=8 or not 2<=len(questions)<=128 or
            len(set(map(tuple,questions)))!=len(questions) or
            any(not 1<=len(p)<=25 or any(type(v) is not int or not 0<=v<24 for v in p) for p in beam)
            or any(not 1<=len(q)<=9 or any(type(v) is not int or abs(v)>10 for v in q) for q in questions)):
        raise ValueError('invalid program or probe menu')
    counts=np.bincount([v for p in beam for v in set(p)],minlength=24)/8.0
    disagree=4.0*counts*(1.0-counts)
    first_c=np.bincount([p[0] for p in beam],minlength=24)/8.0
    first_dis=4.0*first_c*(1.0-first_c)
    last_c=np.bincount([p[-1] for p in beam],minlength=24)/8.0
    last_dis=4.0*last_c*(1.0-last_c)
    rows=[]
    for q in questions:
        size=len(q)
        unique=set(q)
        pos=sum(x>0 for x in q)
        neg=sum(x<0 for x in q)
        odd=sum(x%2 for x in q)
        even=size-odd
        groups={(int(x>0)-int(x<0),x%2) for x in unique}
        dx=[b-a for a,b in zip(q,q[1:])]
        rows.append([size,len(unique),len(set(map(abs,q))),pos,neg,odd,even,
            min(pos,neg),min(odd,even),len(groups),max(q)-min(q),len(set(dx)),
            sum(v<0 for v in dx),int(q[0]!=q[-1]),abs(q[0]),abs(q[-1]),
            int(0 in unique),int(1 in unique),int(-1 in unique),size-len(unique),
            int(odd==0),int(even==0),int(neg==0),int(pos==0),
            sum(abs(x)>1 for x in unique),sum(abs(x)>2 for x in unique)])
    a=np.asarray(rows,dtype=float)/_DENOM
    # 24 op-disagreement + 12 first-op + 12 last-op structural interactions -> 26 * 49 = 1274 features.
    key_ops=[0,1,6,8,9,10,11,12,13,18,20,23]
    ctx=np.concatenate((disagree,first_dis[key_ops],last_dis[key_ops]))
    return np.column_stack((a,(ctx[None,:,None]*a[:,None,:]).reshape(len(a),-1)))


@dataclass
class Ranker:
    weights:np.ndarray
    feature_fn:object=features

    def scores(self,beam,questions):
        score=self.feature_fn(beam,questions)@self.weights
        if score.shape != (len(questions),) or not np.isfinite(score).all():
            raise ValueError('invalid ranker')
        return score

    def choose(self,beam,questions):
        return int(self.scores(beam,questions).argmax())


def learn(x,rewards,seed,*,shuffled=False,steps=480):
    """Distill cost then fine-tune by leave-one-out policy gradients."""
    if (x.ndim!=3 or rewards.shape!=x.shape[:2] or not x.size or not np.isfinite(x).all()
        or not np.isfinite(rewards).all() or type(steps) is not int or steps<1):
        raise ValueError('invalid batch')
    g=np.random.default_rng(seed)
    rewards=rewards.copy()
    if shuffled:
        rewards=np.take_along_axis(rewards,g.random(rewards.shape).argsort(axis=1),axis=1)
    centered=x-x.mean(axis=1,keepdims=True)
    a=centered.reshape(-1,x.shape[-1])
    b=(rewards-rewards.mean(axis=1,keepdims=True)).reshape(-1)
    teacher=np.linalg.solve(a.T@a+np.eye(a.shape[1])*10,a.T@b)
    w=teacher*10
    ref=w.copy()
    for _ in range(steps):
        ids=g.integers(len(x),size=64)
        z=x[ids]
        p=softmax(z@w)
        u=g.random((len(ids),8,1))
        actions=(u>np.cumsum(p,axis=1)[:,None,:]).sum(2).clip(max=p.shape[1]-1)
        samples=np.take_along_axis(rewards[ids],actions,axis=1)
        w+=.4*relative_update(z,w,softmax(z@ref),p,actions,samples,'rloo')
    return Ranker(teacher),Ranker(w)


def ranked_probe(beam,questions,policy,*,max_probes=1):
    """Spend candidate executions, never source labels, to refine the first choice.

    With a uniform source and one label, the number of distinct outputs
    counts the identifiable representatives. Eight outputs attain the bound.
    """
    if (not isinstance(policy,Ranker) or type(max_probes) is not int
            or not 1<=max_probes<=len(questions)):
        raise ValueError('invalid ranker or candidate probe budget')
    scores=policy.scores(beam,questions)
    order=sorted(range(len(questions)),key=lambda j:-float(scores[j]))
    best=-1
    columns={}
    executions=0
    for j in order[:max_probes]:
        column=[output(p,questions[j]) for p in beam]
        columns[j]=column
        executions+=len(column)
        distinct=len(set(column))
        if distinct>best:
            best,first=distinct,j
        if best==len(beam):
            break
    return first,columns,executions,[j for j in order if j!=first]


def acquire(beam,questions,observe,policy,*,early_stop=False,max_probes=1):
    """At most two oracle labels. Stop at a singleton or an inconsistent label."""
    order=None
    columns={}
    used=0
    if type(max_probes) is not int or (max_probes!=1 and not isinstance(policy,Ranker)):
        raise ValueError('candidate probe budgets require a ranker')
    if isinstance(policy,Ranker):
        if early_stop or max_probes!=1:
            first,columns,used,order=ranked_probe(beam,questions,policy,max_probes=max_probes)
        else:
            first=policy.choose(beam,questions)
    else:
        if policy not in ('longest','diverse','fixed','balanced'):
            raise ValueError('unknown first-action policy')
        def key(q):
            if policy=='longest':return len(q),len(set(q))
            if policy=='diverse':return len(set(q)),len(q)
            if policy=='balanced':
                return len({(int(v>0)-int(v<0),v%2) for v in q}),len(set(q)),len(q)
            return 0
        first=max(range(len(questions)),key=lambda i:key(questions[i]))
        if early_stop:
            order=sorted((j for j in range(len(questions)) if j!=first),key=lambda j:key(questions[j]),reverse=True)
    table=[[None]*len(beam) for _ in questions]
    if first not in columns:
        columns[first]=[output(p,questions[first]) for p in beam]
        used=len(beam)
    for j,column in columns.items():
        table[j]=column
    def ask(j,live):
        value=observe(questions[j])
        value=None if value is None else tuple(value)
        return [i for i in live if table[j][i]==value]
    live=ask(first,range(len(beam)))
    initial=len(live)
    actions=[first]
    if len(live)>1:
        perfect=None
        scan=order if early_stop and order is not None else [j for j in range(len(questions)) if j!=first]
        for j in scan:
            q=questions[j]
            vals=set()
            for i in live:
                if j not in columns:
                    table[j][i]=output(beam[i],q)
                    used+=1
                v=table[j][i]
                vals.add(v)
            if early_stop and len(vals)==len(live):
                perfect=j
                break
        j=perfect if perfect is not None else second(table,first,live)
        live=ask(j,live)
        actions.append(j)
    return dict(pick=live[0] if live else None,actions=actions,executions=used,first_size=initial)


_NATIVE_CACHE=None


def _build_module():
    global _NATIVE_CACHE
    if _NATIVE_CACHE is not None:
        return _NATIVE_CACHE
    import importlib.util
    from pathlib import Path
    from tempfile import TemporaryDirectory
    import subprocess
    import sysconfig
    with TemporaryDirectory() as work:
        path=Path(work)/'_query_kernel.so'
        src=Path(__file__).with_name('query_kernel.c')
        subprocess.run(['cc','-shared','-fPIC','-O3','-std=c11','-I',
                        sysconfig.get_path('include'),str(src),'-o',str(path)],check=True)
        spec=importlib.util.spec_from_file_location('_query_kernel',path)
        native=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(native)
        _NATIVE_CACHE=native
        return native


def _build():
    return _build_module().score


_DENOM=np.array([9,9,9,9,9,9,9,4,4,5,20,8,8,1,10,10,1,1,1,9,1,1,1,1,9,9],dtype=np.float64)


class NativeRanker(Ranker):
    """Collapse all syntax interactions once per beam. Requires CPython headers."""
    def __init__(self,ranker,score=None):
        w=np.array(ranker.weights,dtype=np.float64,order='C',copy=True)
        if w.shape!=(338,) or not np.isfinite(w).all():
            raise ValueError('invalid weights')
        w.flags.writeable=False
        super().__init__(w)
        mod=_build_module() if score is None else None
        self.score=mod.score if score is None else score
        self._choose=mod.choose if mod is not None else (_NATIVE_CACHE.choose if _NATIVE_CACHE is not None and score is _NATIVE_CACHE.score else None)
        scaled=w.reshape(13,26).copy()
        scaled[0]/=_DENOM
        scaled[1:]/=(_DENOM*8.0)
        scaled=np.ascontiguousarray(scaled.ravel(),dtype=np.float64)
        scaled.flags.writeable=False
        self._scaled=scaled

    def scores(self,beam,questions):
        scores=np.asarray(self.score(beam,questions,self.weights),dtype=float)
        if scores.shape != (len(questions),) or not np.isfinite(scores).all():
            raise ValueError('invalid native scores')
        # Early stopping needs the order of the whole menu. Resolve any
        # numerically ambiguous pair with the reference feature map.
        ordered=np.sort(scores)
        if np.any(np.diff(ordered)<=1e-11*(1+np.abs(ordered[1:]))):
            return super().scores(beam,questions)
        return scores

    def choose(self,beam,questions):
        if self._choose is not None:
            idx=self._choose(beam,questions,self._scaled)
            return int(super().scores(beam,questions).argmax()) if idx<0 else idx
        return super().choose(beam,questions)


@dataclass
class LatentPolicy:
    center: np.ndarray
    projection: np.ndarray
    encoder: np.ndarray
    head: np.ndarray
    feature_fn: object = features

    def predict(self,x):
        return (x-x.mean(axis=1,keepdims=True))@self.encoder

    def target(self,observations):
        y=(observations-self.center)@self.projection
        return y-y.mean(axis=1,keepdims=True)

    def deploy(self):
        # Centering subtracts a menu-wide constant, preserving argmax.
        return Ranker(self.encoder@self.head,self.feature_fn)


def fit_latent(x,observations,reward,*,rank=6,shuffle_seed=None,reg=10.0,feature_fn=features):
    """Predict an execution representation, then fit a cost head on frozen features."""
    from .predictive_queries import fit_target
    if (x.ndim!=3 or observations.ndim!=3 or x.shape[:2]!=observations.shape[:2]
            or reward.shape!=x.shape[:2] or x.shape[1]<2 or not x.size
            or not all(np.isfinite(a).all() for a in (x,observations,reward))):
        raise ValueError('invalid training views')
    center,projection=fit_target(observations,rank)
    targets=(observations-center)@projection
    if shuffle_seed is not None:
        order=np.random.default_rng(shuffle_seed).random(reward.shape).argsort(axis=1)
        targets=np.take_along_axis(targets,order[:,:,None],axis=1)
    def rows(a):
        return (a-a.mean(axis=1,keepdims=True)).reshape(-1,a.shape[-1])
    a=rows(x)
    encoder=np.linalg.solve(a.T@a+float(reg)*np.eye(a.shape[1]),a.T@rows(targets))
    z=a@encoder
    y=(reward-reward.mean(axis=1,keepdims=True)).ravel()
    head=np.linalg.solve(z.T@z+np.eye(rank),z.T@y)
    return LatentPolicy(center,projection,encoder,head,feature_fn)
