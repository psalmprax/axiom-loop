OPENQASM 3.0;
include "stdgates.inc";
qubit[2] q;
bit[2] c;
// One two-wire Grover iteration marking |11>.
// Global phase is retained, not simplified modulo global phase.
h q[0];
h q[1];
cz q[0], q[1];
h q[0];
h q[1];
x q[0];
x q[1];
cz q[0], q[1];
x q[0];
x q[1];
h q[0];
h q[1];
c = measure q;
