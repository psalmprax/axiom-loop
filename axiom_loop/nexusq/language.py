"""Closed NEXUS-Q 0.1 grammar; no eval, host imports, or implicit cloning.

One clean register, constant bounded loops, exact gate calls, terminal Z readout.
Every repeat prepares a fresh independent register. No mid-circuit measurement.
"""
from dataclasses import dataclass
import hashlib
import json
import re

ABI = 'nexus-q/0.1'
MAX_SOURCE = 65536
MAX_WIDTH = 64
MAX_GATES = 4096
MAX_STEPS = 16384
MAX_SLOTS = 1_000_000_000
ARITY = {**dict.fromkeys(('H','S','SDG','X','Y','Z','T','TDG'), 1),
         **dict.fromkeys(('CX','CZ','SWAP'), 2), **dict.fromkeys(('CCX','CCZ'), 3)}
IDENT = re.compile(r'[A-Za-z_][A-Za-z_0-9]{0,63}\Z')
TOKEN = re.compile(r'//[^\n]*|\s+|->|\.\.|[A-Za-z_][A-Za-z_0-9]*|[0-9]+(?:_[0-9]+)*|[{}\[\]();=,]')
RESERVED = frozenset(('quantum','fn','bits','qubits','for','in','return','measure','repeat_independent','copies','execute_stream')) | ARITY.keys()

class CompileError(ValueError):
    pass

