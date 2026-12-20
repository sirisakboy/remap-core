// Proves the signature database with Ghidra's own decoder: every pattern example whose architecture is
// verified with "ghidra" is disassembled in that language and must produce the expected mnemonic.
//   arg0 = path to signatures.json    arg1 = output markdown file
// Run headless with any dummy import, e.g.
//   analyzeHeadless <proj> verify -import dummy.bin -processor DATA:LE:64:default -noanalysis
//       -scriptPath tools/ghidra -postScript VerifySignatures.java src/EcuArchId.Core/Signatures/signatures.json docs/verify-ghidra.md -deleteProject
//@category ECU-ArchID
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import ghidra.app.script.GhidraScript;
import ghidra.app.util.PseudoDisassembler;
import ghidra.app.util.PseudoInstruction;
import ghidra.program.database.ProgramDB;
import ghidra.program.model.address.Address;
import ghidra.program.model.lang.Language;
import ghidra.program.model.lang.LanguageID;
import ghidra.program.model.lang.Register;
import ghidra.program.util.DefaultLanguageService;

import java.io.ByteArrayInputStream;
import java.io.FileWriter;
import java.io.PrintWriter;
import java.math.BigInteger;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Paths;

public class VerifySignatures extends GhidraScript {
    @Override
    public void run() throws Exception {
        String[] args = getScriptArgs();
        JsonObject db = JsonParser.parseString(Files.readString(Paths.get(args[0]), StandardCharsets.UTF_8)).getAsJsonObject();
        int ok = 0, bad = 0, skipped = 0;
        StringBuilder rows = new StringBuilder();
        for (JsonElement ae : db.getAsJsonArray("architectures")) {
            JsonObject arch = ae.getAsJsonObject();
            JsonObject verify = arch.getAsJsonObject("verify");
            String archTool = verify == null ? "" : verify.get("tool").getAsString();
            String archTarget = verify == null ? "" : verify.get("target").getAsString();
            String context = verify != null && verify.has("context") ? verify.get("context").getAsString() : null;
            for (String list : new String[] { "patterns", "markers" }) {
                if (!arch.has(list)) continue;
                for (JsonElement pe : arch.getAsJsonArray(list)) {
                    JsonObject p = pe.getAsJsonObject();
                    String target = p.has("verifyTarget") ? p.get("verifyTarget").getAsString() : archTarget;
                    boolean ghidra = p.has("verifyTarget") || archTool.equals("ghidra");
                    if (!ghidra) { skipped++; continue; }
                    String hex = (p.has("example") ? p.get("example") : p.get("bytes")).getAsString().replace(" ", "");
                    String expect = p.has("expect") ? p.get("expect").getAsString() : "";
                    String got = decode(target, hex, context);
                    boolean pass = !got.contains("<INVALID>") && got.toLowerCase().contains(expect.toLowerCase());
                    if (pass) ok++; else bad++;
                    rows.append(String.format("| %s | %s | `%s` | %s | %s | %s |%n", pass ? "OK" : "FAIL",
                        arch.get("id").getAsString(), hex, target, expect, got.replace("|", "/")));
                }
            }
        }
        try (PrintWriter out = new PrintWriter(new FileWriter(args[1], StandardCharsets.UTF_8))) {
            out.println("# Signature check with Ghidra");
            out.println();
            out.printf("Ghidra %s decoded every example byte string of the architectures verified with Ghidra.%n%n",
                ghidra.framework.Application.getApplicationVersion());
            out.printf("**%d OK, %d FAIL** (%d patterns belong to IDA-verified architectures, see verify-ida.md)%n%n", ok, bad, skipped);
            out.println("| Result | Arch | Bytes | Ghidra language | Expected | Ghidra says |");
            out.println("|:-|:-|:-|:-|:-|:-|");
            out.print(rows);
        }
        println("OK " + ok + " FAIL " + bad);
    }

    private String decode(String languageId, String hex, String context) {
        ProgramDB prog = null;
        try {
            Language lang = DefaultLanguageService.getLanguageService().getLanguage(new LanguageID(languageId));
            prog = new ProgramDB("verify", lang, lang.getDefaultCompilerSpec(), this);
            int tx = prog.startTransaction("verify");
            byte[] bytes = new byte[hex.length() / 2];
            for (int i = 0; i < bytes.length; i++) bytes[i] = (byte) Integer.parseInt(hex.substring(2 * i, 2 * i + 2), 16);
            byte[] buf = new byte[96];
            System.arraycopy(bytes, 0, buf, 0, bytes.length);
            Address a = prog.getAddressFactory().getDefaultAddressSpace().getAddress(0x1000);
            prog.getMemory().createInitializedBlock("m", a, new ByteArrayInputStream(buf), buf.length, monitor, false);
            if (context != null) {
                String[] kv = context.split("=");
                Register r = prog.getRegister(kv[0].trim());
                prog.getProgramContext().setValue(r, a, a.add(buf.length - 1), new BigInteger(kv[1].trim()));
            }
            PseudoDisassembler pd = new PseudoDisassembler(prog);
            StringBuilder sb = new StringBuilder();
            Address cur = a;
            int used = 0;
            while (used < bytes.length) {
                PseudoInstruction ins;
                try { ins = pd.disassemble(cur); } catch (Exception e) { ins = null; }
                if (ins == null) { sb.append("<INVALID>"); break; }
                if (sb.length() > 0) sb.append(" ; ");
                sb.append(ins.toString());
                used += ins.getLength();
                cur = cur.add(ins.getLength());
            }
            prog.endTransaction(tx, false);
            return sb.toString();
        } catch (Exception e) {
            return "<INVALID> " + e.getMessage();
        } finally {
            if (prog != null) prog.release(this);
        }
    }
}
