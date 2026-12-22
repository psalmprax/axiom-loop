"""A research generation learns from two fresh problems per domain and its own practice."""
import random

import numpy as np

from .. import memory, rsi
from ..core import IntegrityError, Ledger, digest, file_digest
from ..domains import maggrav as mag, nnps
from . import policy, verify
from .cohort import baseline, checked, dump, load
from .controller import Controller
from .learning import Archive, Network


def practice(domain, level, index, rng, reserved):
    """Grow previously accepted programs or formulas, then regenerate observations."""
    mod = rsi.DOMAINS[domain]
    for _ in range(12):
        if not index.answers:
            return None
        a = rng.choice(index.answers)
        if domain == "nnps":
            length = min(verify.MAX_PROGRAM, level)
            a = a[:-1][:length]
            while len(a) < length:
                frag = rng.choice(index.macros) if index.macros and rng.random() < .6 else (rng.randrange(nnps.END),)
                a = (frag + a)[:length]
            a = a + (nnps.END,)
            task = nnps.dream(a, rng)
        else:
            target = min(verify.MAX_TREE, 2*level+1)
            if len(a) > target:
                a = (rng.randrange(3, 6),)
            while len(a) < target:
                a = (rng.randrange(3), *a, rng.choice((3, 4)))
            task = law_task(a, rng)
        if task is None:
            continue
        key = mod.novel_key(task)
        if key in reserved:
            continue
        visible = {k: v for k, v in task.items() if k != "hidden"}
        if verify.checker(domain, visible, True)(a) and verify.replay(domain, visible, a):
            reserved.add(key)
            return visible, a, key
    return None


def law_task(tokens, rng):
    """Exact measurements of a compositional hypothesis on the project grids."""
    au = mag._au()
    law = mag.to_tree(mag.to_answer(tokens))
    try:
        au.validate(law, verify.MAX_TREE)
    except ValueError:
        return None
    scale = mag.Q(rng.randint(11, 99), 10)
    if len({au.value(law, r, s) for r, s in mag.TRAIN_RS}) < 2:
        return None
    return {key: [mag._enc(o) for o in mag._rows(au, law, scale, grid, key)]
            for key, grid in (("train", mag.TRAIN_RS), ("holdout", mag.HOLD_RS))}


def train(snapshot, tasks, dev, reserved, seed, generations, budget, directory):
    rng = random.Random(seed)
    generator = np.random.default_rng(seed)
    archive = Archive(snapshot)
    anchors = list(archive.anchor["nnps"].elements())
    if not anchors:
        raise ValueError("the anchor needs NNPS examples")
    generator.shuffle(anchors)
    rehearsal = anchors[:max(1, len(anchors)//12)]
    networks = [Network(w, generator) for w in (48, 96, 160)]
    for net in networks:
        net.fit(anchors, generator, 400)
    code = policy.DEFAULT
    level = {d: 2 for d in tasks}
    history = []
    best = None
    controller = Controller(archive, networks[1], code)
    for gen in range(1, generations+1):
        progress = {}
        for d, mod in rsi.DOMAINS.items():
            accepted = rejected = 0
            for t in tasks[d][2*gen-2:2*gen]:
                result = controller.solve(d, t, budget[d])
                accepted += int(result.answer is not None)
                rejected += len(result.failures)
                archive.record(d, mod.prompt_text(t), result.answer, result.failures, result.route)
            made = practice(d, level[d], controller.index[d], rng, reserved[d])
            if made:
                t, a, key = made
                archive.record(d, mod.prompt_text(t), a, [], None)
            progress[d] = {"accepted": accepted, "negative_examples": rejected, "level": level[d],
                           "practice": key if made else None}
            if accepted == 2 and made:
                level[d] = min(25 if d == "nnps" else 15, level[d]+1)
            elif accepted == 0 or not made:
                level[d] = max(2, level[d]-1)
        if gen % 5 == 0 or gen == generations:
            archive.consolidate()
            # Mix a random anchor sample with recent verified discoveries.
            replay = rng.choices(anchors, k=512) + list(archive.recent["nnps"])
            losses, reverted = [], []
            for net in networks:
                old_w, old_v, old_loss = net.w.copy(), net.v.copy(), net.loss(rehearsal)
                net.fit(replay, generator, 32)
                if net.loss(rehearsal) > old_loss + .02:
                    net.w, net.v = old_w, old_v
                    reverted.append(len(net.v))
                losses.append(net.loss(rehearsal))
            # Architecture search trades token loss against inference width.
            winner = min(range(len(networks)), key=lambda i: losses[i] + len(networks[i].v)*.00025)
            best = networks[winner]
            controller = Controller(archive, best, code)
            progress["architecture"] = {"losses": losses, "width": len(best.v), "reverted": reverted}
        history.append(progress)
    # Evolve on one half of development and independently screen the emitted
    # instruction sequence on the other half. Nothing here sees the gate.
    changes = {}
    for d, mod in rsi.DOMAINS.items():
        split = len(dev[d])//2
        traces = []
        for t in dev[d][:split]:
            hit = controller.solve(d, t, budget[d]).answer
            if hit:
                traces.append(controller.trace(d, mod.prompt_text(t), hit))
        proposal = policy.isolated(d, traces, seed, controller.code[d])
        before = controller.code[d]
        def score():
            return sum(controller.solve(d, t, budget[d]).cost for t in dev[d][split:])
        original = score()
        controller.code[d] = proposal
        edited = score()
        if edited >= original:
            controller.code[d] = before
        changes[d] = {"proposal": proposal, "before": original, "after": edited, "taken": edited < original}
    directory.mkdir()
    dump(directory / "archive.json", archive.export())
    dump(directory / "policy.json", controller.code)
    dump(directory / "history.json", history)
    np.savez(directory / "net.npz", w=best.w, v=best.v)
    return {"changes": changes, "width": len(best.v), "evictions": archive.evictions,
            "generations": generations, "files": {p.name: file_digest(p) for p in directory.iterdir()}}


def restore(snapshot, directory, manifest):
    for name in ("archive.json", "policy.json", "history.json", "net.npz"):
        if file_digest(directory / name) != manifest["files"][name]:
            raise IntegrityError(f"changed candidate file {name}")
    archive = Archive.restore(snapshot, load(directory / "archive.json"))
    net = Network(manifest["width"], np.random.default_rng(0))
    with np.load(directory / "net.npz", allow_pickle=False) as data:
        net.w, net.v = data["w"], data["v"]
    return Controller(archive, net, load(directory / "policy.json"))


def fit_seed(args):
    run, data, out, seed = args
    seals = load(data / "seals.json")
    plan = checked(data, "plan.json", seals)
    _, folder, _, _, records = baseline(run)
    if records[-1]["hash"] != plan["ledger"]:
        raise IntegrityError("changed reference")
    dest = out / str(seed)
    dest.mkdir()
    led = Ledger(dest / "ledger.jsonl")
    led.append("start", {"seed": seed, "cohort": digest(seals), "source": plan["snapshot"]})
    reserved = checked(data, "reserved.json", seals)
    manifest = train(load(folder / memory.FILE), checked(data, f"train-{seed}.json", seals),
                     checked(data, f"dev-{seed}.json", seals), {d: set(v) for d, v in reserved.items()},
                     seed, plan["generations"], plan["budget"], dest / "candidate")
    led.append("freeze", manifest)
    return seed, manifest["width"]
