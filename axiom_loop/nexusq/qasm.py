"""Strict OpenQASM 3 subset: one clean register, supported gates, final measure.
No external includes, classical control, parameters, mid-circuit measurement or reset.
"""
import re
from .language import Program, ARITY, MAX_SOURCE, MAX_GATES, CompileError


def export_qasm(program):
    if type(program) is not Program or program.copies is not None:
        raise CompileError('QASM export is one preparation, not a repeated stream')
    lines=['OPENQASM 3.0;','include "stdgates.inc";',f'qubit[{program.width}] q;',f'bit[{program.width}] c;']
    for op,*qs in program.gates:
        # The standard includes ccx, not cc z; use H/CCX/H exactly.
        if op=='CCZ':
            lines.extend([f'h q[{qs[2]}];','ccx '+', '.join(f'q[{i}]' for i in qs)+';',f'h q[{qs[2]}];'])
        else:lines.append(op.lower()+' '+', '.join(f'q[{i}]' for i in qs)+';')
    lines.append('c = measure q;')
    if len('\n'.join(lines))>MAX_SOURCE or len(lines)-5>MAX_GATES:raise CompileError('QASM export budget')
    return '\n'.join(lines)+'\n'


def import_qasm(text,name='qasm_import'):
    if type(text) is not str or len(text)>MAX_SOURCE or not text.isascii():raise CompileError('QASM source budget')
    body=re.sub(r'//[^\n]*','',text)
    stmts=body.split(';')
    if stmts[-1].strip():raise CompileError('missing semicolon')
    stmts=[x.strip() for x in stmts[:-1]]
    if len(stmts)<5 or len(stmts)>MAX_GATES+5 or stmts[0]!='OPENQASM 3.0' or stmts[1]!='include "stdgates.inc"':raise CompileError('unsupported QASM header or statement budget')
    q=re.fullmatch(r'qubit\s*\[\s*([0-9]{1,2})\s*\]\s+([A-Za-z_][A-Za-z0-9_]{0,63})',stmts[2])
    c=re.fullmatch(r'bit\s*\[\s*([0-9]{1,2})\s*\]\s+([A-Za-z_][A-Za-z0-9_]{0,63})',stmts[3])
    if q is None or c is None or q[1]!=c[1] or q[2]==c[2] or not re.fullmatch(re.escape(c[2])+r'\s*=\s*measure\s+'+re.escape(q[2]),stmts[-1]):raise CompileError('QASM register or terminal readout contract')
    width=int(q[1]);gates=[]
    for stmt in stmts[4:-1]:
        gate=re.fullmatch(r'([a-z]+)\s+(.+)',stmt)
        if gate is None:raise CompileError('unsupported QASM statement')
        op=gate[1].upper()
        if op not in ARITY or op=='CCZ':raise CompileError('unsupported QASM gate')
        args=[]
        for operand in gate[2].split(','):
            index=re.fullmatch(re.escape(q[2])+r'\s*\[\s*([0-9]{1,2})\s*\]',operand.strip())
            if index is None:raise CompileError('QASM wire reference')
            args.append(int(index[1]))
        gates.append((op,*args))
    return Program(name,width,tuple(gates))
