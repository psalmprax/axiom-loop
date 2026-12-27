"""Verify pinned source content without printing machine-specific paths."""
import importlib,hashlib
from pathlib import Path
PINNED={
 'axiom_loop.quantum.symbolic_reversible_designer':'b8aa2d801843d895757797a7472ee8e3979daa2c647024d900e3be217756de3c',
 'axiom_loop.quantum.symbolic_reversible_designer_r61':'d86eac3a767a9bf2804232cb55c50bb31e3322f1d31999aa951ca2c7387823f9',
 'axiom_loop.quantum.reversible_designer':'7e317b412d8fc1b1abe4744f8e49d71d5f91a3686846c52510001308369e75fe',
 'axiom_loop.quantum.virtual_portfolio':'988cb6d4239e580b27bb39d59a8f57d754a34cc1e56b32a9116b8ae47432fb85',
 'axiom_loop.quantum.model':'a20a204644ee62b190184820fc162781f6147391fe9531b8524c9779c44160be',
 'apedp_dyn.vqc_batch_verifier':'590b3ec9a577206f7452be74f08ae1ad6066bbb9f51c5f0311e75bff5e2c5007',
 'apedp_dyn.vqc_rewrite_verifier':'fd511efb19b9dd6765023be485f62acf4d780235df03af94acfc12693cefef7a',
 'apedp_dyn.vqc_exact_oracle':'04c27ef4fa137122ff2789a5025cc280fec0f09c267e75d272160a090848c156',
 'axiom_loop.quantum.reversible_designer_pipeline':'d9936f4d542e993c9e76aadade0224f5930cd5f8521062a2dd6769685708b0d6',
 'axiom_gtc.exact_batch_readout':'1539ca74d17c91ebfa20f1f5aad0597cf41b04482a2ddd89f95fa7408b5c93f9',
 'axiom_gtc.exact_frame_simulator':'601ca605bd3e220adea196eb5864751a9ddfd06a3251f747b0981784c337cb6a',
}
if __name__=='__main__':
 for name,want in PINNED.items():
  m=importlib.import_module(name);got=hashlib.sha256(Path(m.__file__).read_bytes()).hexdigest()
  if got!=want:raise SystemExit('Pinned source mismatch: '+name)
  print(name,'OK')
 print('All exact pinned source hashes match')
