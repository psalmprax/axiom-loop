"""One acquisition buys two public labels. Learn to choose a follow-up search."""
from collections import Counter
import numpy as np
from ..research.verify import execute
from .feedback_search import state_features
from .predictive_queries import pretrain, softmax, relative_update, supervised
from dataclasses import dataclass


def menu(seed, *, exclude=()):
    rng = np.random.default_rng(seed)
    def draw(lo, hi, n=9):
        return tuple(map(int, rng.integers(lo, hi, size=n)))
    choices = [
        (draw(-9, 10), draw(-9, 10)),
        (draw(-9, 0), draw(1, 10)),
        (draw(-9, 10, 6), draw(-9, 10, 6)),
        ((7, 3, 5, 9, 1, 3, -1, 0, 6), (-2, -6, -4, 0, 8, 2, 4, 6, 8)),
        (draw(-1, 2), draw(-2, 3)),
        (tuple(range(-4, 5)), tuple(range(5, -4, -1))),
        ((0,)*8+(1,), (-1,)+(0,)*8),
        ((9, -9, 8, -8, 7, -7, 6, -6, 0), (1, 1, 1, -2, -2, -2, 3, 3, 3))]
    excluded=set(map(tuple,exclude))
    clean=[]
    for group in choices:
        valid=[]
        for q in group:
            while q in excluded or q in valid:
                q=draw(-9,10)
            valid.append(q)
        clean.append(tuple(valid))
    return clean



def context(xs, ys, first, questions, candidates=()):
    """No label access. Include execution of the provisional answer on proposed probes."""
    public = state_features(xs)+state_features(ys)+[len(first)/25]
    public += (np.bincount(first, minlength=24)/max(1,len(first))).tolist()
    rows = []
    for i, probes in enumerate(questions):
        outputs = [execute(first, x) if first else None for x in probes]
        feature = state_features(probes)+state_features([v or [] for v in outputs])
        feature += [sum(v is None for v in outputs), int(outputs[0] == outputs[1])]
        signatures = Counter(tuple(None if (out := execute(word,q)) is None else tuple(out)
                                   for q in probes) for word in candidates)
        n = len(candidates)
        feature += [n/64, max(signatures.values(),default=0)/max(1,n),
                    len(signatures)/max(1,n)]
        rows.append(public+feature+[int(i==j) for j in range(len(questions))])
    return np.asarray(rows, dtype=float)


def target(first, probes, labels):
    """Training only. Geometry of the two new answers and their disagreements."""
    good = [v or [] for v in labels]
    return state_features(good)+[int(v is None) for v in labels]+[
        int(not first or execute(first, q) != y) for q, y in zip(probes, labels)]


def assessment(xs, ys, candidates, questions, observe):
    """Buy exactly two observations before filtering or replacing the five-row task.

    Undefined output is part of the list semantics. It cannot be used as a
    finite target in native search, but can reject a candidate independently.
    """
    if (len(xs)!=5 or len(ys)!=5 or len(questions)!=2 or questions[0]==questions[1]
            or any(q in set(map(tuple,xs)) for q in map(tuple,questions))):
        raise ValueError('require five examples and two distinct fresh questions')
    labels = [observe(q) for q in questions]
    for v in labels:
        if v is not None and (len(v)>9 or any(type(x) is not int or abs(x)>10**9 for x in v)):
            raise ValueError('invalid label')
    labels = [None if v is None else list(v) for v in labels]
    survivors = [p for p in candidates if all(execute(p,q)==y for q,y in zip(questions,labels))]
    if survivors:
        return survivors[0], None, labels
    valid = [(q,y) for q,y in zip(questions,labels) if y is not None]
    keep = sorted(range(5),key=lambda i:(-len(set(ys[i])),-len(ys[i]),i))[:5-len(valid)]
    return None, ([xs[i] for i in keep]+[q for q,_ in valid],
                  [ys[i] for i in keep]+[y for _,y in valid]) if valid else None, labels