def canonical(data):
    return json.dumps(data, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('ascii')

@dataclass(frozen=True)
class Program:
    name: str
    width: int
    gates: tuple
    copies: int | None = None

    def __post_init__(self):
        if type(self.name) is not str or not IDENT.fullmatch(self.name) or self.name in RESERVED:
            raise CompileError('invalid program name')
        if type(self.width) is not int or not 1 <= self.width <= MAX_WIDTH:
            raise CompileError('register width must be 1..64')
        if type(self.gates) is not tuple or len(self.gates) > MAX_GATES:
            raise CompileError('gate budget or immutable IR')
        for gate in self.gates:
            if (type(gate) is not tuple or not gate or type(gate[0]) is not str or
                ARITY.get(gate[0]) != len(gate)-1 or
                any(type(q) is not int or not 0 <= q < self.width for q in gate[1:]) or
                len(set(gate[1:])) != len(gate)-1):
                raise CompileError('invalid gate, arity, index or aliased wires')
        if self.copies is not None and (type(self.copies) is not int or not 1 <= self.copies <= MAX_SLOTS // self.width):
            raise CompileError('independent preparation slot budget')

    def to_dict(self):
        return {'abi': ABI, 'name': self.name, 'width': self.width,
                'gates': [list(g) for g in self.gates], 'copies': self.copies,
                'initial_state': 'zero', 'measurement': 'terminal-z', 'bit_order': 'wire-0-lsb'}

    @property
    def digest(self):
        return hashlib.sha256(canonical(self.to_dict())).hexdigest()

    @classmethod
    def from_dict(cls, data):
        if type(data) is not dict or set(data) != {'abi','name','width','gates','copies','initial_state','measurement','bit_order'}:
            raise CompileError('IR schema')
        if (data['abi'], data['initial_state'], data['measurement'], data['bit_order']) != (ABI,'zero','terminal-z','wire-0-lsb'):
            raise CompileError('IR contract')
        gates = data['gates']
        if type(gates) is not list or len(gates) > MAX_GATES or any(type(g) is not list or len(g) not in (2,3,4) for g in gates):
            raise CompileError('IR gate list')
        return cls(data['name'], data['width'], tuple(tuple(g) for g in gates), data['copies'])

class Parser:
    def __init__(self, source):
        if type(source) is not str or len(source) > MAX_SOURCE or not source.isascii():
            raise CompileError('ASCII source budget')
        self.tokens = []
        pos = 0
        while pos < len(source):
            m = TOKEN.match(source, pos)
            if not m:
                raise CompileError(f'line {source.count(chr(10),0,pos)+1}: unexpected character')
            tok = m.group()
            if not (tok.isspace() or tok.startswith('//')):
                self.tokens.append(tok)
            pos = m.end()
        self.pos = 0
        self.reg = None
        self.width = 0

    def peek(self):
        return self.tokens[self.pos] if self.pos < len(self.tokens) else ''

    def take(self, expected=None):
        tok = self.peek()
        if not tok or (expected is not None and tok != expected):
            raise CompileError(f'token {self.pos+1}: expected {expected or "token"}, found {tok or "end of input"}')
        self.pos += 1
        return tok

    def accept(self, expected):
        if self.peek() == expected:
            self.take(expected)
            return True
        return False

    def name(self):
        tok = self.take()
        if not IDENT.fullmatch(tok) or tok in RESERVED:
            raise CompileError('expected nonreserved identifier')
        return tok

    def number(self):
        tok = self.take()
        if not re.fullmatch(r'[0-9]+(?:_[0-9]+)*',tok) or len(tok) > 24:
            raise CompileError('bounded integer required')
        return int(tok.replace('_',''))

    def gate(self, variables):
        op = self.take()
        if op not in ARITY:
            raise CompileError('unknown gate or unsupported statement: '+op)
        self.take('(')
        indices = []
        for k in range(ARITY[op]):
            if k:
                self.take(',')
            self.take(self.reg); self.take('[')
            i = self.take() if self.peek() in variables else self.number()
            if isinstance(i,int) and not 0 <= i < self.width:
                raise CompileError('wire index out of bounds')
            indices.append(i); self.take(']')
        self.take(')'); self.take(';')
        return ('gate',op,tuple(indices))

    def body(self, variables=frozenset(), depth=0):
        if depth > 4:
            raise CompileError('loop nesting budget')
        statements = []
        while self.peek() not in ('return','}', '') and self.peek() in ARITY.keys() | {'for'}:
            if self.accept('for'):
                var = self.name()
                if var == self.reg or var in variables:
                    raise CompileError('loop variable shadows an active name')
                self.take('in'); start = self.number(); self.take('..'); end = self.number()
                if not 0 <= start < end <= self.width:
                    raise CompileError('loop range must be nonempty and within register width')
                self.take('{'); inner = self.body(variables | {var}, depth+1); self.take('}')
                if not inner:
                    raise CompileError('empty loop')
                statements.append(('for',var,start,end,inner))
            else:
                statements.append(self.gate(variables))
        return statements

    def parse(self):
        self.take('quantum'); self.take('fn'); name = self.name(); self.take('('); self.take(')')
        result_width = None
        if self.accept('->'):
            self.take('bits'); self.take('['); result_width = self.number(); self.take(']')
        self.take('{'); self.reg = self.name(); self.take('='); self.take('qubits'); self.take('[')
        self.width = self.number(); self.take(']'); self.take('('); self.take(')'); self.take(';')
        if not 1 <= self.width <= MAX_WIDTH:
            raise CompileError('register width must be 1..64')
        body = self.body(); copies = None
        if self.accept('return'):
            self.take('measure'); self.take('('); self.take(self.reg); self.take(')'); self.take(';')
            if result_width != self.width:
                raise CompileError('bits return width must match measured register')
        else:
            ensemble = self.name()
            if ensemble == self.reg or result_width is not None:
                raise CompileError('independent stream consumes preparation, not a bits return')
            self.take('='); self.take('repeat_independent'); self.take('('); self.take(self.reg)
            self.take(','); self.take('copies'); self.take('='); copies = self.number(); self.take(')'); self.take(';')
            self.take('execute_stream'); self.take('('); self.take(ensemble); self.take(')'); self.take(';')
        self.take('}')
        if self.peek():
            raise CompileError('trailing statements or second function')
        gates = []; steps = 0
        def expand(stmts, env):
            nonlocal steps
            for s in stmts:
                steps += 1
                if steps > MAX_STEPS:
                    raise CompileError('loop expansion budget')
                if s[0] == 'gate':
                    gates.append((s[1],*(env[i] if isinstance(i,str) else i for i in s[2])))
                    if len(gates) > MAX_GATES:
                        raise CompileError('gate budget')
                else:
                    _, var, start, end, inner = s
                    for i in range(start,end):
                        expand(inner,{**env,var:i})
        expand(body,{})
        return Program(name,self.width,tuple(gates),copies)

def compile_source(source):
    return Parser(source).parse()
