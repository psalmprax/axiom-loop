"""Externally anchored warm checkpoint reopening, with full R3 fallback."""
from pathlib import Path
import hashlib,sys
HERE=Path(__file__).parent
try:
 from .incremental_proof import certify,identity as proof_identity,digest,validate,metric,ProofRefusal
except ImportError:
 from incremental_proof import certify,identity as proof_identity,digest,validate,metric,ProofRefusal
R3=HERE.parent.parent/'qos-r3'/'optimizer'
sys.path.insert(0,str(R3))
from checkpoint_optimizer import verify_selection,engine_identity,semantics_identity
ANCHOR_VERSION='qos.checkpoint.external-anchor.v1'

def identity():
 return {'version':ANCHOR_VERSION,'implementation_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'proof_identity':proof_identity(),'r3_engine_identity':engine_identity(),'r3_semantics_identity':semantics_identity()}

def sealed_sha(path):
 p=Path(path)
 if not p.is_file():raise ProofRefusal('checkpoint file missing')
 wal=Path(str(p)+'-wal')
 if wal.exists()and wal.stat().st_size:raise ProofRefusal('checkpoint has unsealed WAL')
 s=p.stat();h=hashlib.sha256()
 with p.open('rb')as f:
  while True:
   x=f.read(4*1024*1024)
   if not x:break
   h.update(x)
 t=p.stat()
 if (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns)!=(t.st_dev,t.st_ino,t.st_size,t.st_mtime_ns)or(wal.exists()and wal.stat().st_size):raise ProofRefusal('checkpoint changed during fingerprint')
 return h.hexdigest(),s.st_size

def _pins(source,candidate,receipt):
 validate(source);validate(candidate)
 if type(receipt)is not dict or receipt.get('passed')is not True or receipt.get('engine_identity')!=engine_identity()or receipt.get('semantics')!=semantics_identity():raise ProofRefusal('checkpoint receipt engine/semantics mismatch')
 sh=digest(source);ch=digest(candidate)
 if receipt.get('source_sha256')!=sh or receipt.get('best_sha256')!=ch or receipt.get('source_metric')!=metric(source)or receipt.get('best_metric')!=metric(candidate):raise ProofRefusal('checkpoint source/candidate pin mismatch')
 return {'source_sha256':sh,'candidate_sha256':ch,'receipt_sha256':digest(receipt),'chain_head':receipt.get('chain_head'),'lineage':receipt.get('lineage'),'cursor':receipt.get('cursor'),'state':receipt.get('state'),'source_metric':metric(source),'candidate_metric':metric(candidate),'measure_sha256':digest(source['measure']),'qubits':source['qubits']}

def issue_anchor(source,candidate,receipt,db_path,*,certificate=None,trusted_certificate_sha256=None):
 pins=_pins(source,candidate,receipt);before=sealed_sha(db_path)
 # Always independently replay full R3 source selection and historical accepted
 # proofs when establishing new trust. Caller must store the resulting digest
 # in a separate trusted channel; the anchor never creates its own trust.
 if not verify_selection(source,candidate,receipt,db_path=db_path):raise ProofRefusal('full R3 checkpoint proof refused')
 if certificate is None or trusted_certificate_sha256 is None:
  certificate=certify(source,candidate)
 else:
  if digest(certificate)!=trusted_certificate_sha256 or certificate.get('passed')is not True or certificate.get('identity')!=proof_identity()or certificate.get('source_sha256')!=pins['source_sha256']or certificate.get('candidate_sha256')!=pins['candidate_sha256']:raise ProofRefusal('trusted certificate pin mismatch')
 after=sealed_sha(db_path)
 if before!=after:raise ProofRefusal('checkpoint bytes changed during full anchor issue')
 anchor={'version':ANCHOR_VERSION,'identity':identity(),'passed':True,**pins,'checkpoint_sha256':after[0],'checkpoint_bytes':after[1],'incremental_certificate_sha256':digest(certificate),'cold_verification':'full R3 independent source and accepted journal proofs plus exact R4 component certificate'}
 return {'anchor':anchor,'anchor_sha256':digest(anchor),'certificate':certificate}

def reopen(source,candidate,receipt,db_path,*,anchor=None,trusted_anchor_sha256=None):
 pins=_pins(source,candidate,receipt)
 if trusted_anchor_sha256 is None:
  # No trust supplied: never let an anchor certify itself.
  if not verify_selection(source,candidate,receipt,db_path=db_path):raise ProofRefusal('unanchored full proof refused')
  return {'passed':True,'mode':'full_unanchored',**pins,'anf_recomputed':True,'new_anf_work':None,'trusted_anchor_sha256':None,'scope':'full R3 proof replay; no warm trust claimed'}
 if type(trusted_anchor_sha256)is not str or len(trusted_anchor_sha256)!=64 or type(anchor)is not dict or digest(anchor)!=trusted_anchor_sha256:raise ProofRefusal('external anchor digest mismatch')
 if anchor.get('passed')is not True or anchor.get('version')!=ANCHOR_VERSION or anchor.get('identity')!=identity():raise ProofRefusal('external anchor version mismatch')
 for k,v in pins.items():
  if anchor.get(k)!=v:raise ProofRefusal('external anchor checkpoint/receipt/source pin mismatch')
 db_sha,size=sealed_sha(db_path)
 if anchor.get('checkpoint_sha256')!=db_sha or anchor.get('checkpoint_bytes')!=size:raise ProofRefusal('sealed checkpoint byte hash mismatch')
 return {'passed':True,'mode':'warm_external_anchor',**pins,'checkpoint_sha256':db_sha,'checkpoint_bytes':size,'anf_recomputed':False,'new_anf_work':0,'trusted_anchor_sha256':trusted_anchor_sha256,'incremental_certificate_sha256':anchor['incremental_certificate_sha256'],'scope':'exact external anchor match of previously fully verified sealed checkpoint, receipt, source/candidate/semantics; byte integrity checks only, no new ANF theorem claim'}