def acquire(exe, xs, ys, candidates, *, observe, questions, depth=25, width=384,
            budget=254400, predictor=None, weights=None):
    """Deploy a trained two-label policy, or choose the structural baseline.

    Returned proposals are checked on all seven public observations.
    """
    from .bridge import propose
    if not callable(observe):
        raise ValueError('an independent label provider is required')
    if len(questions)!=8 or any(len(q)!=2 for q in questions):
        raise ValueError('expected eight pairs')
    first = candidates[0] if candidates else ()
    if (predictor is None)!=(weights is None):
        raise ValueError('supply both learned components or neither')
    if predictor is None:
        action=3
    else:
        z=np.tanh(predictor.encode(context(xs,ys,first,questions,candidates)))
        if not np.isfinite(z@weights).all():
            raise ValueError('invalid learned score')
        action=int((z@weights).argmax())
    probes=questions[action]
    answer, req, labels = assessment(xs,ys,candidates,probes,observe)
    steps=0
    if req is not None:
        result=propose(exe,[req],depth=depth,width=width,budget=budget,bridge=True,mode=1)[0]
        steps=result['steps']
        answer=next((p for p in result['fits'] if all(execute(p,q)==(None if y is None else list(y))
                     for q,y in zip(list(xs)+list(probes),list(ys)+labels))),None)
    if answer is not None and any(execute(answer,q)!=(None if y is None else list(y))
                                for q,y in zip(list(xs)+list(probes),list(ys)+labels)):
        raise ArithmeticError('public observations disagree')
    return dict(provisional=answer,status='sample_consistent' if answer else 'unresolved',
                action=action,labels=2,steps=steps,restarted=req is not None)


@dataclass
class Encoder:
    mean: np.ndarray
    scale: np.ndarray
    predictor: object

    def encode(self,x):
        raw=(x-self.mean)/self.scale
        if self.predictor is None:
            return raw
        return np.concatenate([raw,self.predictor.encode(x)],axis=-1)


def fit(x,y,returns,seed,*,representation='predictive',seconds=.25):
    """Share a teacher and then compare equal CPU-time budgets.

    Each context has cached training-only returns for the eight interventions.
    Draws and updates are counted; evaluation labels never enter this function.
    """
    from time import process_time
    if (x.ndim!=3 or y.shape[:2]!=x.shape[:2] or x.shape[:2]!=returns.shape
            or not np.isfinite(returns).all() or not 0<seconds<=60
            or representation not in ('predictive','shuffled','raw')):
        raise ValueError('invalid training array')
    start=process_time()
    mean=x.mean(axis=(0,1))
    scale=x.std(axis=(0,1)).clip(min=.05)
    enc=None if representation=='raw' else pretrain(x,y,seed,shuffle=representation=='shuffled',epochs=20)
    predictor=Encoder(mean,scale,enc)
    z=np.tanh(predictor.encode(x))
    teacher=supervised(z,returns,np.zeros(z.shape[-1]),20)
    shared=process_time()-start
    policies, counts={}, {}
    for kind in ('sft','rloo','group'):
        rng=np.random.default_rng(seed+401)
        w=teacher.copy()
        mixed=draws=groups=updates=0
        start=process_time()
        while process_time()-start<seconds:
            idx=rng.integers(len(z),size=32)
            features,labels=z[idx],returns[idx]
            p=softmax(features@w)
            samples=rng.random((len(idx),8,1))
            actions=(samples>np.cumsum(p,axis=1)[:,None,:]).sum(2).clip(max=p.shape[1]-1)
            reward=np.take_along_axis(labels,actions,axis=1)
            mixed+=int(np.count_nonzero(np.ptp(reward,axis=1)))
            draws+=reward.size
            groups+=len(idx)
            if kind=='sft':
                # Choose the best sampled action(s) in each group.
                desired=np.zeros_like(p)
                is_best=reward==reward.max(axis=1,keepdims=True)
                np.add.at(desired,(np.arange(len(idx))[:,None],actions),is_best)
                desired/=desired.sum(1,keepdims=True)
                w+=.10*np.einsum('ij,ijk->k',desired-p,features)/len(idx)
                updates+=1
            else:
                for _ in range(2 if kind=='group' else 1):
                    w+=.10*relative_update(features,w,softmax(features@teacher),p,actions,reward,kind)
                    updates+=1
        policies[kind]=w
        counts[kind]=dict(cpu_seconds=process_time()-start,mixed=mixed,groups=groups,
                          draws=draws,updates=updates)
    return predictor,policies,dict(shared_cpu=shared,arms=counts)
