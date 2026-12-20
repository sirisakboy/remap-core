// Prints Ghidra's disassembly of the current program from offset arg0 (hex) for arg1 instructions into arg2.
//@category ECU-ArchID
import ghidra.app.script.GhidraScript;
import ghidra.app.util.PseudoDisassembler;
import ghidra.app.util.PseudoInstruction;
import ghidra.program.model.address.Address;
import java.io.FileWriter;
import java.io.PrintWriter;
import java.nio.charset.StandardCharsets;

public class ShowListing extends GhidraScript {
    @Override
    public void run() throws Exception {
        String[] a = getScriptArgs();
        ghidra.program.model.mem.MemoryBlock block = null;
        for (ghidra.program.model.mem.MemoryBlock b : currentProgram.getMemory().getBlocks()) {
            if (b.isInitialized() && (block == null || b.getSize() > block.getSize())) block = b;
        }
        Address cur = block.getStart().add(Long.parseLong(a[0], 16));
        int n = Integer.parseInt(a[1]);
        PseudoDisassembler pd = new PseudoDisassembler(currentProgram);
        try (PrintWriter out = new PrintWriter(new FileWriter(a[2], StandardCharsets.UTF_8, true))) {
            out.println("[" + currentProgram.getLanguageID() + " @ " + cur + "]");
            for (int i = 0; i < n; i++) {
                PseudoInstruction ins;
                try { ins = pd.disassemble(cur); } catch (Exception e) { ins = null; }
                if (ins == null) { out.println(cur + "  <invalid>"); break; }
                StringBuilder hex = new StringBuilder();
                for (byte b : ins.getBytes()) hex.append(String.format("%02X", b));
                out.printf("%s  %-12s %s%n", cur, hex, ins);
                cur = cur.add(ins.getLength());
            }
        }
    }
}