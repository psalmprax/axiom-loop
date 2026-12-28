"""Sealed, CPU-only checkpoints for the actual shared GPT-NeoX trainer.

A hash seal detects accidental corruption, not an adversarial party able to
rewrite both the payload and its hash. Deserialization is weights-only. The
identity pins ordered examples, initial weights/config, code, runtime and
complete-step training schedule; no model promotion or ledger mutation occurs.
"""
from hashlib import sha256
import io
import json
import math
import os
from pathlib import Path
import platform
import random
import struct
import sys

import numpy as np

from .checkpoint_io import atomic_bytes

MAGIC = b'AXLOOP-TRAIN-CKPT\x01'
MAX_BYTES = 8 * 1024**3
ZERO_CHAIN = '0' * 64


class TrainingInterrupted(RuntimeError):
    """Explicit pause at a committed optimizer step; never a publishable result."""
    def __init__(self, step):
        self.step = step
        super().__init__(f'training paused at committed step {step}')


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def tensor_digest(state):
    import torch
    h = sha256()
    for key, tensor in sorted(state.items()):
        if not isinstance(tensor, torch.Tensor) or tensor.device.type != 'cpu':
            raise ValueError('CPU tensor state required')
        a = canonical([key, str(tensor.dtype), list(tensor.shape)])
        h.update(struct.pack('<Q', len(a))); h.update(a)
        raw = tensor.detach().contiguous().reshape(-1).view(torch.uint8).numpy().tobytes()
        h.update(struct.pack('<Q', len(raw))); h.update(raw)
    return h.hexdigest()


def identity(model, rows, *, steps, batch, lr, seed, threads):
    import torch
    import transformers
    from . import vocab
    for row in rows:
        if (not row or any(type(t) is not int or not 0 <= t < model.config.vocab_size for t in row)
            or len(row) > model.config.max_position_embeddings
            or not any(t in (vocab.SEP, vocab.BAG) for t in row[:-1])):
            raise ValueError('invalid ordered training sequence')
    root = Path(__file__).parent
    return {'version': 1, 'data_sha256': sha256(canonical(rows)).hexdigest(),
            'examples': len(rows), 'initial_model_sha256': tensor_digest(model.state_dict()),
            'config_sha256': sha256(canonical(model.config.to_dict())).hexdigest(),
            'steps': steps, 'batch': batch, 'lr': lr, 'seed': seed, 'threads': threads,
            'runtime': {'python': list(sys.version_info[:3]), 'torch': str(torch.__version__),
                        'transformers': str(transformers.__version__), 'numpy': str(np.__version__),
                        'device': 'cpu', 'machine': platform.machine(), 'cpu_capability': torch.backends.cpu.get_cpu_capability(),
                        'torch_build_sha256': sha256(torch.__config__.show().encode()).hexdigest(),
                        'interop_threads': torch.get_num_interop_threads(), 'mkldnn': torch.backends.mkldnn.enabled,
                        'deterministic_algorithms': torch.are_deterministic_algorithms_enabled(),
                        'matmul_precision': torch.get_float32_matmul_precision()},
            'code': {name: sha256((root/name).read_bytes()).hexdigest()
                     for name in ('model.py','training_checkpoint.py','checkpoint_io.py','vocab.py')}}


def advance_chain(prior, indices):
    return sha256(bytes.fromhex(prior) + canonical(indices)).hexdigest()


def sampler_at(ident, step):
    """Independent deterministic reconstruction of sampled row order/cursor."""
    rng = random.Random(ident['seed']); chain = ZERO_CHAIN
    for _ in range(step):
        indices = [rng.randrange(ident['examples']) for _ in range(ident['batch'])]
        chain = advance_chain(chain, indices)
    return rng.getstate(), chain


def _numpy_state():
    name, keys, pos, have, cached = np.random.get_state()
    return [name, keys.tolist(), int(pos), int(have), float(cached)]


def _decode_numpy(value):
    if not isinstance(value, list) or len(value) != 5:
        raise ValueError('invalid NumPy RNG state')
    name, keys, pos, have, cached = value
    if (name != 'MT19937' or not isinstance(keys, list) or len(keys) != 624
        or any(type(k) is not int or not 0 <= k < 2**32 for k in keys)
        or type(pos) is not int or not 0 <= pos <= 624 or type(have) is not int or have not in (0,1)
        or not isinstance(cached, (float,int)) or not math.isfinite(cached)):
        raise ValueError('invalid NumPy RNG state')
    return name, np.array(keys, dtype=np.uint32), pos, have, cached


def save(path, ident, model, opt, sched, rng, step, losses, chain, rows):
    import torch
    body = {'identity': ident, 'rows': rows, 'config': model.config.to_dict(),
            'step': step, 'losses': list(losses), 'sample_chain': chain,
            'model': model.state_dict(), 'optimizer': opt.state_dict(), 'scheduler': sched.state_dict(),
            'sampler_rng': rng.getstate(), 'python_rng': random.getstate(),
            'numpy_rng': _numpy_state(), 'torch_rng': torch.get_rng_state()}
    buf = io.BytesIO(); torch.save(body, buf); payload = buf.getvalue()
    if len(payload) > MAX_BYTES:
        raise ValueError('training checkpoint too large')
    atomic_bytes(path, MAGIC + struct.pack('<Q', len(payload)) + sha256(payload).digest() + payload)


