"""Audit actual linked x86-64 PE EFI UART callback address materialization."""
import argparse,hashlib,json,re,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument("efi",type=Path);p.add_argument("out",type=Path);a=p.parse_args()
s=subprocess.check_output(["objdump","-d",str(a.efi)],text=True)
m=re.search(r"^\s*[0-9a-f]+ <nx_bridge_uart_step>:\n(.*?)(?=\n\s*[0-9a-f]+ <[^>]+>:\n|\Z)",s,re.M|re.S)
assert m,"native UART wrapper missing in linked PE"
body=m.group(1)
for symbol in ("nx_bridge_uart_send","nx_bridge_uart_recv"):
    hits=[line for line in body.splitlines() if f"<{symbol}>" in line]
    assert len(hits)==1 and re.search(r"\blea\b",hits[0]),(symbol,hits)
    assert not any(re.search(r"\bmov\b",line) and f"<{symbol}>" in line for line in s.splitlines()),f"callback address dereferenced: {symbol}"
assert re.search(r"\b(jmp|call)\s+.*<nx_bridge_step>",body)
assert re.search(r"\bcall\s+.*<nx_bridge_uart_step>",s)
r={"status":"passed","efi_sha256":hashlib.sha256(a.efi.read_bytes()).hexdigest(),"wrapper_disassembly":body.strip(),"callback_addresses_materialized_without_got_dereference":True}
a.out.write_text(json.dumps(r,indent=2)+"\n")
print("Linked PE UART callback address audit passed")
