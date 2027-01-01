"""Role-bound signed evidence DAG. No claim of external institutional trust.

Trust roots are explicitly provided by a caller, and key custody is external.
The R2 harness uses fresh local ephemeral Ed25519 keys solely to test the
protocol; these signatures are not institutional attestations.
"""
from __future__ import annotations

import hashlib
import re
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from .contract import canonical_bytes,content_id,validate_problem,validate_candidate,validate_receipt

HEX64=re.compile(r"[0-9a-f]{64}\Z")
HEX40=re.compile(r"[0-9a-f]{40}\Z")
HEX128=re.compile(r"[0-9a-f]{128}\Z")
ROLES={"producer","verifier"}

def _hex(value, pattern, message):
    if type(value) is not str or pattern.fullmatch(value) is None:
        raise ValueError(message)
    return value

def pubhex(private:Ed25519PrivateKey)->str:
    return private.public_key().public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw).hex()

def key_id(public_hex:str)->str:
    return hashlib.sha256(bytes.fromhex(_hex(public_hex,HEX64,"public key"))).hexdigest()

def validate_policy(policy:dict)->dict:
    if type(policy) is not dict or set(policy)!={"schema","keys","purpose"} or policy["schema"]!="axiom-nexus-trust/1":
        raise ValueError("policy schema")
    if type(policy["purpose"]) is not str or not policy["purpose"] or type(policy["keys"]) is not list:
        raise ValueError("policy purpose/keys")
    seen=set();principals=set()
    for entry in policy["keys"]:
        if type(entry) is not dict or set(entry)!={"key_id","public_key","principal","role","repository","revision"}:
            raise ValueError("trust entry")
        public=entry["public_key"];asserted=entry["key_id"]
        if key_id(public)!=asserted or asserted in seen:
            raise ValueError("wrong or duplicate public key")
        seen.add(asserted)
        if entry["role"] not in ROLES or type(entry["repository"]) is not str or "/" not in entry["repository"]:
            raise ValueError("role/repository")
        _hex(entry["revision"],HEX40,"repository revision")
        principal=entry["principal"]
        if type(principal) is not str or not principal.strip() or principal.strip().casefold()!=principal:
            raise ValueError("canonical principal")
        if principal in principals:
            raise ValueError("principal alias or role duplication")
        principals.add(principal)
    if not seen:raise ValueError("empty trust policy")
    canonical_bytes(policy)
    return policy

def _body(kind,run,policy,signer,source,payload):
    if kind not in ROLES:raise ValueError("signature role")
    _hex(run,HEX64,"run identity")
    _hex(signer,HEX64,"signer identity")
    return {"schema":"axiom-nexus-attestation/1","kind":kind,"run_id":run,
            "policy_id":content_id(validate_policy(policy)),"key_id":signer,
            "source":source,"payload":payload}

def _signed(private,body):
    return {"body":body,"signature":private.sign(b"AXIOM-NEXUS/attestation/v1\0"+canonical_bytes(body)).hex()}

def sign_proposal(private,policy,run,problem,candidate,parents):
    p=validate_problem(problem);a=validate_candidate(candidate,p)
    payload={"problem_id":content_id(p),"candidate_id":content_id(a),"parent_receipt_ids":parents}
    body=_body("producer",run,policy,key_id(pubhex(private)),a["producer"],payload)
    return _signed(private,body)

def sign_verification(private,policy,run,problem,candidate,receipt,proposal_sig,parents):
    p=validate_problem(problem);a=validate_candidate(candidate,p);r=validate_receipt(receipt,p,a)
    payload={"problem_id":content_id(p),"candidate_id":content_id(a),"receipt_id":content_id(r),
             "proposal_attestation_id":content_id(proposal_sig),"parent_receipt_ids":parents,
             "status":r["status"]}
    body=_body("verifier",run,policy,key_id(pubhex(private)),r["verifier"],payload)
    return _signed(private,body)

def _check_envelope(sig,policy,run,kind,source,payload):
    if type(sig) is not dict or set(sig)!={"body","signature"} or type(sig["body"]) is not dict:
        raise ValueError("signature envelope")
    body=sig["body"];kid=body.get("key_id")
    entries={e["key_id"]:e for e in validate_policy(policy)["keys"]}
    e=entries.get(kid)
    if e is None or e["role"]!=kind or e["repository"]!=source["repository"] or e["revision"]!=source["revision"]:
        raise ValueError("unknown signer or wrong trusted role/source")
    expected=_body(kind,run,policy,kid,source,payload)
    if body!=expected:raise ValueError("signature context/body mismatch")
    signature=bytes.fromhex(_hex(sig["signature"],HEX128,"signature"))
    try:
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(e["public_key"])).verify(signature,b"AXIOM-NEXUS/attestation/v1\0"+canonical_bytes(body))
    except InvalidSignature as exc:
        raise ValueError("invalid signature") from exc
    return e

def _parents(node,p,a):
    parents=node["parent_receipt_ids"]
    if type(parents) is not list or any(type(x) is not str or HEX64.fullmatch(x) is None for x in parents) or len(set(parents))!=len(parents):
        raise ValueError("invalid or duplicate parent")
    inputs=p["inputs"]
    declared=inputs.get("parent_receipt_ids",[]) if type(inputs) is dict else []
    if declared!=parents:raise ValueError("parents differ from problem commitment")
    result=a["result"]
    if type(result) is dict and "parent_receipt_ids" in result and result["parent_receipt_ids"]!=parents:
        raise ValueError("parents differ from candidate commitment")
    return parents

def verify_graph(nodes:list,policy:dict,run:str)->dict:
    """Validate a topologically ordered, content-linked signed admission graph.

    A valid signature authenticates bytes under the supplied test or operational
    trust policy, not the truth of a scientific claim. Independent verification
    of source and theorem/measurement semantics is a separate prerequisite.
    """
    validate_policy(policy);_hex(run,HEX64,"run identity")
    if type(nodes) is not list or not nodes or len(nodes)>10000:raise ValueError("bounded graph")
    accepted=set();roots=0;edges=0
    for node in nodes:
        if type(node) is not dict or set(node)!={"problem","candidate","receipt","parent_receipt_ids","proposal_attestation","verification_attestation"}:
            raise ValueError("graph node schema")
        p=validate_problem(node["problem"]);a=validate_candidate(node["candidate"],p)
        r=validate_receipt(node["receipt"],p,a);rid=content_id(r)
        if rid in accepted or r["status"]!="pass":raise ValueError("duplicate or unadmitted receipt")
        parents=_parents(node,p,a)
        if any(x not in accepted for x in parents):raise ValueError("missing, forward or refused parent")
        roots+=int(not parents);edges+=len(parents)
        shared={"problem_id":content_id(p),"candidate_id":content_id(a),"parent_receipt_ids":parents}
        producer=_check_envelope(node["proposal_attestation"],policy,run,"producer",a["producer"],shared)
        verifier=_check_envelope(node["verification_attestation"],policy,run,"verifier",r["verifier"],
             {**shared,"receipt_id":rid,"proposal_attestation_id":content_id(node["proposal_attestation"]),"status":r["status"]})
        if producer["key_id"]==verifier["key_id"] or producer["principal"]==verifier["principal"] or producer["repository"]==verifier["repository"]:
            raise ValueError("nonindependent signature roles")
        accepted.add(rid)
    return {"verified":True,"nodes":len(nodes),"roots":roots,"edges":edges,
            "verified_signatures":2*len(nodes),"admitted_receipts":sorted(accepted),
            "scope":"signature and graph custody only; no external institutional identity or scientific proof claim"}
