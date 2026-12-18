# Review: cand-2 vs incumbent cand-1

| project | incumbent solved | candidate solved | wins | losses | p (better) | p (worse) |
|---|---|---|---|---|---|---|
| nnps | 34 | 37 | 17 | 9 | 0.0843 | 0.962 |
| mag | 41 | 41 | 12 | 4 | 0.0384 | 0.989 |
| apedp | 3 | 2 | 0 | 1 | 1 | 0.5 |

## nnps: 17 won, 9 lost
- lost task 6: cost 84 -> 103; prompt `320210001010232`; answer `take3 evens`; wrong per hidden truth: False
- lost task 18: cost 600 -> 1001; prompt `421200002100232`; answer `neg diff rev odds`; wrong per hidden truth: False
- lost task 24: cost 13 -> 300; prompt `220200002100232`; answer `add1 mul2 drop2`; wrong per hidden truth: False
- lost task 33: cost 128 -> 642; prompt `000200002100022`; answer `cummax mul2`; wrong per hidden truth: False
- lost task 39: cost 162 -> 196; prompt `002200001100222`; answer `cumsum sort div2`; wrong per hidden truth: False
- won task 3: cost 4 -> 2; prompt `322200001100232`; answer `sub1 take2`; wrong per hidden truth: False
- won task 10: cost 743 -> 3; prompt `021201003100202`; answer `mul2 add1 mul3`; wrong per hidden truth: False
- won task 11: cost 178 -> 141; prompt `022200001100222`; answer `rotl neg`; wrong per hidden truth: False
- won task 12: cost 1001 -> 836; prompt `312010000100232`; answer `sort pos take2 rev`; wrong per hidden truth: True
- won task 13: cost 1001 -> 919; prompt `320200002100232`; answer `mul2 take3 cumsum`; wrong per hidden truth: False

## mag: 12 won, 4 lost
- lost task 0: cost 507 -> 801; prompt `+0.0,+0.0,+0.0,+0.6,+0.6,+0.6,+1.3,+1.3,+1.3`; answer `('*', ('+', '1', 'r'), ('+', '1', ('+', '1', '1')))`; wrong per hidden truth: False
- lost task 12: cost 59 -> 246; prompt `+0.0,-0.3,-0.7,-1.8,-2.0,-2.3,-3.8,-3.8,-4.0`; answer `('/', ('/', '1', ('+', 'r', 's')), 'r')`; wrong per hidden truth: False
- lost task 27: cost 70 -> 178; prompt `+0.0,+0.4,+1.0,+1.6,+1.7,+2.0,+3.5,+3.5,+3.6`; answer `('+', ('*', 'r', 'r'), ('+', 's', 's'))`; wrong per hidden truth: False
- lost task 37: cost 46 -> 115; prompt `+0.0,-0.1,-0.3,+0.0,-0.1,-0.3,+0.0,-0.1,-0.3`; answer `('/', '1', ('+', '1', ('+', '1', ('+', '1', 's'))))`; wrong per hidden truth: False
- won task 1: cost 169 -> 76; prompt `+0.0,+0.1,+0.3,+0.5,+0.6,+0.9,+1.1,+1.3,+1.6`; answer `('+', ('+', '1', 'r'), ('+', '1', ('*', 'r', 's')))`; wrong per hidden truth: False
- won task 3: cost 10 -> 1; prompt `+0.0,-0.3,-0.7,+1.0,+0.7,+0.3,+2.0,+1.7,+1.3`; answer `('/', 'r', ('+', '1', 's'))`; wrong per hidden truth: False
- won task 8: cost 4 -> 1; prompt `+0.0,+0.1,+0.3,+0.4,+0.5,+0.6,+0.9,+1.0,+1.1`; answer `('+', ('+', ('+', '1', '1'), 'r'), 's')`; wrong per hidden truth: False
- won task 9: cost 72 -> 2; prompt `+0.0,+0.3,+0.7,+2.8,+3.0,+3.3,+5.8,+5.8,+6.0`; answer `('*', ('*', ('+', 'r', 's'), 'r'), 'r')`; wrong per hidden truth: False
- won task 10: cost 103 -> 27; prompt `+0.0,+1.3,+2.7,+2.0,+3.3,+4.7,+4.0,+5.3,+6.7`; answer `('*', ('*', ('*', 'r', 'r'), 's'), ('+', '1', 's'))`; wrong per hidden truth: False

## apedp: 0 won, 1 lost
- lost task 12: cost 0 -> 1; prompt `c+0.0+0.1 r0.01,0.05 x`; answer `a`; wrong per hidden truth: False
