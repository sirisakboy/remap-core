using System.Globalization;
using System.Text;

namespace EcuArchId.App;

/// <summary>
/// The whole program in one small window: drop a file, read the answer. Details open in separate dialogs.
/// </summary>
internal sealed class MainForm : Form
{
    internal const string PcbNote = "ต้องการความแม่นยำ 100%: เปิดดู PCB (ผ่า/ถอดกรอบกล่อง ECU ถ้าเป็นรถยนต์) แล้วอ่านรหัสบนตัวชิป CPU";

    private readonly Analyzer _analyzer = new();
    private readonly string[] _startupArgs;
    private AnalysisResult? _result;
    private string? _path;
    private GhidraBridge? _ghidra;

    private readonly TextBox _file = new();
    private readonly Button _browse = new();
    private readonly ListView _list = new();
    private readonly ProgressBar _bar = new();
    private readonly Label _barText = new();
    private readonly Label _time = new();
    private readonly Button _rescan = new();
    private readonly Button _details = new();
    private readonly Button _ghidraOpen = new();
    private readonly Button _copy = new();
    private readonly Button _multi = new();
    private readonly Button _about = new();
    private readonly Button _exit = new();

    public MainForm(string[] args)
    {
        _startupArgs = args;
        InitializeComponent();
        ShowEmpty();
    }

    private void InitializeComponent()
    {
        SuspendLayout();
        AutoScaleDimensions = new SizeF(7F, 15F);
        AutoScaleMode = AutoScaleMode.Font;
        Font = new Font("Segoe UI", 9F);
        ClientSize = new Size(640, 360);
        FormBorderStyle = FormBorderStyle.FixedSingle;
        MaximizeBox = false;
        StartPosition = FormStartPosition.CenterScreen;
        Text = "ECU ArchID 1.0";
        AllowDrop = true;

        var lblFile = new Label { Text = "ไฟล์:", AutoSize = true, Location = new Point(12, 15) };
        _file.SetBounds(50, 12, 432, 23);
        _file.ReadOnly = true;
        _file.BackColor = SystemColors.Window;
        _browse.SetBounds(486, 11, 34, 25);
        _browse.Text = "...";

        var group = new GroupBox { Text = "ผลการตรวจ", Location = new Point(12, 42), Size = new Size(508, 262) };
        _list.SetBounds(10, 20, 488, 232);
        _list.View = View.Details;
        _list.FullRowSelect = true;
        _list.GridLines = true;
        _list.HeaderStyle = ColumnHeaderStyle.None;
        _list.MultiSelect = false;
        _list.Columns.Add("", 112);
        _list.Columns.Add("", 370);
        group.Controls.Add(_list);

        var lblConf = new Label { Text = "ความมั่นใจ:", AutoSize = true, Location = new Point(12, 316) };
        _bar.SetBounds(80, 313, 380, 18);
        _barText.SetBounds(466, 314, 54, 18);
        _barText.Font = new Font(Font, FontStyle.Bold);

        var note = new Label { Text = PcbNote, AutoSize = false, Location = new Point(12, 338), Size = new Size(616, 16), ForeColor = SystemColors.GrayText };

        var x = 530;
        var buttons = new (Button Button, string Text, int Y)[]
        {
            (_rescan, "ตรวจใหม่", 11), (_details, "รายละเอียด...", 43), (_ghidraOpen, "เปิดใน Ghidra", 75), (_copy, "คัดลอกผล", 107),
            (_multi, "หลายไฟล์...", 155), (_about, "เกี่ยวกับ", 247), (_exit, "ออก", 279),
        };
        foreach (var (b, text, y) in buttons)
        {
            b.Text = text;
            b.SetBounds(x, y, 98, 27);
            Controls.Add(b);
        }
        _time.SetBounds(530, 314, 98, 18);
        _time.TextAlign = ContentAlignment.MiddleRight;
        _time.ForeColor = SystemColors.GrayText;

        Controls.AddRange([lblFile, _file, _browse, group, lblConf, _bar, _barText, _time, note]);

        _browse.Click += async (_, _) => await BrowseFile();
        _rescan.Click += async (_, _) => { if (_path != null) await Analyze(_path); };
        _details.Click += (_, _) => { if (_result != null) new DetailsForm(_result, _path!, () => _ghidra ??= GhidraBridge.Locate()).Show(this); };
        _ghidraOpen.Click += async (_, _) => await OpenInGhidra();
        _copy.Click += (_, _) => CopyResult();
        _multi.Click += async (_, _) => await PickFolder();
        _about.Click += (_, _) => ShowAbout();
        _exit.Click += (_, _) => Close();
        DragEnter += (_, e) => e.Effect = e.Data?.GetDataPresent(DataFormats.FileDrop) == true ? DragDropEffects.Copy : DragDropEffects.None;
        DragDrop += async (_, e) => { if (e.Data?.GetData(DataFormats.FileDrop) is string[] p) await Open(p); };
        Shown += async (_, _) => { if (_startupArgs.Length > 0) await Open(_startupArgs); };
        ResumeLayout(false);
        PerformLayout();
    }

