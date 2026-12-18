import numpy as np
import pytest

from axiom_loop import model as M
from axiom_loop import vocab
from axiom_loop.domains import maggrav, nnps
from axiom_loop.serve import Client, Server, parse


@pytest.fixture(scope="module")
def trained():
    """A small model taught three fixed answers, one per domain."""
    data = [vocab.sequence("nnps", "012012012012012", [vocab.NNPS_IDS[1], vocab.NNPS_IDS[0], vocab.EOS]),
            vocab.sequence("mag", "+0.0,+1.0", maggrav.from_tree(("*", "r", "r"))),
            vocab.sequence("nnps", "111111111111111", [vocab.NNPS_IDS[5], vocab.EOS])]
    m, loss = M.train(M.build(1, hidden_size=64, num_hidden_layers=2, intermediate_size=128), data, steps=150,
                      batch=16, lr=3e-3)
    return m, loss


def test_native_engine_matches_torch():
    import torch
    m = M.build(2)
    s = M.Scorer(m)
    ids = vocab.prompt_ids("nnps", "012340123401234") + vocab.NNPS_IDS[:3]
    ref = m(torch.tensor([ids])).logits[0, -1].numpy()
    assert np.abs(s.logits(ids) - ref).max() < 1e-4
    p = s.dist(ids, vocab.NNPS_IDS)
    assert abs(p.sum() - 1) < 1e-12 and len(p) == 24
    s.close()


def test_training_learns_and_engine_decodes_it(trained):
    m, loss = trained
    assert loss < 0.1
    s = M.Scorer(m)
    out = M.greedy(s, vocab.prompt_ids("nnps", "012012012012012"), vocab.NNPS_IDS, 5)
    assert out == [vocab.NNPS_IDS[1], vocab.NNPS_IDS[0]]
    s.close()


def test_http_and_in_process_clients_agree(trained):
    m, _ = trained
    s = M.Scorer(m)
    local = Client(scorer=s)
    with Server(s) as srv:
        remote = Client(base_url=srv.url)
        for dom, prompt in [("nnps", "012012012012012"), ("mag", "+0.0,+1.0")]:
            assert remote.complete(dom, prompt, 3) == local.complete(dom, prompt, 3)
    assert local.complete("nnps", "012012012012012", 1) == ["sort rev"]
    assert local.complete("mag", "+0.0,+1.0", 1) == ["('*', 'r', 'r')"]
    s.close()


def test_client_and_server_refuse_bad_input():
    for url in ("http://example.com/v1", "http://127.0.0.1.example.com/v1", "ftp://127.0.0.1/v1"):
        with pytest.raises(ValueError):
            Client(base_url=url)
    Client(base_url="http://localhost:9/v1")
    Client(base_url="https://api.example.com/v1")
    with pytest.raises(ValueError):
        parse([{"role": "user", "content": "chess: e4"}])
    s = M.UniformScorer()
    with Server(s) as srv:
        import json
        import urllib.error
        import urllib.request
        req = urllib.request.Request(srv.url + "/chat/completions", data=b'{"messages": []}',
                                     headers={"Content-Type": "application/json"})
        with pytest.raises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(req)
        assert e.value.code == 400 and "user" in json.loads(e.value.read())["error"]["message"]
