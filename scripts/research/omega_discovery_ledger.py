"""Generate compact deployment-neutral evidence ledger from R10 raw receipts."""
import argparse,hashlib,json
from pathlib import Path
from axiom_loop.research.omega_roadmap_controller import seal_receipts,verify_chain

def run(root):
    names=('science','tensors','charts','source-audit','revisions')
    files={k:root/f'omega-r10-{k}.json' for k in names}
    data={k:json.loads(p.read_bytes()) for k,p in files.items()}
    digests={k:hashlib.sha256(p.read_bytes()).hexdigest() for k,p in files.items()}
    s=data['science'];t=data['tensors'];a=data['source-audit'];c=data['charts'];r=data['revisions'];m=s['mathematics']
    def row(id,scope,sources,evidence):
        return {'id':id,'scope':scope,'evidence':{**evidence,'receipts':{files[k].name:digests[k] for k in sources}},'promotion':False}
    rows=[
        row('D01','exact',['science'],{'laws':m['exact_laws'],'generated_extrapolations':m['holdout_samples'],'wrong_laws_rejected':m['wrong_laws_rejected']}),
        row('D02','exact',['science'],{'dag_ops':{k:sum(x['ops'][k] for x in m['rows']) for k in ('expanded','greedy','search')}}),
        row('D03','exact',['science'],m['formal_verification']),
        row('D04','exact',['tensors','charts','source-audit'],{'actual_regions':len(t['rows']),'unique_tensors':t['unique_tensors'],'source_blocks_verified':a['regions'],'local_instructions_saved_vs_historical_r8':a['saved_ops_vs_r8_local_portfolio'],'full_decoder_spliced':False}),
        row('D05','exact',['tensors','charts'],{'basis_pairs_by_region':sum(x['basis_pairs'] for x in t['rows']),'accepted_pair_moves':sum(x['accepted_moves'] for x in t['rows']),'rank_reduction':sum(x['original_rank']-x['refined_rank'] for x in t['rows'])}),
        row('D06','exact',['science'],{'generated_nonlinear_equations':m['exact_laws'],'out_of_range_samples':m['holdout_samples']}),
        row('D07','offline_replay',['tensors','charts','revisions'],{'adaptive':c['policy_replay'],'train_only_revision':r['policy']}),
        row('D08','exact',['revisions'],{'scientific_revisions':len(r['equation_revisions']),'escalated_after_training_failure':sum(len(x['steps'])>1 for x in r['equation_revisions']),'nonfamily_control':r['nonfamily_control']}),
        row('D09','exact',['science'],{k:sum(x[k]['validated'] for x in s['transfer']) for k in ('transfer','no_prior','wrong_prior')}),
        row('D10','measured_cpu',['tensors'],{'benchmarks':t['cpu'],'actual_tensors_timed':2,'accelerator_hardware_tested':False}),
        row('D11','exact',['science'],{'certified':sum(x['certified'] for x in s['codes']['rows']),'known_steane':s['codes']['known_steane'],'rows':s['codes']['rows']}),
        row('D12','simulation',['science'],{'molecular_train':s['materials']['train'],'molecular_evaluation':s['materials']['evaluation'],'computed_target_rmse':s['materials']['rmse_g_mol'],'emt':s['materials']['emt'],'experimental_labels':False}),
        row('D13','simulation',['science'],s['control']),
        row('D14','simulation',['science'],s['law']),
        row('D15','simulation',['science'],{'trials':len(s['probe']['cases']),'active_isolated':sum(x['active_survivors']==1 for x in s['probe']['cases']),'uniform_isolated':sum(x['uniform_survivors']==1 for x in s['probe']['cases']),'true_retained':all(x['true_retained_active'] and x['true_retained_uniform'] for x in s['probe']['cases'])})]
    ledger=seal_receipts(rows);assert verify_chain(ledger,expected_tail=ledger['tail'])
    changed=json.loads(json.dumps(ledger));changed['records'][0]['evidence']['laws']+=1
    try:verify_chain(changed,expected_tail=ledger['tail'])
    except ValueError:pass
    else:raise AssertionError('mutated ledger accepted')
    (root/'omega-r10-ledger.json').write_text(json.dumps(ledger,indent=2)+'\n')
    print(ledger['tail'])

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('evidence_dir',type=Path);a=p.parse_args();run(a.evidence_dir)
