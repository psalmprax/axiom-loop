# Exact recursive DCE on latest faster replacement + rank donor

The canonical full-panel donor is `replacement-final.kmb` raw SHA256
`2215d4d58690692715f5d7bce75e6a94282fde468b0db29c89b904e651121054`.
It was rebuilt directly from the actual geometry-patched faster replacement
`05e6c6d14ceca3061e3f43f8103fc36b0fdd0bbe608a602ebf4c776e4d700be3`,
not by adjusting old donor offsets. Source stays unchanged.

First exact scan removed 924 disjoint paired classical XOR cancellations
(1,848 instructions) and 31,869 dead stores. Independent reverse verifier
confirmed all actual operands, terminators, guard push identities and
read/write intervals. On reduced stream, recursive reverse liveness
eliminated 641,400 further unread classical stores; independent forward
pending-write verifier confirmed no retained operation reads any changed
value before a retained unconditional overwrite and no pending value
survives exit. These independent proofs hold for arbitrary dirty initial
bits and all HMR outcomes. Exact rank/select composition maps both
certified deletion sets into original donor offsets, with inverse check,
and builder removed only classical set/toggle operations. All quantum
operands and HMR/guard bytes retained, register definitions unchanged.
Refeed exact recursive DCE, literal guard XOR and stronger immutable
bit-version canonical guard XOR scans all find zero remaining reductions.

889 qubits, 334,685 static T-like, reaction depth 39,595 unchanged.
64,208,244→63,533,127 instructions (-675,117, 1.05145%).
Paired 4,096 official-sampler rows across archived + fresh seeds report
0 value, phase, mask failures and exact all-Q, all-B and signed phase
digests. 512 fully dirty native rows additionally retain exact all-Q,
all-B and signed phase. Active T unchanged (1,368,621,406 in official panel).
Official active instructions 189,378,348,439→188,429,996,602
(-948,351,837, 0.50077%). No runtime speed claim; no full official
leaderboard score improvement from DCE itself.

The separately discovered constant-value no-op scan is not part of this
canonical binary or its full panel. Keep it separate until another
admission run if useful.
