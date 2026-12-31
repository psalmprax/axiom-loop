"""Independent live logical Pauli propagation through physical extraction gates."""
import stim
from logical import patch, require


def verify_live(src):
    """Strip input/output data SPAM. Check signed generator flows through all checks."""
    coords, data, _, _, _, logical = patch(3)
    stride = max(coords)+1
    wires = {i*stride+q for i in range(3) for q in data}
    fragment = stim.Circuit()
    for inst in src:
        if inst.name in ("OBSERVABLE_INCLUDE", "DETECTOR"):
            continue
        if inst.name in ("RX", "R", "M", "MX"):
            rest = [t for t in inst.targets_copy() if t.value not in wires]
            if rest:
                fragment.append(inst.name, rest)
        else:
            fragment.append(inst)

    def generator(j, b):
        p = stim.PauliString(fragment.num_qubits)
        for q in logical[b]:
            p[j*stride+q] = 1 if b == "x" else 3
        return p

    for j in range(3):
        for b in "xz":
            inp = generator(j,b)
            out = inp.copy()
            if (j,b) in ((0,"x"), (2,"z")):
                out *= generator(2-j,b)
            require(fragment.has_flow(stim.Flow(input=inp, output=out)), "signed flow failed")
