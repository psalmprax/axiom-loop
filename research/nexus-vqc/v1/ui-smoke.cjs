const { chromium }=require('playwright');
(async()=>{
 const browser=await chromium.launch(process.env.CHROMIUM ? {executablePath:process.env.CHROMIUM,headless:true} : {headless:true});
 try {
 const root=process.env.VQC_URL||'http://127.0.0.1:8750';
 const page=await browser.newPage({viewport:{width:1440,height:1080}});
 const errors=[];page.on('pageerror',e=>errors.push(String(e)));
 await page.goto(root);await page.waitForFunction(()=>document.querySelector('#capacity').textContent==='10,000,000');
 const run=async(name)=>{await page.getByRole('button',{name,exact:true}).click();await page.waitForFunction(()=>document.querySelector('#message').textContent==='Operation complete')};
 await run('Allocate all slots');if(await page.locator('#active').textContent()!=='10,000,000')throw Error('allocation');
 await run('Prepare Bell pairs');await run('Endpoint Z');
 await page.getByRole('button',{name:'Last 64'}).click();await page.waitForFunction(()=>document.querySelector('#addresses').textContent.includes('9,999,999'));
 if(!(await page.locator('#addresses').textContent()).includes('Phi-'))throw Error('last page');
 await run('Measure Z');const r=JSON.parse(await page.locator('#result').textContent());if(r.parity_violations!==0||r.outcomes.reduce((a,b)=>a+b,0)!==5000000)throw Error('measurement');
 await run('Execute exact circuit');if(!JSON.parse(await page.locator('#result').textContent()).exact_basis_certificate)throw Error('exact');
 page.once('dialog',d=>d.accept());await run('Release');if(await page.locator('#active').textContent()!=='0')throw Error('release');
 if(errors.length)throw Error(errors.join('\n'));console.log(JSON.stringify({browser:'Chromium',capacity:10000000,bell_pairs:5000000,last_address:9999999,parity_violations:0,exact:true,release:true,page_errors:errors}));
 } finally {await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)});
