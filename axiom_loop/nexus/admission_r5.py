"""Transitive evidence admission at an independently pinned ledger snapshot.

A receipt being locally accepted does not make its upstream evidence accepted.
The graph is evaluated once per snapshot, in O(V+E) graph operations. This is
custody validation, not a proof of the scientific statements or authentication
of the caller supplying the external anchor.
"""
from __future__ import annotations

import hashlib
import json
from collections import deque
from pathlib import Path
import sqlite3
import tempfile

from . import contract as c
from .ledger import Ledger, LedgerError, canonical_json, content_id, _hash


def closure(nodes, sources, verdicts):
    """Return exact transitive admissibility, including late upstream refusals."""
    if set(nodes) != set(sources) or set(nodes) != set(verdicts):
        raise ValueError('incomplete evidence graph')
    remaining = {}
    children = {node: [] for node in nodes}
    for node in nodes:
        parents = sources[node]
        if len(set(parents)) != len(parents) or any(p not in nodes for p in parents):
            raise ValueError('duplicate or absent evidence parent')
        remaining[node] = len(parents)
        for p in parents:
            children[p].append(node)
    q = deque(sorted(n for n, rem in remaining.items() if not rem))
    accepted = {n: 'pass' in verdicts[n] and 'fail' not in verdicts[n] for n in nodes}
    visits = 0
    edges = 0
    while q:
        node = q.popleft()
        visits += 1
        for child in children[node]:
            edges += 1
            accepted[child] = accepted[child] and accepted[node]
            remaining[child] -= 1
            if not remaining[child]:
                q.append(child)
    if visits != len(nodes):
        raise ValueError('evidence graph cycle')
    return accepted, {'nodes': visits, 'edges': edges}


def audited_snapshot(path, expected_tip):
    """Use a read-only source and one SQLite-consistent backup, even under writes."""
    _hash(expected_tip, 'external tip')
    path = Path(path).resolve(strict=True)
    with tempfile.TemporaryDirectory() as temp:
        target = Path(temp) / 'snapshot.sqlite'
        source = sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)
        dest = sqlite3.connect(target)
        try:
            source.backup(dest)
        finally:
            dest.close(); source.close()
        with Ledger(target) as ledger:
            audit = ledger.audit(anchor=expected_tip)
            sources, verdicts, rows = {}, {}, {}
            for raw in ledger.db.execute('SELECT * FROM evidence'):
                row = dict(raw); eid = _hash(row['evidence_id']); body = json.loads(row['body'])
                if canonical_json(body) != row['body'] or content_id('axiom-nexus/evidence/v1', body) != eid or body['producer'] != row['producer']:
                    raise LedgerError('evidence identity mismatch')
                sources[eid] = [_hash(p) for p in body['sources']]
                verdicts[eid] = []
                rows[eid] = body
            for eid, reviewer, verdict in ledger.db.execute('SELECT evidence_id, reviewer, verdict FROM verifications'):
                if eid not in rows or reviewer == rows[eid]['producer'] or verdict not in ('pass','fail'):
                    raise LedgerError('invalid verdict binding')
                verdicts[eid].append(verdict)
            accepted, counts = closure(rows, sources, verdicts)
            units = {r['unit_id']:dict(r) for r in ledger.db.execute('SELECT * FROM units')}
            return {'audit':audit, 'counts':counts, 'accepted':accepted, 'rows':rows, 'units':units}


def _sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def verify_run(root, *, expected_tip, expected_manifest_sha, expected_report_sha):
    """Re-admit a published complete study run, without trusting worker reports alone.

    All three expected digests must come from an independently trusted release.
    No unreviewed output files, no missing parents, and no scientific promotion.
    """
    root = Path(root).resolve(strict=True)
    for h in (expected_tip, expected_manifest_sha, expected_report_sha): _hash(h)
    manifest_path = root / 'manifest.json'; report_path = root / 'report.json'
    if _sha(manifest_path) != expected_manifest_sha or _sha(report_path) != expected_report_sha:
        raise ValueError('pinned manifest/report changed')
    manifest = c.parse_json(manifest_path.read_bytes()); report = c.parse_json(report_path.read_bytes())
    if report['manifest_sha256'] != expected_manifest_sha or report['ledger_tip'] != expected_tip:
        raise ValueError('report link mismatch')
    snap = audited_snapshot(root / 'ledger.sqlite', expected_tip)
    if snap['audit'] != report['ledger_audit']:
        raise ValueError('ledger audit differs from report')
    ids = {int(i) for i in manifest['tracks']}
    if ids != set(snap['units']) or report['planned'] != len(ids) or report['completed'] != len(ids) or report['passed'] != len(ids) or report['failed'] != 0:
        raise ValueError('incomplete campaign')
    tracks = {r['unit_id']:r for r in report['tracks']}
    if len(tracks) != len(report['tracks']) or set(tracks) != ids:
        raise ValueError('report study coverage mismatch')
    artifacts = total_bytes = 0
    for uid in sorted(ids):
        unit = snap['units'][uid]; eid = unit['result_evidence']; report_row = tracks[uid]
        study_name = manifest['tracks'][str(uid)]
        if unit['state'] != 'done' or not snap['accepted'].get(eid, False):
            raise ValueError('study or ancestor not admitted')
        claim = snap['rows'][eid].get('claim')
        if claim != {'unit_id':uid,'fence':unit['fence'],'unit_content_id':unit['content_id']}:
            raise ValueError('study claim mismatch')
        if json.loads(unit['spec']) != {'study':study_name,'manifest':expected_manifest_sha}:
            raise ValueError('study plan mismatch')
        if 'dependencies' in manifest:
            parent_ids = manifest['dependencies'][str(uid)]
            if any(parent not in ids or parent == uid for parent in parent_ids) or len(set(parent_ids)) != len(parent_ids):
                raise ValueError('invalid planned dependencies')
            expected_parents = sorted(snap['units'][parent]['result_evidence'] for parent in parent_ids)
            if snap['rows'][eid]['sources'] != expected_parents:
                raise ValueError('detached study ancestry')
        body = snap['rows'][eid]['payload']
        if report_row['study'] != study_name or report_row['evidence_id'] != eid or report_row['check'] != body['check'] or body['unit_id'] != uid or body['study'] != study_name or body['result']['passed'] is not True:
            raise ValueError('report result mismatch')
        if (root / f'study-{uid}.json').read_bytes() != c.canonical_bytes({**body,'evidence_id':eid}):
            raise ValueError('study receipt differs from committed evidence')
        directory = root / 'study-artifacts' / study_name
        if directory.is_symlink() or not directory.resolve().is_relative_to(root):
            raise ValueError('unsafe artifact directory')
        found = {}
        for f in sorted(directory.rglob('*')):
            if f.is_symlink(): raise ValueError('symlink output')
            if f.is_file():
                found[f.relative_to(directory).as_posix()] = _sha(f)
                artifacts += 1; total_bytes += f.stat().st_size
        if found != body['artifact_outputs']:
            raise ValueError('study artifacts differ from committed evidence')
    return {'admitted_studies':len(ids),'artifacts':artifacts,'artifact_bytes':total_bytes,'graph':snap['counts'],'tip':expected_tip,'manifest_sha256':expected_manifest_sha,'report_sha256':expected_report_sha,'promoted':False}
