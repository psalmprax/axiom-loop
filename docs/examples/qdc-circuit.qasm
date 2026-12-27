OPENQASM 3.0;
include "stdgates.inc";
qubit[5] q;
cx q[3], q[4];
ccx q[0], q[1], q[4];
ccx q[4], q[2], q[3];
ccx q[0], q[1], q[4];
ccx q[4], q[2], q[3];
cx q[3], q[4];
