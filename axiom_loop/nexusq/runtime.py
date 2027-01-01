"""V4 execution adapter: exact supported ideal simulation, no silent fallback.

Evidence hashes are integrity identifiers, not signatures or physical proofs.
"""
from collections import Counter
import hashlib
import importlib.util
import time
from .language import ABI, ARITY, MAX_SLOTS, Program, canonical

MAX_COUNTS = 4096
MAX_BATCH = 250_000

def capabilities():
    return {'abi': ABI, 'backend': 'vqc-v4-cpu-exact', 'gates': sorted(ARITY),
            'max_coherent_template_width': 64, 'max_independent_preparation_slots': MAX_SLOTS,
            'max_batch': MAX_BATCH, 'max_histogram_entries': MAX_COUNTS,
            'exact_semantics': 'ideal supported Clifford+T/CCX/CCZ, bounded exact readout',
            'backend_dependency_available': importlib.util.find_spec('axiom_gtc') is not None,
            'physical_qpu': False, 'gpu': False, 'native_kernel_execution': False,
            'mid_circuit_measurement': False, 'distributed_execution': False}

def _plan(program, max_support):
    from axiom_loop.vqc.hybrid import compile_hybrid
    if type(program) is not Program:
        raise ValueError('validated Program required')
    return compile_hybrid(program.width,program.gates,max_support=max_support)

def _apedp_gates(gates):
    """Lower to APEDP's nine-gate exact oracle, using parity identities.

    CCZ: 4abc = a+b+c-(a xor b)-(a xor c)-(b xor c)+(a xor b xor c).
    All parity scratch is restored; CCX is H(target) CCZ H(target).
    """
    out=[]
    for op,*q in gates:
        if op=='Y':
            a,=q;out.extend([('SDG',a),('X',a),('S',a)])
        elif op=='SWAP':
            a,b=q;out.extend([('CX',a,b),('CX',b,a),('CX',a,b)])
        elif op in ('CCX','CCZ'):
            a,b,c=q
            if op=='CCX':out.append(('H',c))
            out.extend([('T',a),('T',b),('T',c)])
            for i,j in ((a,b),(a,c),(b,c)):
                out.extend([('CX',i,j),('TDG',j),('CX',i,j)])
            out.extend([('CX',a,c),('CX',b,c),('T',c),('CX',b,c),('CX',a,c)])
            if op=='CCX':out.append(('H',c))
        else:out.append((op,*q))
        if len(out)>4096:raise ValueError('independent certificate lowered gate budget')
    return tuple(out)

def certify_small(program, max_support=4096):
    """Independent APEDP basis-probability cross-check, not general circuit proof."""
    if type(program) is not Program or program.width > 8:
        raise ValueError('independent certificate limited to 8 qubits')
    from apedp_dyn.nexus_qwp_r14 import exact_basis_probabilities
    from axiom_gtc.exact_frame_simulator import Cyclo
    masses, denom = _plan(program,max_support).exact_probabilities()
    lowered = _apedp_gates(program.gates)
    reference = exact_basis_probabilities(program.width,lowered)
    if len(reference) != len(masses) or any(a != Cyclo(c,e)*denom for a,(c,e) in zip(masses,reference)):
        raise ArithmeticError('independent APEDP probability mismatch')
    return {'method':'APEDP independent exact basis probabilities','scope':'terminal Z distribution only',
            'outcomes_verified':len(masses),'reference_gates':len(lowered),'program_sha256':program.digest,'status':'passed'}

def execute(program, *, shots=None, seed=0, batch=MAX_BATCH, max_support=4096, certify=False):
    import numpy as np
    if type(program) is not Program:
        raise ValueError('validated Program required')
    if shots is not None and type(shots) is not int:
        raise ValueError('shots must be an integer')
    if program.copies is not None and shots is not None and shots != program.copies:
        raise ValueError('declared stream count cannot be overridden')
    copies = program.copies if program.copies is not None else (1024 if shots is None else shots)
    if (type(copies) is not int or not 1 <= copies <= MAX_SLOTS//program.width or
        type(seed) is not int or not 0 <= seed < 2**64 or type(batch) is not int or not 1 <= batch <= MAX_BATCH or
        type(certify) is not bool):
        raise ValueError('execution budget, seed or certificate option')
    start = time.perf_counter(); plan = _plan(program,max_support); compiled = time.perf_counter()
    cert = certify_small(program,max_support) if certify else None
    verified = time.perf_counter()
    rng = np.random.default_rng(seed); digest = hashlib.sha256(); counts = Counter(); seen = 0; count_complete = True
    peak_output = 0
    for words in plan.stream(copies,rng,batch=batch):
        words = np.asarray(words,dtype='<u8'); seen += len(words)
        peak_output = max(peak_output,words.nbytes); digest.update(words.tobytes())
        if count_complete:
            unique, n = np.unique(words,return_counts=True)
            # Refuse an unbounded histogram rather than mislabeling a truncated one.
            if len(unique) > MAX_COUNTS or len(counts.keys() | set(map(int,unique))) > MAX_COUNTS:
                counts.clear(); count_complete = False
            else:
                counts.update({int(k):int(v) for k,v in zip(unique,n)})
    done = time.perf_counter()
    if seen != copies or (count_complete and sum(counts.values()) != copies):
        raise ArithmeticError('stream accounting mismatch')
    receipt = {'abi':ABI,'program_sha256':program.digest,'backend':'vqc-v4-cpu-exact',
               'semantics':'independent clean-state preparations; terminal Z simulation',
               'exactness':'exact supported model; sampled outcomes','physical_qpu':False,'gpu':False,
               'coherent_template_width':program.width,'component_sizes':list(plan.component_sizes),
               'modes':list(plan.modes),'shots':seen,'logical_slots_processed':seen*program.width,
               'globally_entangled_across_shots':False,'seed':seed,'batch':batch,'max_support':max_support,
               'output_sha256_le_u64':digest.hexdigest(),'output_bytes_hashed':seen*8,
               'max_output_batch_bytes':peak_output,'counts_complete':count_complete,
               'counts':{str(k):v for k,v in sorted(counts.items())} if count_complete else None,
               'certificate':cert,'verification_status':'independent-probabilities-passed' if cert else 'backend-executed',
               'compile_seconds':compiled-start,'certificate_seconds':verified-compiled,'stream_seconds':done-verified}
    # Deterministic identity excludes timing fields; a seed is not a hardware result.
    receipt['evidence_sha256'] = hashlib.sha256(canonical({k:v for k,v in receipt.items() if not k.endswith('_seconds')})).hexdigest()
    return receipt
