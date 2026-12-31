"""Actual CUDA-Q Logical P0 resource reconciliation on the remote-CX workload."""
import importlib.metadata
import json
import cudaq.logical as cql


@cql.program
def swap_route() -> tuple[bool,bool,bool]:
    q=cql.allocate(3,state=cql.types.zero,name="lanes")
    q[0],q[1]=cql.cx(q[0],q[1])
    q[1],q[0]=cql.cx(q[1],q[0])
    q[0],q[1]=cql.cx(q[0],q[1])
    q[1],q[2]=cql.cx(q[1],q[2])
    q[0],q[1]=cql.cx(q[0],q[1])
    q[1],q[0]=cql.cx(q[1],q[0])
    q[0],q[1]=cql.cx(q[0],q[1])
    return cql.measure_z(q[0]),cql.measure_z(q[1]),cql.measure_z(q[2])


@cql.program
def nexus_route() -> tuple[bool,bool,bool]:
    q=cql.allocate(3,state=cql.types.zero,name="lanes")
    q[1],q[2]=cql.cx(q[1],q[2])
    q[0],q[1]=cql.cx(q[0],q[1])
    q[1],q[2]=cql.cx(q[1],q[2])
    q[0],q[1]=cql.cx(q[0],q[1])
    return cql.measure_z(q[0]),cql.measure_z(q[1]),cql.measure_z(q[2])


def run():
    rows=[]
    for name,program,expected in [("swap",swap_route,7),("nexus",nexus_route,4)]:
        build=cql.compile(program)
        result=cql.estimate(build,tier=cql.estimate.Tier.LOGICAL)
        if (build.stage!=cql.stages.P0 or result.logical_qubits_peak!=3
                or result.actions.get("qlx_standard_cx")!=expected):
            raise ValueError("CUDA-Q Logical resource disagreement")
        rows.append(dict(route=name,logical_qubits=result.logical_qubits_peak,
                         actions=dict(result.actions)))
    return dict(version=importlib.metadata.version("cudaq-logical"),tier="P0 logical resource estimation",
                rows=rows,hardware=False,compiler_win_claim=False)


if __name__=="__main__":
    print(json.dumps(run(),indent=2))