    // ───────────────────────── Open / analyze ─────────────────────────

    private async Task Open(string[] paths)
    {
        var files = new List<string>();
        foreach (var p in paths)
        {
            if (Directory.Exists(p)) files.AddRange(Directory.EnumerateFiles(p, "*", SearchOption.AllDirectories).Order(StringComparer.OrdinalIgnoreCase));
            else if (File.Exists(p)) files.Add(p);
        }
        if (files.Count == 1) await Analyze(files[0]);
        else if (files.Count > 1) new BatchForm(_analyzer, files, async f => await Analyze(f)).Show(this);
    }

    private async Task BrowseFile()
    {
        using var dlg = new OpenFileDialog
        {
            Title = "เลือกไฟล์เฟิร์มแวร์",
            Filter = "เฟิร์มแวร์|*.bin;*.hex;*.ihex;*.s19;*.s28;*.s37;*.srec;*.mot;*.elf;*.ori;*.mod;*.fls;*.rom;*.dat|ทุกไฟล์|*.*",
            Multiselect = true,
        };
        if (dlg.ShowDialog(this) == DialogResult.OK) await Open(dlg.FileNames);
    }

    private async Task PickFolder()
    {
        using var dlg = new FolderBrowserDialog { Description = "เลือกโฟลเดอร์ที่มีไฟล์เฟิร์มแวร์", UseDescriptionForTitle = true };
        if (dlg.ShowDialog(this) == DialogResult.OK) await Open([dlg.SelectedPath]);
    }

    private async Task Analyze(string path)
    {
        _file.Text = path;
        _list.Items.Clear();
        _list.Items.Add(new ListViewItem(["", "กำลังตรวจ..."]) { ForeColor = SystemColors.GrayText });
        UseWaitCursor = true;
        try
        {
            _result = await Task.Run(() => _analyzer.AnalyzeFile(path));
            _path = path;
            ShowResult(_result);
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException)
        {
            ShowEmpty();
            MessageBox.Show(this, ex.Message, "เปิดไฟล์ไม่ได้", MessageBoxButtons.OK, MessageBoxIcon.Warning);
        }
        finally
        {
            UseWaitCursor = false;
        }
    }

    // ───────────────────────── Display ─────────────────────────

    private void ShowEmpty()
    {
        _list.Items.Clear();
        _list.Items.Add(new ListViewItem(["", "ลากไฟล์ .bin / .hex / .s19 / .elf มาวางที่หน้าต่างนี้"]) { ForeColor = SystemColors.GrayText });
        _list.Items.Add(new ListViewItem(["", "หรือกดปุ่ม ... เพื่อเลือกไฟล์ (ลากโฟลเดอร์มาวางได้ ตรวจทีละหลายไฟล์)"]) { ForeColor = SystemColors.GrayText });
        _bar.Value = 0;
        _barText.Text = "";
        _time.Text = "";
        SetButtons(false);
    }

    private void SetButtons(bool hasResult)
    {
        _rescan.Enabled = _details.Enabled = _copy.Enabled = hasResult;
        _ghidraOpen.Enabled = hasResult && _result?.Best?.GhidraLanguage != null;
    }

    private void Row(string key, string value, Color? color = null, bool bold = false)
    {
        var item = new ListViewItem([key, value]) { UseItemStyleForSubItems = true };
        if (color != null) item.ForeColor = color.Value;
        if (bold) item.Font = new Font(_list.Font, FontStyle.Bold);
        _list.Items.Add(item);
    }

