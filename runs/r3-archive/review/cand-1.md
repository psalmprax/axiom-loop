# Review: cand-1 vs incumbent uniform

| project | incumbent solved | candidate solved | wins | losses | p (better) | p (worse) |
|---|---|---|---|---|---|---|
| nnps | 25 | 34 | 33 | 1 | 2.04e-09 | 1 |
| mag | 32 | 41 | 39 | 1 | 3.73e-11 | 1 |
| apedp | 1 | 3 | 2 | 0 | 0.25 | 1 |

## nnps: 33 won, 1 lost
- lost task 27: cost 5 -> 8; prompt `020200002100102`; answer `mul2`; wrong per hidden truth: False
- won task 3: cost 111 -> 4; prompt `322200001100232`; answer `sub1 take2`; wrong per hidden truth: False
- won task 4: cost 8 -> 1; prompt `022200001100212`; answer `neg`; wrong per hidden truth: False
- won task 5: cost 5 -> 1; prompt `020200002100202`; answer `mul2`; wrong per hidden truth: False
- won task 6: cost 395 -> 84; prompt `320210001010232`; answer `take3 evens`; wrong per hidden truth: False
- won task 9: cost 8 -> 1; prompt `022200001100212`; answer `neg`; wrong per hidden truth: False

## mag: 39 won, 1 lost
- lost task 46: cost 17 -> 89; prompt `+0.0,+0.0,+0.0,+2.0,+2.0,+2.0,+4.0,+4.0,+4.0`; answer `('*', 'r', 'r')`; wrong per hidden truth: False
- won task 0: cost 801 -> 507; prompt `+0.0,+0.0,+0.0,+0.6,+0.6,+0.6,+1.3,+1.3,+1.3`; answer `('*', ('+', '1', 'r'), ('+', '1', ('+', '1', '1')))`; wrong per hidden truth: False
- won task 1: cost 801 -> 169; prompt `+0.0,+0.1,+0.3,+0.5,+0.6,+0.9,+1.1,+1.3,+1.6`; answer `('+', ('+', ('+', '1', 'r'), ('*', 'r', 's')), '1')`; wrong per hidden truth: False
- won task 2: cost 33 -> 1; prompt `+0.0,+0.2,+0.4,+0.0,+0.2,+0.4,+0.0,+0.2,+0.4`; answer `('+', ('+', '1', '1'), 's')`; wrong per hidden truth: False
- won task 3: cost 465 -> 10; prompt `+0.0,-0.3,-0.7,+1.0,+0.7,+0.3,+2.0,+1.7,+1.3`; answer `('/', 'r', ('+', '1', 's'))`; wrong per hidden truth: False
- won task 4: cost 82 -> 1; prompt `+0.0,+0.2,+0.9,+0.0,+0.2,+0.9,+0.0,+0.2,+0.9`; answer `('+', ('*', 's', 's'), '1')`; wrong per hidden truth: False

## apedp: 2 won, 0 lost
- won task 12: cost 1 -> 0; prompt `c+0.0+0.1 r0.01,0.05 x`; answer `a`; wrong per hidden truth: True
- won task 18: cost 1 -> 0; prompt `c+0.7+0.0 r0.49,0.65 l+0.0-0.0,0.60,0.49`; answer `-0.5 + 1.0/a`; wrong per hidden truth: True
