from pathlib import Path
import tempfile
from unittest.mock import patch

import numpy as np
import pytest

from axiom_loop.investigation import guided_checkpoint as C
from axiom_loop.investigation.guided_blind import train_guided_weights
from axiom_loop.training_checkpoint import TrainingInterrupted


def run(path, **kw):
    return train_guided_weights(seed=40401,n_traj=120,max_depth=10,steps=8,checkpoint=path,**kw)


def test_resume_weights_and_adam(tmp_path):
    a,b=tmp_path/"a",tmp_path/"b"
    expected=run(a)
    with pytest.raises(TrainingInterrupted):
        run(b,stop_after=3)
    assert C.load(b)[0]["step"]==3
    assert run(b,resume=True)==expected
    am,ag=C.load(a);bm,bg=C.load(b)
    assert am==bm
    for x,y in zip(ag,bg):
        assert C.array_digest(x)==C.array_digest(y)
    assert run(b,resume=True)==expected


def test_reject_changed_data_and_corruption(tmp_path):
    path=tmp_path/"ckpt"
    run(path)
    with pytest.raises(ValueError,match="identity"):
        train_guided_weights(seed=40402,n_traj=120,max_depth=10,steps=8,checkpoint=path,resume=True)
    with pytest.raises(ValueError,match="existence"):
        run(path)
    with pytest.raises(ValueError,match="existence"):
        run(tmp_path/"absent",resume=True)
    original=path.read_bytes()
    path.write_bytes(original[:-1])
    with pytest.raises(ValueError,match="length"):
        run(path,resume=True)
    path.write_bytes(original[:-1]+bytes([original[-1]^1]))
    with pytest.raises(ValueError,match="checksum"):
        run(path,resume=True)
    assert original!=path.read_bytes()


def test_resealed_negative_variance_cursor_and_identity(tmp_path):
    path=tmp_path/"ckpt"
    run(path)
    m, groups=C.load(path)
    groups[2][0][0,0]=-1
    C.save(path,m["identity"],m["step"],*groups)
    with pytest.raises(ValueError,match="array"):
        run(path,resume=True)
    groups[2][0][0,0]=0
    C.save(path,m["identity"],m["step"]+1,*groups)
    with pytest.raises(ValueError,match="cursor"):
        run(path,resume=True)
    m["identity"]["data_sha256"]="0"*64
    C.save(path,m["identity"],m["step"],*groups)
    with pytest.raises(ValueError,match="identity"):
        run(path,resume=True)


def test_atomic_fault_keeps_last_checkpoint(tmp_path):
    path=tmp_path/"ckpt"
    with pytest.raises(TrainingInterrupted):
        run(path,stop_after=3)
    original=path.read_bytes()
    with patch("axiom_loop.checkpoint_io.os.replace",side_effect=OSError("test")):
        with pytest.raises(OSError,match="test"):
            run(path,resume=True,checkpoint_every=1)
    assert path.read_bytes()==original
    assert len(run(path,resume=True))==6
