from compiler_audit import run,PINS,P,SRC
PRIMARY=dict(PINS,**{'v2-optimized':'22cf511a4bc9526cc7033405693cf12b140690b6bb5bf9bb6cf92f0ed1c583c6'})
HOLDOUT={'source':'41783a7a83d94258ddd3267668ac60103811998ee342461d030d8b18ea9d6078','optimized':'2ce5c87ec135c3ccb1ef6735c27a72b9bfefab5dcb8e5f63ed2c7c2c3dfbe7f1','strong':'3fe789c574164ce0e6540844bc91a900fd9cfaaf289cd07a5f53785ba20dc48d','v2-optimized':'c1072cc9ef72c4907b1c5c94a5aab7c9c467db18a191e6c98271170db729914e'}
for tag,pins in [('primary',PRIMARY),('heldout',HOLDOUT)]:
 r=run(SRC,P/f'compiler-{tag}-extended-independent.json',tag,pins)
 assert r['rows'][-1]['resources']['static_ccx']==r['block_partition']['rank_sum']
 print(tag,'V2 and heldout exact',flush=True)
