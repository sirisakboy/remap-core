using System.Globalization;
using System.Numerics;
using System.Text;

namespace EcuArchId;

/// <summary>
/// A byte pattern with per-byte masks, written as hex in file order:
/// "XX" exact byte, "??" any byte, "X?" / "?X" nibble wildcard, "[VV/MM]" means (byte &amp; MM) == VV.
/// </summary>
public sealed class BytePattern
{
    private readonly byte[] _values;
    private readonly byte[] _masks;
    private readonly int _anchor;

    private BytePattern(string text, byte[] values, byte[] masks)
    {
        Text = text;
        _values = values;
        _masks = masks;
        _anchor = ChooseAnchor(values, masks);
    }

    public string Text { get; }
    public int Length => _values.Length;

    /// <summary>Number of fixed bits; a random byte string matches with probability 2^-FixedBits.</summary>
    public int FixedBits => _masks.Sum(m => BitOperations.PopCount(m));

    public byte Value(int i) => _values[i];
    public byte Mask(int i) => _masks[i];

    public static BytePattern Parse(string text)
    {
        var values = new List<byte>();
        var masks = new List<byte>();
        var s = text.Replace(" ", "", StringComparison.Ordinal);
        for (var i = 0; i < s.Length;)
        {
            if (s[i] == '[')
            {
                var end = s.IndexOf(']', i);
                if (end < 0) throw new FormatException($"Unclosed '[' in pattern \"{text}\"");
                var parts = s[(i + 1)..end].Split('/');
                if (parts.Length != 2) throw new FormatException($"Masked byte must be [VV/MM] in \"{text}\"");
                var mask = byte.Parse(parts[1], NumberStyles.HexNumber, CultureInfo.InvariantCulture);
                var value = byte.Parse(parts[0], NumberStyles.HexNumber, CultureInfo.InvariantCulture);
                if ((value & ~mask) != 0) throw new FormatException($"Value has bits outside its mask in \"{text}\"");
                values.Add(value);
                masks.Add(mask);
                i = end + 1;
                continue;
            }
            if (i + 1 >= s.Length) throw new FormatException($"Odd number of hex digits in pattern \"{text}\"");
            byte v = 0, m = 0;
            for (var n = 0; n < 2; n++)
            {
                var c = s[i + n];
                v <<= 4;
                m <<= 4;
                if (c == '?') continue;
                v |= (byte)Convert.ToInt32(c.ToString(), 16);
                m |= 0x0F;
            }
            values.Add(v);
            masks.Add(m);
            i += 2;
        }
        if (values.Count == 0) throw new FormatException("Empty pattern");
        return new BytePattern(text, values.ToArray(), masks.ToArray());
    }

    public static byte[] ParseHex(string hex)
    {
        hex = hex.Replace(" ", "", StringComparison.Ordinal);
        var bytes = new byte[hex.Length / 2];
        for (var i = 0; i < bytes.Length; i++)
            bytes[i] = byte.Parse(hex.AsSpan(2 * i, 2), NumberStyles.HexNumber, CultureInfo.InvariantCulture);
        return bytes;
    }

    public bool MatchAt(ReadOnlySpan<byte> data, int pos)
    {
        if (pos < 0 || pos + _values.Length > data.Length) return false;
        for (var i = 0; i < _values.Length; i++)
            if ((data[pos + i] & _masks[i]) != _values[i])
                return false;
        return true;
    }

    /// <summary>Calls <paramref name="onMatch"/> for every start offset where the pattern matches.</summary>
    public void ForEachMatch(ReadOnlySpan<byte> data, Action<int> onMatch)
    {
        if (_anchor >= 0)
        {
            var anchorByte = _values[_anchor];
            var from = 0;
            while (from < data.Length)
            {
                var idx = data[from..].IndexOf(anchorByte);
                if (idx < 0) break;
                var hit = from + idx;
                var start = hit - _anchor;
                if (MatchAt(data, start)) onMatch(start);
                from = hit + 1;
            }
            return;
        }
        var last = data.Length - _values.Length;
        for (var pos = 0; pos <= last; pos++)
            if (MatchAt(data, pos)) onMatch(pos);
    }

    /// <summary>Probability that a random position matches, given byte frequencies (sum to 1).</summary>
    public double MatchProbability(ReadOnlySpan<double> byteFreq)
    {
        var p = 1.0;
        for (var i = 0; i < _values.Length; i++)
        {
            if (_masks[i] == 0) continue;
            double q = 0;
            for (var b = 0; b < 256; b++)
                if ((b & _masks[i]) == _values[i]) q += byteFreq[b];
            p *= q;
        }
        return p;
    }

    public string Describe()
    {
        var sb = new StringBuilder();
        for (var i = 0; i < _values.Length; i++)
        {
            if (i > 0) sb.Append(' ');
            if (_masks[i] == 0xFF) sb.Append(_values[i].ToString("X2", CultureInfo.InvariantCulture));
            else if (_masks[i] == 0) sb.Append("??");
            else if (_masks[i] == 0xF0) sb.Append(((_values[i] >> 4) & 0xF).ToString("X", CultureInfo.InvariantCulture)).Append('?');
            else if (_masks[i] == 0x0F) sb.Append('?').Append((_values[i] & 0xF).ToString("X", CultureInfo.InvariantCulture));
            else sb.Append('[').Append(_values[i].ToString("X2", CultureInfo.InvariantCulture)).Append('/')
                    .Append(_masks[i].ToString("X2", CultureInfo.InvariantCulture)).Append(']');
        }
        return sb.ToString();
    }

    private static int ChooseAnchor(byte[] values, byte[] masks)
    {
        var best = -1;
        for (var i = 0; i < values.Length; i++)
        {
            if (masks[i] != 0xFF) continue;
            if (best < 0) best = i;
            // Prefer bytes that are rare in firmware padding.
            if (values[i] is not (0x00 or 0xFF))
                return i;
        }
        return best;
    }
}