    private void ShowResult(AnalysisResult r)
    {
        _list.BeginUpdate();
        _list.Items.Clear();
        var best = r.Best;
        if (best == null)
        {
            Row("CPU", r.Image.IsFirmwareLike ? "ไม่พบโค้ด CPU ที่ระบุได้" : r.Image.FormatName, SystemColors.GrayText, bold: true);
            foreach (var n in r.Notes) Row("หมายเหตุ", n);
        }
        else
        {
            Row("CPU", best.Arch.Name, ConfidenceColor(best.Confidence), bold: true);
            if (best.Variant != null) Row("รุ่นย่อย", best.Variant);
            Row("Byte order", best.Arch.Endian == "big" ? "Big endian" : best.Arch.Endian == "little" ? "Little endian" : best.Arch.Endian);
            Row("ภาษา Ghidra", best.GhidraLanguage ?? "ไม่มีในตัว (" + (best.GhidraNote ?? "ใช้ IDA") + ")");
            Row("IDA processor", best.Arch.Ida ?? "-");
            Row("Base address", best.BaseAddress is { } b ? (best.Arch.Align == 1 && b <= 0xFFFFF ? $"0x{b:X4}" : $"0x{b:X8}") : "ไม่ทราบ (ปกติใช้ 0x00000000)");
            var second = r.Candidates.Skip(1).FirstOrDefault(c => c.Confidence > 0);
            Row("อันดับรอง", second == null ? "ไม่มี" : $"{second.Arch.Name} ({second.Confidence}%)", SystemColors.GrayText);
        }
        Row("ไฟล์", $"{r.Image.FormatName}, {r.FileSize / 1024.0:N0} KB, ว่าง {r.Stats.ErasedFraction:P0}", SystemColors.GrayText);
        var text = r.Strings.FirstOrDefault(VendorStrings.HasPartNumber) ?? r.Strings.FirstOrDefault();
        if (text != null) Row("ข้อความในไฟล์", text[(text.IndexOf(':') + 2)..], SystemColors.GrayText);
        _list.EndUpdate();

        var conf = best?.Confidence ?? 0;
        _bar.Value = conf;
        _barText.Text = best == null ? "-" : conf + "%";
        _barText.ForeColor = ConfidenceColor(conf);
        _time.Text = $"{r.Elapsed.TotalMilliseconds:0} ms";
        SetButtons(true);
    }

    internal static Color ConfidenceColor(int c) =>
        c >= 85 ? Color.FromArgb(0, 128, 0) : c >= 55 ? Color.FromArgb(190, 110, 0) : c > 0 ? Color.FromArgb(190, 40, 40) : SystemColors.GrayText;

    // ───────────────────────── Actions ─────────────────────────

    private void CopyResult()
    {
        var sb = new StringBuilder();
        sb.AppendLine(_path);
        foreach (ListViewItem item in _list.Items) sb.AppendLine($"{item.Text}: {item.SubItems[1].Text}");
        if (_result?.Best is { } b) sb.AppendLine($"ความมั่นใจ: {b.Confidence}%");
        Clipboard.SetText(sb.ToString());
    }

    private async Task OpenInGhidra()
    {
        if (_result?.Best is not { GhidraLanguage: { } lang } best || _path == null) return;
        _ghidra ??= GhidraBridge.Locate();
        if (_ghidra == null)
        {
            using var dlg = new FolderBrowserDialog { Description = "เลือกโฟลเดอร์ Ghidra (ที่มี ghidraRun.bat)", UseDescriptionForTitle = true };
            if (dlg.ShowDialog(this) != DialogResult.OK) return;
            _ghidra = GhidraBridge.Locate(dlg.SelectedPath);
            if (_ghidra == null) { MessageBox.Show(this, "ไม่พบ ghidraRun.bat ในโฟลเดอร์นี้", "Ghidra"); return; }
        }
        if (!_ghidra.HasLanguage(lang))
        {
            MessageBox.Show(this, $"Ghidra {_ghidra.Version} ในเครื่องนี้ยังไม่มีภาษา {lang}\n{best.GhidraNote}", "Ghidra", MessageBoxButtons.OK, MessageBoxIcon.Information);
            return;
        }
        _ghidraOpen.Enabled = false;
        UseWaitCursor = true;
        _time.Text = "กำลังนำเข้า...";
        try
        {
            await _ghidra.ImportAndOpenAsync(_path, _result.Image, lang, best.BaseAddress, null, CancellationToken.None);
            _time.Text = "เปิด Ghidra แล้ว";
        }
        catch (InvalidOperationException ex)
        {
            MessageBox.Show(this, ex.Message, "Ghidra", MessageBoxButtons.OK, MessageBoxIcon.Warning);
            _time.Text = "";
        }
        finally
        {
            UseWaitCursor = false;
            _ghidraOpen.Enabled = true;
        }
    }

    private void ShowAbout()
    {
        MessageBox.Show(this,
            "ECU ArchID 1.0\n\n" +
            "ตรวจว่าไฟล์เฟิร์มแวร์ ECU เป็นของ CPU ตระกูลไหน จากรูปแบบคำสั่งที่ตรวจยืนยันกับ Ghidra/IDA แล้ว\n" +
            $"รองรับ {_analyzer.Db.Architectures.Count} ตระกูล CPU (ดูได้ที่ รายละเอียด > ฐานข้อมูล CPU)\n\n" +
            "วิธีตรวจ: นับคำสั่งที่รู้ความหมายแน่นอน (return, prologue, call) เทียบกับที่ควรเจอถ้าไม่ใช่โค้ดของ CPU นั้น, " +
            "ตรวจว่า call ไปตกที่จุดเริ่มฟังก์ชันจริง และตรวจ vector table / boot header\n\n" +
            PcbNote,
            "เกี่ยวกับ ECU ArchID", MessageBoxButtons.OK, MessageBoxIcon.Information);
    }
}
