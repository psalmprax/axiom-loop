"""Read-only independent challenge to exact R9 inference semantics."""
from itertools import product
from collections import Counter
import json,time,statistics
from genesis import laws,infer,close_words
T=laws();triples=tuple(product(range(4),repeat=3))
def assoc(t):return all(t[4*t[4*a+b]+c]==t[4*a+t[4*b+c]] for a,b,c in triples)
# Independent tree enumeration: partition all 3492 labeled models; track exact
# path indices for each singleton. No R9 tree_costs function used.
def leaves(pool,trace=()):
 if len(pool)==1:yield pool[0],trace;return
 counts=[Counter(t[i] for t in pool) for i in range(16)]
 idx=min((i for i in range(16) if len(counts[i])>1),key=lambda i:(max(counts[i].values()),sum(v*v for v in counts[i].values()),i))
 for ans in counts[idx]:yield from leaves(tuple(t for t in pool if t[idx]==ans),trace+(idx,))
paths=list(leaves(T))
assert len(paths)==len(T)==3492
# Every one-cell change on an unqueried entry must be non-associative because
# the leaf has only one associative completion. Count independently.
mutations=0;bad=0;depth=Counter()
for table,trace in paths:
 depth[len(trace)]+=1
 for i in set(range(16))-set(trace):
  for val in range(4):
   if val==table[i]:continue
   cand=list(table);cand[i]=val;mutations+=1
   if not assoc(cand):bad+=1
assert bad==mutations
xor,log=infer(lambda a,b:a^b);unseen=sorted(set(range(16))-{i for i,_,_ in log})
count=0
for i in unseen:
 for val in range(4):
  if val==xor[i]:continue
  badtable=list(xor);badtable[i]=val
  prediction,trace=infer(lambda a,b:badtable[4*a+b])
  assert prediction==xor and tuple(badtable)!=prediction and not assoc(badtable)
  count+=1
# History dependence: same immediate observations for empty and one letter,
# but two letters give another observation. The representative closure never
# explores the distinguishing continuation.
def obs(word):return int(len(word)>=2)
reps,edges=close_words((),('a',),lambda w,a:w+(a,),obs)
pred=edges[edges[0,'a'],'a']
assert len(reps)==1 and obs(('a','a'))==1 and pred==0
result={'labeled_associative_tables':len(T),'independent_active_depth_histogram':sorted(depth.items()),'mean_queries':sum(len(t) for _,t in paths)/len(paths),'single_cell_unqueried_mutations':mutations,'all_invalid_associativity':bad,'xor_adversarial_mutations_that_pass_training_trace':count,'xor_unqueried_cells':unseen,'uniform_single_corruption_random_validation_detection':{'1':1/11,'3':3/11,'11':1.0},'history_counterexample':{'representatives':len(reps),'sequence':'aa','predicted_observation':pred,'actual_observation':obs(('a','a'))}}
print(json.dumps(result,indent=2))
