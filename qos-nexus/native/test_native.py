import json,struct
from pathlib import Path
import pytest
from run_native import write_gate_tape,write_oracle,digest,run,ROOT,CAMPAIGN_ID,read_json
def circuit(gates):
 return {'version':'qos.circuit.v1','qubits':100000,'gates':gates,'measure':[]}
def test_gate_serialization(tmp_path):
 src=tmp_path/'in.json';dst=tmp_path/'out.bin';v=circuit([['CX',1,2],['CCX',4,5,6]])
 src.write_text(json.dumps(v));r=write_gate_tape(dst,src,digest(v))
 assert (r['gates'],r['ccx'])==(2,1) and dst.read_bytes()==struct.pack('<10I',100000,2,0,1,2,0,1,4,5,6)
 with pytest.raises(ValueError):write_gate_tape(dst,src,'0'*64)
@pytest.mark.parametrize('bad',[['T',1],['CCX',1,1,2],['CX',0,100000],['CX',True,2],['CX',2,2],['CCX',1,2]])
def test_gate_refusals(tmp_path,bad):
 src=tmp_path/'in.json';v=circuit([bad]);src.write_text(json.dumps(v))
 with pytest.raises(ValueError):write_gate_tape(tmp_path/'out.bin',src,digest(v))
def test_campaign_tamper(tmp_path):
 c=read_json(ROOT/'qos-nexus/campaign.json');assert c['problem_id']==CAMPAIGN_ID
 c['problem']['inputs']['qubits']=9999999;p=tmp_path/'bad.json';p.write_text(json.dumps(c))
 with pytest.raises(ValueError,match='wrong campaign'):run(tmp_path/'no.json',campaign=p)
 assert not (tmp_path/'no.json').exists()
def test_original_oracle_pin(tmp_path):
 p=ROOT/'qos100k/compiler/output/primary-blocks.json'
 with pytest.raises(ValueError):write_oracle(tmp_path/'out.bin',p,'0'*64)
