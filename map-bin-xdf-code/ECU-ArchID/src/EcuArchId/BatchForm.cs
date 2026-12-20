using System.Globalization;
using System.Text;

namespace EcuArchId.App;

/// <summary>Results for many files at once, with CSV export.</summary>
internal sealed class BatchForm : Form
{
    private readonly ListView _list = new() { Dock = DockStyle.Fill, View = View.Details, FullRowSelect = true, GridLines = true };
    private readonly ProgressBar _progress = new() { Dock = DockStyle.Bottom, Height = 6 };
    private readonly Label _status = new() { AutoSize = true, Location = new Point(10, 12) };
    private readonly List<(string Path, AnalysisResult Result)> _rows = [];

    public BatchForm(Analyzer analyzer, List<string> files, Func<string, Task> openOne)
    {
        Text = $"ตรวจหลายไฟล์ ({files.Count} ไฟล์)";
        Font = new Font("Segoe UI", 9F);
        ClientSize = new Size(860, 460);
        MinimumSize = new Size(600, 300);
        StartPosition = FormStartPosition.CenterParent;
        ShowIcon = false;

        foreach (var (t, w) in new[] { ("ไฟล์", 230), ("ขนาด", 70), ("CPU", 250), ("รุ่นย่อย", 120), ("%", 45), ("ภาษา Ghidra", 150) })
            _list.Columns.Add(t, w);
        _list.ItemActivate += async (_, _) =>
        {
            if (_list.SelectedItems.Count > 0 && _list.SelectedItems[0].Tag is string path) await openOne(path);
        };

        var bottom = new Panel { Dock = DockStyle.Bottom, Height = 40 };
        var export = new Button { Text = "บันทึก CSV...", Anchor = AnchorStyles.Right | AnchorStyles.Top };
        var close = new Button { Text = "ปิด", Anchor = AnchorStyles.Right | AnchorStyles.Top };
        export.SetBounds(ClientSize.Width - 200, 7, 100, 26);
        close.SetBounds(ClientSize.Width - 92, 7, 80, 26);
        export.Click += (_, _) => Export();
        close.Click += (_, _) => Close();
        bottom.Controls.AddRange([_status, export, close]);
        Controls.Add(_list);
        Controls.Add(_progress);
        Controls.Add(bottom);

        Shown += async (_, _) => await Run(analyzer, files);
    }

    private async Task Run(Analyzer analyzer, List<string> files)
    {
        _progress.Maximum = files.Count;
        foreach (var f in files)
        {
            if (IsDisposed) return;
            AnalysisResult r;
            try { r = await Task.Run(() => analyzer.AnalyzeFile(f)); }
            catch (Exception ex) when (ex is IOException or UnauthorizedAccessException) { _progress.Value++; continue; }
            _rows.Add((f, r));
            var b = r.Best;
            var item = new ListViewItem(Path.GetFileName(f)) { Tag = f, ToolTipText = f };
            item.SubItems.Add($"{r.FileSize / 1024.0:N0} KB");
            item.SubItems.Add(b?.Arch.Name ?? (r.Image.IsFirmwareLike ? "ไม่พบ" : r.Image.FormatName));
            item.SubItems.Add(b?.Variant ?? "");
            item.SubItems.Add(b == null ? "" : b.Confidence.ToString(CultureInfo.InvariantCulture));
            item.SubItems.Add(b?.GhidraLanguage ?? "");
            item.ForeColor = MainForm.ConfidenceColor(b?.Confidence ?? 0);
            _list.Items.Add(item);
            _progress.Value++;
            _status.Text = $"ตรวจแล้ว {_rows.Count}/{files.Count}  (ดับเบิลคลิกเพื่อดูไฟล์นั้น)";
        }
        _progress.Visible = false;
    }

    private void Export()
    {
        using var dlg = new SaveFileDialog { Filter = "CSV|*.csv", FileName = "ecu-archid.csv" };
        if (dlg.ShowDialog(this) != DialogResult.OK) return;
        static string Q(string s) => s.Contains(',') || s.Contains('"') ? "\"" + s.Replace("\"", "\"\"") + "\"" : s;
        var sb = new StringBuilder("file,size,format,cpu,variant,confidence,ghidra_language,base_address,sha256\n");
        foreach (var (path, r) in _rows)
        {
            var b = r.Best;
            sb.AppendLine(string.Join(",", Q(path), r.FileSize, Q(r.Image.FormatName), Q(b?.Arch.Name ?? ""), Q(b?.Variant ?? ""),
                b?.Confidence ?? 0, b?.GhidraLanguage ?? "", b?.BaseAddress is { } ba ? $"0x{ba:X}" : "", r.Sha256));
        }
        File.WriteAllText(dlg.FileName, sb.ToString(), new UTF8Encoding(true));
    }
}
