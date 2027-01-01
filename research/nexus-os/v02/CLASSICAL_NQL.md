# NEXUS-Q classical/scientific language, bounded native increment

The existing quantum grammar and compiler are unchanged. This additive
no_std Rust module implements a separate typed AST and evaluator for a
classical, exact arithmetic subset of the NEXUS-Q language (NQL here names
the project dialect, not a standardized language).

## Example

```text
classical fn scientific()->rat {
  let total:rat=rat(0,1);
  for i in 0..4 {
    total=total+rat(i,2);
  }
  if total>rat(2,1) { total=total/rat(3,1); }
  return total;
}
```

Returns exact 1/1. This is native bounded classical arithmetic, not
a physical qubit operation. The existing `quantum fn` path remains
separate and never coerces/clones classical variables into states.

## Grammar and semantics

```
program   ::= "classical" "fn" identifier "(" ")" "->" type "{" stmt* "return" expr ";" "}"
type      ::= "int" | "rat" | "bool" | "vec" "[" dim "]" | "mat" "[" dim "," dim "]"
stmt      ::= "let" identifier ":" type "=" expr ";"
            | identifier "=" expr ";"
            | "if" expr "{" stmt* "}" ["else" "{" stmt* "}"]
            | "for" identifier "in" integer ".." integer "{" stmt+ "}"
expr      ::= integer | "true" | "false" | identifier | "(" expr ")"
            | "-" expr | "!" expr | expr binary-op expr
            | "rat" "(" expr "," expr ")"
            | "vec" "(" expr ("," expr)* ")"
            | "mat" "(" dim "," dim "," expr ("," expr)* ")"
            | "dot" "(" expr "," expr ")"
            | "matmul" "(" expr "," expr ")"
            | "transpose" "(" expr ")"
            | "scale" "(" expr "," expr ")"
dim       ::= positive integer from 1 to 4
binary-op ::= "+" | "-" | "*" | "/" | "==" | "!=" | "<" | "<=" | ">" | ">=" | "&&" | "||"
```

Identifiers are ASCII, up to 64 characters, no reserved names or active-name
shadowing. Integer literals are decimal (optional interior digit underscores,
unary minus separate), at most 24 lexical bytes, fit positive signed i64.
The evaluator accepts negative i64 minimum when derived by exact subtraction,
but negating it overflows and refuses. ASCII source is at most 4096 bytes;
`//` line comments and ASCII whitespace are accepted. The grammar accepts
one zero-argument typed function and one terminal return, not calls to
user-defined functions, recursion, arbitrary imports, dynamic allocation or
a general POSIX application environment.

Ordinary precedence: OR, AND, equality, ordering, add/subtract,
multiply/divide, prefix unary. Binary operations are left associative.
Integer addition/subtraction/multiplication use checked signed i64, and
integer division produces exact rational result (not truncation). Rational
operations use checked i128 intermediates and normalized exact output
numerator i64 and denominator 1..i64::MAX. No floating point. A zero
denominator or unrepresentable result refuses; intermediate overflow may
refuse even when an algebraically reordered expression could fit. No implicit
int/rat mixing in binary operators; `rat(int,int)` constructs normalized rat.
Ordering is same scalar numeric type; boolean equality and logical operators
are allowed. AND/OR short-circuit. Both conditional branches are parsed and
statically typed, even when untaken; only selected branches execute, so
runtime overflow in a well-typed untaken branch does not cause failure.
`let` is a typed mutable local, assignment preserves its exact type; block
bindings do not escape or shadow active names. Loop index is immutable.
Loops are bounded nonempty constant half-open ranges within 0..64.

Vectors are 1×n rational values (n≤4). Matrices are 1..4 rows ×1..4 columns,
row major. Exact constructors accept int or rat entries; tensor add/subtract
require identical shapes; dot requires equal vectors, matmul compatible
matrices, transpose matrices, scale exact numeric scalar and tensor. No
broadcasting, indexing, determinant/eigenvalue/solver APIs, arbitrary tensor
ranks or symbolic theorem proving. The subset provides exact finite STEM
primitives; additional operators need independent semantics verification.

Bounded parser/evaluator: 128 expression nodes, 64 statements, 16 active
bindings, nesting depth≤8 (expression replay depth≤16), 4,096 execution-unit
budget. Tensor operations have at most 4×4 outputs and at most four scalar
products per entry. Over-budget source/AST/control flow refuses. This is
not general-purpose arbitrary-length language execution.

## Native ABI

```c
typedef struct { uint32_t tag, rows, cols, len;
                 int64_t num[16]; uint64_t den[16]; } NxClassical;
int nx_eval_classical(const uint8_t *src, uint32_t len, NxClassical *out);
```

272-byte descriptor. Tag1=int,2=rat,3=bool,4=vector,5=matrix. Scalar shape
1×1; bool 0 or1; active values reduced with positive denominator, unused
entries zero. Return zero success/nonzero refusal. No write on refusal;
kernel wrapper owns and validates readable source range and aligned writable
result buffer. This is not a user-pointer validation syscall. FS-loaded
programs are subject to the existing native FS's smaller per-file limit.
A separate host harness owns the panic handler; the production services
crate incorporates the module without another panic handler.

## Source-built independent evidence

Rust1.85.1 unit tests 3/3 pass. Built the actual freestanding
x86_64-unknown-none static archive and linked into a host C input/output
bridge (no allocator/OS calls inside evaluator). A Python Fraction oracle
independently generated and computed 318 accepted cases, 725 exact scalar
entries, across signed integer/rational math, conditions/loops, dot, scale,
matmul and transpose, with shapes up to4×4. All matched. 31 malformed, type,
overflow, division-by-zero, loop/AST/work and quantum-source refusal
controls returned failure leaving all 272 output bytes unchanged.

```sh
rustc --edition=2021 --test -O rust/classical_harness.rs -o classical-tests
./classical-tests
rustc --edition=2021 --target x86_64-unknown-none --crate-type staticlib \
 -C opt-level=s -C panic=abort -C code-model=large -C relocation-model=static \
 -C no-redzone=yes -C overflow-checks=yes rust/classical_harness.rs -o classical.a
gcc -O2 -Wall -Wextra -Werror -no-pie tools/classical_driver.c classical.a -o classical-driver
python tools/classical_reference.py ./classical-driver classical-reference.json
```

The host machine-code test is not a firmware boot, physical hardware or
VMware receipt. Actual guest integration and application dispatch are
separate acceptance steps owned by the kernel integration track.
