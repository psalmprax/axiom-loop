"""Finite joint integral Hecke action guard, not a global Langlands theorem.

The Fourier-side operators are regenerated from existing stage code. A chart
must have an exact integral inverse; the prescribed ordered operators, not
just marginal eigenvalues, must transport through this chart. The independent
SCIENTIA-X certificate checker establishes the entire bounded common kernel.
"""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from math import isqrt
import inspect

from modular_realization import hecke_matrix, dimension
from scientia_x import integral_joint_action as joint

MATH_RELEASE = 'a2bbc6fd79ca59f967fa6599169d1e688ca75185'
FOURIER_SOURCE_SHA = '42afcf263aa8a4c75bffcf5de353693cf6d3c456ff5efeef891ba0e8fdbb7c49'
# The API file is independently pinned in the workflow; this constant pins bytes.
JOINT_SOURCE_SHA = 'e1dc428aa360c580a702a52f66838f7976911500486924888a64cbb7104e6555'
SCHEMA = 'axiom-loop.finite-hecke-chart.v1'


def _mat(a, n):
    if type(a) not in (list,tuple) or len(a) != n or any(type(row) not in (list,tuple) or len(row) != n or any(type(x) is not int or abs(x).bit_length() > 4096 for x in row) for row in a):
        raise ValueError('bounded integer square matrix required')
    return tuple(tuple(row) for row in a)


def _identity(n):
    return tuple(tuple(int(i == j) for j in range(n)) for i in range(n))


def _mul(a, b):
    return tuple(tuple(sum(x*y for x,y in zip(row,col)) for col in zip(*b)) for row in a)


def _mod(a, q):
    return tuple(tuple(x % q for x in row) for row in a)


def _jsonmat(a):
    return [list(row) for row in a]


def _sha(p):
    return sha256(Path(p).read_bytes()).hexdigest()


def _source_contract():
    source_pins = {'modular_realization.py':FOURIER_SOURCE_SHA,
        'extension_fields.py':'d2bfb99da8b07d00e1c633b887f4ffed7a158fbee50f9093f46f46b5ff82793d',
        'finite_hecke_general.py':'967885f15c9ac103b9112c47e750cece8a82d565a0dd2c14a981bee3ee232666'}
    if any(_sha(Path(__file__).with_name(name)) != digest for name,digest in source_pins.items()):
        raise ValueError('frozen Fourier source digest mismatch')
    if _sha(inspect.getfile(joint)) != JOINT_SOURCE_SHA:
        raise ValueError('SCIENTIA joint-action source digest mismatch')


@lru_cache(maxsize=32)
def _fourier(weight, places):
    result = []
    for place in places:
        a = hecke_matrix(weight, place)
        if any(x.is_Integer is not True for x in a):
            raise ValueError('nonintegral Fourier action')
        result.append(tuple(tuple(int(a[i,j]) for j in range(a.cols)) for i in range(a.rows)))
    return tuple(result)


def _params(weight, places, p, k, chart, inverse):
    _source_contract()
    if type(weight) is not int or not 12 <= weight <= 48 or weight % 2:
        raise ValueError('even weight 12..48 required')
    n = dimension(weight)
    if not n:
        raise ValueError('nonempty cusp space required')
    if type(places) not in (list,tuple) or not 1 <= len(places) <= 4 or any(type(x) is not int or x not in (5,7,11,13,17,19) for x in places) or len(set(places)) != len(places):
        raise ValueError('bounded distinct ordered Hecke places required')
    if type(p) is not int or not 2 <= p <= 257 or any(p % i == 0 for i in range(2, isqrt(p)+1)) or type(k) is not int or not 1 <= k <= 8:
        raise ValueError('bounded prime and exponent required')
    q = p**k
    C = _mat(chart, n); Ci = _mat(inverse, n)
    if _mul(C,Ci) != _identity(n) or _mul(Ci,C) != _identity(n):
        raise ValueError('chart must have an exact integral two-sided inverse')
    return n,tuple(places),q,C,Ci


def _query(weight, places, labels, p, k, order, chart, inverse, proposed):
    n,places,q,C,Ci = _params(weight,places,p,k,chart,inverse)
    if type(labels) not in (list,tuple) or len(labels) != len(places) or any(type(x) is not int or not 0 <= x < q for x in labels) or type(order) is not int or not 1 <= order <= 16:
        raise ValueError('canonical ordered labels and power required')
    if type(proposed) not in (list,tuple) or len(proposed) != len(places):
        raise ValueError('bounded ordered operators required')
    native = _fourier(weight, places)
    expected = tuple(_mod(_mul(_mul(C,A),Ci),q) for A in native)
    candidate = tuple(_mat(A,n) for A in proposed)
    if candidate != expected or not joint.verify_joint_chart(native,candidate,C,Ci,p,k):
        raise ValueError('ordered candidate operators do not match exact chart transport')
    metadata = {'schema': SCHEMA,'math_release': MATH_RELEASE, 'fourier_sha256': FOURIER_SOURCE_SHA,
        'joint_source_sha256':JOINT_SOURCE_SHA,'weight':weight,'places':list(places),'labels':list(labels),
        'prime':p,'depth':k,'order':order,'chart':_jsonmat(C),'inverse':_jsonmat(Ci),
        'operators':[_jsonmat(A) for A in expected]}
    return expected, labels, metadata


def chart_operators(weight, places, p, k, chart, inverse):
    """Produce prospective canonical chart action. Admission still verifies it."""
    _,places,q,C,Ci = _params(weight,places,p,k,chart,inverse)
    return tuple(_mod(_mul(_mul(C,A),Ci),q) for A in _fourier(weight,places))


def build_admission(weight, places, labels, p, k, chart, inverse, proposed, order=1):
    ops, labels, metadata = _query(weight,places,labels,p,k,order,chart,inverse,proposed)
    certificate = joint.build_joint_action_evidence(ops,labels,p,k,order=order)
    return {**metadata,'joint_evidence':certificate,
        'admitted_eigenline': order == 1 and certificate['status'] == 'PRIMITIVE_EIGENVECTOR'}


def _same_json(expected, actual):
    if type(expected) is not type(actual):
        return False
    if type(expected) is list:
        return len(expected)==len(actual) and all(_same_json(x,y) for x,y in zip(expected,actual))
    if type(expected) is dict:
        return expected.keys()==actual.keys() and all(_same_json(v,actual[k]) for k,v in expected.items())
    return expected==actual


def verify_admission(weight, places, labels, p, k, chart, inverse, proposed, evidence, order=1):
    """Recompute reference and verify exact certificate independently; never trust status."""
    try:
        ops, labels, metadata = _query(weight,places,labels,p,k,order,chart,inverse,proposed)
        if type(evidence) is not dict or set(evidence) != set(metadata)|{'joint_evidence','admitted_eigenline'}:
            return False
        # Strict type equality prevents bool-as-int payload substitutions.
        if not _same_json(metadata,{k:evidence[k] for k in metadata}):
            return False
        certificate = evidence['joint_evidence']
        if not joint.verify_joint_action_evidence(ops,labels,p,k,certificate,order=order):
            return False
        return evidence['admitted_eigenline'] is (order == 1 and certificate['status'] == 'PRIMITIVE_EIGENVECTOR')
    except (ValueError,TypeError,KeyError,IndexError,OverflowError,AttributeError):
        return False
