using System.Text;
using System.Text.RegularExpressions;

namespace EcuArchId;

/// <summary>Finds readable supplier names and chip/ECU part numbers. Shown as information only, never scored.</summary>
public static partial class VendorStrings
{
    private static readonly string[] Suppliers =
    [
        "BOSCH", "DENSO", "KEIHIN", "SIEMENS", "CONTINENTAL", "DELPHI", "MARELLI", "VISTEON", "HITACHI", "MITSUBISHI",
        "TRANSTRON", "SHINDENGEN", "MIKUNI", "INFINEON", "RENESAS", "FREESCALE", "MOTOROLA",
    ];

    // Chip and ECU part numbers in their real formats (a bare prefix like "R7F7" inside junk does not count).
    [GeneratedRegex(@"\b(R7F7\d{5}|UPD7[06]F\d{3,5}|76F00\d\d|SH7\d{3,4}|HO7\d{3}|R5F\w{4,}|TC1\d{3}|TC[23]\d{2}[A-Z]?|MPC5\d{2,4}|SPC5\d\w*|S9S12\w+|MC9S12\w+|C167\w*|ST10\w+|XC2\d{3}\w*|EDC1[5-7]\w*|MED(9|17)\w*|ME7\.\d\w*|ME17\w*|MG1\w+|MD1\w+|MDG1\w*|SIMOS\w*|PCR2\.\d)\b", RegexOptions.IgnoreCase)]
    private static partial Regex PartNumber();

    /// <summary>True when the text contains a chip or ECU part number (more telling than a supplier name).</summary>
    public static bool HasPartNumber(string text) => PartNumber().IsMatch(text);

    public static List<string> Find(byte[] data, int max = 16)
    {
        var found = new List<string>();
        var seen = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        var sb = new StringBuilder();
        for (var i = 0; i <= data.Length && found.Count < max; i++)
        {
            var c = i < data.Length ? data[i] : (byte)0;
            if (c is >= 0x20 and < 0x7F)
            {
                sb.Append((char)c);
                continue;
            }
            if (sb.Length >= 5)
            {
                var text = sb.ToString();
                var upper = text.ToUpperInvariant();
                if (Suppliers.Any(s => upper.Contains(s, StringComparison.Ordinal)) || PartNumber().IsMatch(text))
                {
                    var clean = text.Trim();
                    if (clean.Length > 60) clean = clean[..60] + "…";
                    if (seen.Add(clean)) found.Add($"0x{i - sb.Length:X6}: {clean}");
                }
            }
            sb.Clear();
        }
        return found;
    }
}