def read(path):
    import torch
    try:
        with Path(path).open('rb') as f:
            if f.read(len(MAGIC)) != MAGIC:
                raise ValueError('bad training checkpoint magic')
            raw = f.read(8); expected = f.read(32)
            if len(raw) != 8 or len(expected) != 32:
                raise ValueError('truncated training checkpoint header')
            (n,) = struct.unpack('<Q', raw)
            if n > MAX_BYTES or os.fstat(f.fileno()).st_size != len(MAGIC)+40+n:
                raise ValueError('training checkpoint length mismatch')
            payload = f.read(n)
            if len(payload) != n or sha256(payload).digest() != expected:
                raise ValueError('training checkpoint checksum mismatch')
        return torch.load(io.BytesIO(payload), map_location='cpu', weights_only=True)
    except (OSError, EOFError, RuntimeError) as e:
        raise ValueError('unable to read training checkpoint') from e


def restore(path, ident, model, opt, sched, rng):
    import torch
    s = read(path)
    keys = {'identity','rows','config','step','losses','sample_chain','model','optimizer','scheduler',
            'sampler_rng','python_rng','numpy_rng','torch_rng'}
    if type(s) is not dict or set(s) != keys or canonical(s['identity']) != canonical(ident):
        raise ValueError('training checkpoint identity/schema mismatch')
    if (sha256(canonical(s['rows'])).hexdigest() != ident['data_sha256']
        or sha256(canonical(s['config'])).hexdigest() != ident['config_sha256']):
        raise ValueError('training checkpoint ordered data/config mismatch')
    step = s['step']; losses = s['losses']
    if (type(step) is not int or not 0 <= step <= ident['steps'] or type(losses) is not list
        or len(losses) != step or any(type(x) is not float or not math.isfinite(x) for x in losses)):
        raise ValueError('training checkpoint cursor/loss mismatch')
    expected_rng, expected_chain = sampler_at(ident, step)
    if s['sampler_rng'] != expected_rng or s['sample_chain'] != expected_chain:
        raise ValueError('training checkpoint sample order mismatch')
    random.Random().setstate(s['python_rng'])
    numpy_rng = _decode_numpy(s['numpy_rng'])
    torch.Generator(device='cpu').set_state(s['torch_rng'])
    saved_sched=s['scheduler']; saved_opt=s['optimizer']
    # Match the exact operation order used by LambdaLR, including rounding.
    expected_lr=ident['lr']*(min(1.0,(step+1)/30)*max(.1,1-step/ident['steps']))
    if (saved_sched.get('last_epoch') != step or saved_sched.get('_step_count') != step+1
        or saved_sched.get('base_lrs') != [ident['lr']] or saved_sched.get('_last_lr') != [expected_lr]):
        raise ValueError('training checkpoint scheduler cursor mismatch')
    current=model.state_dict(); supplied=s['model']
    if set(current)!=set(supplied):raise ValueError('training checkpoint model keys mismatch')
    for key,tensor in supplied.items():
        if (not isinstance(tensor,torch.Tensor) or tensor.shape!=current[key].shape or tensor.dtype!=current[key].dtype
            or (tensor.is_floating_point() and not torch.isfinite(tensor).all())):
            raise ValueError('training checkpoint model tensor mismatch')
    current_groups=opt.state_dict()['param_groups']; saved_groups=saved_opt['param_groups']
    if len(current_groups)!=len(saved_groups):raise ValueError('optimizer group mismatch')
    parameters={}
    for original,saved,live in zip(current_groups,saved_groups,opt.param_groups,strict=True):
        if ({k:v for k,v in original.items() if k!='lr'} != {k:v for k,v in saved.items() if k!='lr'}
            or saved['lr']!=expected_lr):raise ValueError('optimizer schedule/config mismatch')
        parameters.update(zip(saved['params'],live['params'],strict=True))
    slots=saved_opt['state']
    if set(slots)!=(set(parameters) if step else set()):raise ValueError('missing or unexpected optimizer state')
    for index,state in slots.items():
        param=parameters[index]
        if (set(state)!={'step','exp_avg','exp_avg_sq'} or not isinstance(state['step'],torch.Tensor)
            or state['step'].numel()!=1 or float(state['step'])!=step):raise ValueError('invalid optimizer cursor')
        for name in ('exp_avg','exp_avg_sq'):
            tensor=state[name]
            if (not isinstance(tensor,torch.Tensor) or tensor.shape!=param.shape or tensor.dtype!=param.dtype
                or not torch.isfinite(tensor).all()):raise ValueError('invalid optimizer tensor')
    model.load_state_dict(supplied, strict=True)
    opt.load_state_dict(saved_opt); sched.load_state_dict(saved_sched)
    if sched.get_last_lr() != [g['lr'] for g in opt.param_groups]:
        raise ValueError('optimizer/scheduler learning-rate mismatch')
    rng.setstate(s['sampler_rng']); random.setstate(s['python_rng'])
    np.random.set_state(numpy_rng); torch.set_rng_state(s['torch_rng'])
    return step, losses, s['sample_chain']
