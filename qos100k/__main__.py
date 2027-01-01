"""AXIOM-QOS: local virtual quantum machine service entry points."""
import argparse,sys
def main(argv=None):
    argv=list(sys.argv[1:]if argv is None else argv)
    if not argv or argv[0]in ('-h','--help'):
        print('AXIOM-QOS 100000-wire virtual machine R1\n'
              '  python -m qos100k jobs <args>         persistent measurement jobs\n'
              '  python -m qos100k observe <args>      persistent exact Pauli-observable jobs\n'
              '  python -m qos100k qec <args>          modeled protected-memory study\n'
              '  python -m qos100k hypergraph <file>   exact 100k connected non-Clifford benchmark\n'
              '  python -m qos100k stream <args>       compact 10M phase-chain jobs (Linux/WSL)\n'
              '  python -m qos100k --help\n'
              'Use jobs --help or observe --help for subcommands. Restricted exact backends; physical quantum hardware not provided.')
        return 0
    mode,*tail=argv
    if mode=='jobs':
        from .oslayer.__main__ import main as run
        return run(tail)
    if mode=='observe':
        from .hypergraph.observables import main as run
        return run(tail)
    if mode=='qec':
        from .qec.service import main as run
        return run(tail)
    if mode=='stream':
        from .stream10m.service import main as run
        return run(tail)
    if mode=='hypergraph' and len(tail)==1:
        from .hypergraph.benchmark import run
        run(tail[0]);return 0
    print('Unknown command or invalid arguments. See --help.',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
