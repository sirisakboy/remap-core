// ECU ArchID cross-check: how well does Ghidra's own disassembler decode this file in the current language?
// Run headless after importing a raw binary with -processor <language>. Appends one CSV line per program.
//   arg0 = output CSV file
// Columns: file,language,seeds,linear_valid,linear_mean_run,linear_invalid_rate,flow_instructions,flow_errors,errors_per_k
//@category ECU-ArchID
import ghidra.app.cmd.disassemble.DisassembleCommand;
import ghidra.app.script.GhidraScript;
import ghidra.app.util.PseudoDisassembler;
import ghidra.app.util.PseudoInstruction;
import ghidra.program.model.address.Address;
import ghidra.program.model.address.AddressSet;
import ghidra.program.model.lang.Register;
import ghidra.program.model.listing.BookmarkManager;
import ghidra.program.model.listing.BookmarkType;
import ghidra.program.model.mem.MemoryBlock;
import ghidra.program.model.symbol.FlowType;

import java.io.FileWriter;
import java.io.PrintWriter;
import java.math.BigInteger;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;

public class ArchCheck extends GhidraScript {
    private static final int MAX_SEEDS = 300;
    private static final int LINEAR_LIMIT = 48;

    @Override
    public void run() throws Exception {
        String out = getScriptArgs()[0];
        // The imported file is the largest initialized block (some processor specs add uninitialized SFR/RAM blocks).
        MemoryBlock block = null;
        for (MemoryBlock b : currentProgram.getMemory().getBlocks()) {
            if (b.isInitialized() && (block == null || b.getSize() > block.getSize())) block = b;
        }
        if (block == null) throw new IllegalStateException("no initialized memory block");
        Address start = block.getStart();
        long size = block.getSize();
        int align = Math.max(1, currentProgram.getLanguage().getInstructionAlignment());

        // VLE languages decode PowerPC Book E until the vle context bit is set. Only VLE languages: classic
        // PowerPC languages also carry a vle register and must keep it at 0.
        Register vle = currentProgram.getRegister("vle");
        if (vle != null && currentProgram.getLanguageID().getIdAsString().contains("VLE")) {
            currentProgram.getProgramContext().setValue(vle, start, block.getEnd(), BigInteger.ONE);
        }

        byte[] bytes = new byte[(int) Math.min(size, Integer.MAX_VALUE)];
        block.getBytes(start, bytes);

        // Seeds: evenly spaced, aligned, skipping erased 256-byte blocks (all 0xFF or all 0x00).
        List<Long> seeds = new ArrayList<>();
        long step = Math.max(align, (size / MAX_SEEDS) / align * align);
        for (long off = 0; off < size && seeds.size() < MAX_SEEDS; off += step) {
            if (!erased(bytes, off)) seeds.add(off);
        }

        // 1) Linear decoding along fall-through.
        PseudoDisassembler pd = new PseudoDisassembler(currentProgram);
        int validStart = 0, invalidStops = 0;
        long runTotal = 0;
        for (long off : seeds) {
            Address a = start.add(off);
            int n = 0;
            boolean invalid = false;
            while (n < LINEAR_LIMIT) {
                PseudoInstruction ins;
                try {
                    ins = pd.disassemble(a);
                } catch (Exception e) {
                    ins = null;
                }
                if (ins == null) { invalid = true; break; }
                n++;
                FlowType ft = ins.getFlowType();
                if (ft.isTerminal() || (ft.isJump() && !ft.isConditional())) break;
                a = a.add(ins.getLength());
                if (!block.contains(a)) break;
            }
            if (n > 0) validStart++;
            if (invalid) invalidStops++;
            runTotal += n;
        }

        // 2) Ghidra's real disassembler following flow from the same seeds; count decode errors and conflicts.
        int tx = currentProgram.startTransaction("arch check");
        long instructions = 0, errors = 0;
        try {
            AddressSet restrict = new AddressSet(start, block.getEnd());
            for (long off : seeds) {
                if (monitor.isCancelled()) break;
                Address a = start.add(off);
                if (currentProgram.getListing().getInstructionContaining(a) != null) continue;
                DisassembleCommand cmd = new DisassembleCommand(a, restrict, true);
                cmd.enableCodeAnalysis(false);
                cmd.applyTo(currentProgram, monitor);
                if (currentProgram.getListing().getNumInstructions() > 150_000) break;
            }
            instructions = currentProgram.getListing().getNumInstructions();
            BookmarkManager bm = currentProgram.getBookmarkManager();
            errors = bm.getBookmarkCount(BookmarkType.ERROR);
        } finally {
            currentProgram.endTransaction(tx, false);
        }

        double perK = instructions == 0 ? 1000 : 1000.0 * errors / instructions;
        String line = String.format(java.util.Locale.ROOT, "\"%s\",%s,%d,%.3f,%.2f,%.3f,%d,%d,%.2f",
            currentProgram.getName().replace("\"", "'"), currentProgram.getLanguageID(), seeds.size(),
            seeds.isEmpty() ? 0 : (double) validStart / seeds.size(),
            seeds.isEmpty() ? 0 : (double) runTotal / seeds.size(),
            seeds.isEmpty() ? 0 : (double) invalidStops / seeds.size(),
            instructions, errors, perK);
        try (PrintWriter pw = new PrintWriter(new FileWriter(out, StandardCharsets.UTF_8, true))) {
            pw.println(line);
        }
        println(line);
    }

    private static boolean erased(byte[] b, long off) {
        long base = off / 256 * 256;
        int ff = 0, zero = 0, n = 0;
        for (long i = base; i < Math.min(b.length, base + 256); i++, n++) {
            if (b[(int) i] == (byte) 0xFF) ff++;
            else if (b[(int) i] == 0) zero++;
        }
        return n == 0 || ff >= n * 0.97 || zero >= n * 0.97;
    }
}
