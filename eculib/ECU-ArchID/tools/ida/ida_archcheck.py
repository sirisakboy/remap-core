# IDA batch helper for ECU ArchID: how cleanly does this IDA processor module decode the loaded raw binary?
# Same method as tools/ghidra/ArchCheck.java: up to 300 evenly spaced seeds (erased 256-byte blocks skipped),
# IDA follows the code flow from each seed, then decode problems are counted per 1000 instructions.
# Compare a processor's rate with its rate on a byte-shuffled copy of the same file (tools/ida/run-crosscheck.ps1):
# dense instruction sets decode almost anything, so only the improvement over shuffled bytes means something.
# ARGV: output.csv [label]   (columns: file,processor,seeds,instructions,errors,errors_per_k)
import idc, ida_auto, ida_bytes, ida_ida, ida_idp, ida_loader, ida_nalt, ida_problems, ida_pro, ida_ua, idautils

MAX_SEEDS = 300
out_path = idc.ARGV[1]
label = idc.ARGV[2] if len(idc.ARGV) > 2 else None

ida_auto.auto_wait()
# Only the bytes that came from the input file (some loaders add RAM/SFR segments around them).
start = ida_loader.get_fileregion_ea(0)
if start == idc.BADADDR:
    start = ida_ida.inf_get_min_ea()
size = ida_nalt.retrieve_input_file_size()
end = start + size
align = 1
proc = ida_idp.get_idp_name()
if proc in ("nec850", "sh3", "sh3b", "fr", "h8", "h8s300", "m32r"):
    align = 2
elif proc in ("arm", "armb", "ppc", "mipsb", "mipsl"):
    align = 4


def erased(off):
    base = start + off // 256 * 256
    n = min(256, end - base)
    data = ida_bytes.get_bytes(base, n) or b""
    if not data:
        return True
    return data.count(0xFF) >= len(data) * 0.97 or data.count(0) >= len(data) * 0.97


step = max(align, (size // MAX_SEEDS) // align * align)
seeds = [off for off in range(0, size, step) if not erased(off)][:MAX_SEEDS]
for off in seeds:
    ea = start + off
    if ida_bytes.is_code(ida_bytes.get_flags(ea)):
        continue
    if ida_ua.create_insn(ea) > 0:
        ida_auto.auto_make_code(ea)
ida_auto.auto_wait()

instructions = sum(1 for h in idautils.Heads(start, end) if ida_bytes.is_code(ida_bytes.get_flags(h)))
errors = 0
# Flow that leaves the file is not counted: a partial dump legitimately calls code outside it.
for kind in (ida_problems.PR_DISASM, ida_problems.PR_HEAD):
    ea = ida_problems.get_problem(kind, 0)
    while ea != idc.BADADDR:
        errors += 1
        ea = ida_problems.get_problem(kind, ea + 1)

per_k = 1000.0 if instructions == 0 else 1000.0 * errors / instructions
with open(out_path, "a", encoding="utf-8") as f:
    f.write('"%s",%s,%d,%d,%d,%.2f\n' % (ida_nalt.get_root_filename(), label or proc, len(seeds), instructions, errors, per_k))
ida_pro.qexit(0)
