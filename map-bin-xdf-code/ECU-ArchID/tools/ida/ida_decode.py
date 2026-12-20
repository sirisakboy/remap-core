# IDA batch helper: decodes example bytes placed every 16 bytes and appends one markdown row per case.
# ARGV: cases.tsv output.md   (cases.tsv lines: arch<TAB>hex<TAB>expected)
import idc, ida_ua, ida_bytes, ida_ida, ida_auto, ida_pro, ida_idp

cases_path, out_path = idc.ARGV[1], idc.ARGV[2]
with open(cases_path, encoding="utf-8-sig") as f:
    cases = [line.rstrip("\n").split("\t") for line in f if line.strip()]

ida_auto.auto_wait()
base = ida_ida.inf_get_min_ea()
proc = ida_idp.get_idp_name()
with open(out_path, "a", encoding="utf-8") as out:
    for i, (arch, hexs, want) in enumerate(cases):
        ea = base + i * 16
        n = len(hexs) // 2
        ida_bytes.del_items(ea, 0, 16)
        parts, used, cur, ok = [], 0, ea, True
        while used < n:
            length = ida_ua.create_insn(cur)
            if length <= 0:
                parts.append("<INVALID>")
                ok = False
                break
            parts.append(idc.generate_disasm_line(cur, 0).split(";")[0].strip())
            used += length
            cur += length
        got = " ; ".join(parts)
        ok = ok and want.lower() in got.lower()
        out.write("| %s | %s | `%s` | %s | %s | %s |\n" % ("OK" if ok else "FAIL", arch, hexs, proc, want, " ".join(got.split()).replace("|", "/")))
ida_pro.qexit(0)
