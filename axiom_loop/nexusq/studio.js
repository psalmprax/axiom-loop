'use strict';
const el=id=>document.getElementById(id);
const examples={bell:`quantum fn bell_pair() -> bits[2] {
    q = qubits[2]();
    H(q[0]);
    CX(q[0], q[1]);
    return measure(q);
}`,stream:`quantum fn biased_ghz() {
    q = qubits[40]();
    H(q[0]); T(q[0]); H(q[0]);
    for i in 1..40 { CX(q[0], q[i]); }
    ensemble = repeat_independent(q, copies = 250_000);
    execute_stream(ensemble);
}`,inverse:`quantum fn simplify() -> bits[2] {
    q = qubits[2]();
    H(q[0]); T(q[0]); TDG(q[0]); H(q[0]);
    X(q[1]); CX(q[1], q[0]);
    return measure(q);
}`};
el('source').value=examples.bell;
el('example').addEventListener('change',()=>{el('source').value=examples[el('example').value];el('shots').value='';el('certify').checked=el('example').value!=='stream';});
fetch('/api/v1/capabilities').then(r=>r.json()).then(c=>{el('backend').textContent=c.backend_dependency_available?'V4 CPU dependency available · ideal simulation':'AXIOM-GTC dependency unavailable';}).catch(()=>{el('backend').textContent='Backend unavailable';});
let json='';const buttons=['compile','optimize','run'];
for(const action of buttons)el(action).addEventListener('click',async()=>{
    buttons.forEach(b=>el(b).disabled=true);el('status').textContent='Processing…';el('metrics').hidden=true;el('histogram').hidden=true;el('copy').disabled=true;
    try {
        const body={action,source:el('source').value};
        if(action==='run'){if(el('shots').value!=='')body.shots=Number(el('shots').value);body.seed=Number(el('seed').value);body.certify=el('certify').checked;}
        const response=await fetch('/api/v1/job',{method:'POST',headers:{'Content-Type':'application/json','X-Nexus-Token':document.querySelector('meta[name=nexus-token]').content},body:JSON.stringify(body)});
        const result=await response.json();json=JSON.stringify(result,null,2);el('result').textContent=json;el('copy').disabled=false;
        if(!response.ok)throw new Error(result.error||'Request failed');
        if(action==='run'){
            el('width').textContent=result.coherent_template_width;el('slots').textContent=result.logical_slots_processed.toLocaleString();el('time').textContent=result.stream_seconds.toFixed(3)+' s';el('metrics').hidden=false;
            if(result.counts_complete){const entries=Object.entries(result.counts).sort((a,b)=>b[1]-a[1]).slice(0,12);el('bars').replaceChildren();for(const [word,n] of entries){const row=document.createElement('div');row.className='bar';const name=document.createElement('span');name.textContent=word;const progress=document.createElement('progress');progress.max=result.shots;progress.value=n;progress.setAttribute('aria-label','Outcome '+word);const val=document.createElement('span');val.textContent=(100*n/result.shots).toFixed(2)+'%';row.append(name,progress,val);el('bars').append(row);}el('histogram').hidden=false;}
        }
        el('status').textContent=action==='run'?'Execution completed. See receipt for verification scope.':action==='optimize'?'Exact cancellation proof replay passed.':'Typed IR compiled.';
    } catch(e){el('status').textContent=e.message;} finally{buttons.forEach(b=>el(b).disabled=false);}
});
el('copy').addEventListener('click',async()=>{try{await navigator.clipboard.writeText(json);el('status').textContent='Receipt copied.';}catch{el('status').textContent='Clipboard unavailable; select the JSON to copy.';}});
