using System.Globalization;

namespace EcuArchId.App;

/// <summary>Everything behind the answer: candidates, evidence, strings, Ghidra cross-check, signature database.</summary>
internal sealed class DetailsForm : Form
{
    private readonly AnalysisResult _result;
    private readonly string _path;
    private readonly Func<GhidraBridge?> _ghidra;
    private readonly ListView _candidates = List(("CPU", 330), ("ความมั่นใจ", 80), ("คะแนน", 70));
    private readonly ListView _evidence = List(("หลักฐาน", 220), ("รายละเอียด", 360), ("พบ", 60), ("ถ้าไม่ใช่ CPU นี้", 100), ("น้ำหนัก", 80));
    private readonly CheckBox _all = new() { Text = "แสดงรายการที่ไม่มีน้ำหนักด้วย", AutoSize = true };
    private readonly ListView _ghidraRows = List(("ภาษา Ghidra", 230), ("คำสั่งที่ตามได้", 110), ("error/1000", 90), ("error/1000 ไบต์สลับ", 130), ("คะแนน", 100));
    private readonly Label _ghidraStatus = new() { AutoSize = false, Dock = DockStyle.Top, Height = 40, Padding = new Padding(4) };
    private readonly Button _ghidraRun = new() { Text = "เริ่มตรวจด้วย Ghidra", AutoSize = true };

    public DetailsForm(AnalysisResult result, string path, Func<GhidraBridge?> ghidra)
    {
        _result = result;
        _path = path;
        _ghidra = ghidra;
        Text = "รายละเอียด: " + result.FileName;
        Font = new Font("Segoe UI", 9F);
        ClientSize = new Size(820, 500);
        MinimumSize = new Size(640, 400);
        StartPosition = FormStartPosition.CenterParent;
        ShowIcon = false;

        var tabs = new TabControl { Dock = DockStyle.Fill };
        tabs.TabPages.Add(EvidencePage());
        tabs.TabPages.Add(StringsPage());
        tabs.TabPages.Add(GhidraPage());
        tabs.TabPages.Add(DatabasePage());
        Controls.Add(tabs);

        var close = new Button { Text = "ปิด", DialogResult = DialogResult.Cancel, Anchor = AnchorStyles.Right | AnchorStyles.Bottom };
        var bottom = new Panel { Dock = DockStyle.Bottom, Height = 40 };
        close.SetBounds(ClientSize.Width - 92, 7, 80, 26);
        bottom.Controls.Add(close);
        bottom.Controls.Add(new Label { Text = MainForm.PcbNote, AutoSize = true, Location = new Point(10, 12), ForeColor = SystemColors.GrayText });
        Controls.Add(bottom);
        CancelButton = close;
    }

    private static ListView List(params (string Text, int Width)[] columns)
    {
        var lv = new ListView { Dock = DockStyle.Fill, View = View.Details, FullRowSelect = true, GridLines = true, HideSelection = false };
        foreach (var (t, w) in columns) lv.Columns.Add(t, w);
        return lv;
    }

    private TabPage EvidencePage()
    {
        var page = new TabPage("หลักฐาน") { Padding = new Padding(6) };
        foreach (var c in _result.Candidates.Where(c => c.Evidence > 0.5).Take(10))
        {
            var item = new ListViewItem(c.Variant == null ? c.Arch.Name : $"{c.Arch.Name} [{c.Variant}]") { Tag = c };
            item.SubItems.Add(c.Confidence > 0 ? c.Confidence + "%" : "-");
            item.SubItems.Add(c.Evidence.ToString("0.0", CultureInfo.InvariantCulture));
            item.ForeColor = MainForm.ConfidenceColor(c.Confidence);
            _candidates.Items.Add(item);
        }
        _candidates.SelectedIndexChanged += (_, _) => ShowEvidence();
        _all.CheckedChanged += (_, _) => ShowEvidence();

        var split = new SplitContainer { Dock = DockStyle.Fill, Orientation = Orientation.Horizontal };
        split.Panel1.Controls.Add(_candidates);
        split.Panel1.Controls.Add(new Label { Text = "CPU ที่เป็นไปได้ (คลิกเพื่อดูหลักฐานของแต่ละตัว)", Dock = DockStyle.Top, Height = 20 });
        split.Panel2.Controls.Add(_evidence);
        var opt = new Panel { Dock = DockStyle.Top, Height = 24 };
        opt.Controls.Add(_all);
        split.Panel2.Controls.Add(opt);
        page.Controls.Add(split);
        Load += (_, _) =>
        {
            split.SplitterDistance = 150;
            if (_candidates.Items.Count > 0) _candidates.Items[0].Selected = true;
        };
        return page;
    }

    private void ShowEvidence()
    {
        _evidence.BeginUpdate();
        _evidence.Items.Clear();
        if (_candidates.SelectedItems.Count > 0 && _candidates.SelectedItems[0].Tag is Candidate c)
        {
            foreach (var e in c.Items.OrderByDescending(i => i.Points).ThenByDescending(i => i.Surprise))
            {
                var weighs = e.Points > 0.05 || (e.Kind == EvidenceKind.Marker && e.Surprise >= 6);
                if (!weighs && !_all.Checked) continue;
                var item = new ListViewItem(Kind(e.Kind) + ": " + e.Name);
                item.SubItems.Add(e.Detail);
                item.SubItems.Add(e.Kind is EvidenceKind.Structure or EvidenceKind.Container ? "ใช่" : e.Count.ToString("N0", CultureInfo.InvariantCulture));
                item.SubItems.Add(e.Kind is EvidenceKind.Pattern or EvidenceKind.Marker or EvidenceKind.CallReuse ? "~" + e.Expected.ToString("0.#", CultureInfo.InvariantCulture) : "");
                item.SubItems.Add(e.Surprise >= 30 ? "หนักแน่นมาก" : e.Surprise >= 10 ? "หนักแน่น" : e.Surprise >= 4 ? "พอใช้" : e.Points < 0 ? "หักออก" : "-");
                if (!weighs) item.ForeColor = SystemColors.GrayText;
                _evidence.Items.Add(item);
            }
        }
        _evidence.EndUpdate();
    }

    private static string Kind(EvidenceKind k) => k switch
    {
        EvidenceKind.Pattern => "คำสั่ง",
        EvidenceKind.CallReuse => "call",
        EvidenceKind.Structure => "โครงสร้าง",
        EvidenceKind.Marker => "รุ่นย่อย",
        EvidenceKind.Container => "header",
        _ => "",
    };

    private TabPage StringsPage()
    {
        var page = new TabPage("ข้อความในไฟล์") { Padding = new Padding(6) };
        var lv = List(("ตำแหน่ง / ข้อความ", 760));
        foreach (var n in _result.Notes) lv.Items.Add(new ListViewItem("หมายเหตุ: " + n) { ForeColor = Color.FromArgb(160, 90, 0) });
        foreach (var s in _result.Strings) lv.Items.Add(s);
        if (lv.Items.Count == 0) lv.Items.Add(new ListViewItem("ไม่พบชื่อผู้ผลิตหรือเลขชิ้นส่วนที่อ่านได้") { ForeColor = SystemColors.GrayText });
        lv.Items.Add(new ListViewItem($"SHA-256: {_result.Sha256}") { ForeColor = SystemColors.GrayText });
        page.Controls.Add(lv);
        return page;
    }

    private TabPage GhidraPage()
    {
        var page = new TabPage("ตรวจซ้ำด้วย Ghidra") { Padding = new Padding(6) };
        _ghidraStatus.Text = "ให้ Ghidra ถอดไฟล์นี้ (และสำเนาที่สลับไบต์) ด้วยภาษาของ CPU ที่ตรวจพบและอันดับรอง ภาษาที่ถูกต้องต้องถอดไฟล์จริงได้สะอาดกว่าไบต์สลับมาก คะแนน 1 ขึ้นไปถือว่าชัด (ใช้เวลาภาษาละประมาณ 20-60 วินาที)";
        var top = new Panel { Dock = DockStyle.Top, Height = 34 };
        _ghidraRun.Location = new Point(2, 3);
        top.Controls.Add(_ghidraRun);
        _ghidraRun.Click += async (_, _) => await RunGhidra();
        page.Controls.Add(_ghidraRows);
        page.Controls.Add(_ghidraStatus);
        page.Controls.Add(top);
        return page;
    }

    private static readonly string[] RivalLanguages =
        ["V850:LE:32:default", "SuperH:BE:32:SH-2A", "M16C/60:LE:16:default", "PowerPC:BE:32:default", "tricore:LE:32:tc29x"];

    private async Task RunGhidra()
    {
        var g = _ghidra();
        if (g == null)
        {
            using var dlg = new FolderBrowserDialog { Description = "เลือกโฟลเดอร์ Ghidra (ที่มี ghidraRun.bat)", UseDescriptionForTitle = true };
            if (dlg.ShowDialog(this) != DialogResult.OK) return;
            g = GhidraBridge.Locate(dlg.SelectedPath);
            if (g == null) { MessageBox.Show(this, "ไม่พบ ghidraRun.bat ในโฟลเดอร์นี้", "Ghidra"); return; }
        }
        var languages = new List<(string, long?)>();
        foreach (var c in _result.Candidates.Where(c => c.Evidence > 0.5).Take(4))
            foreach (var lang in new[] { c.GhidraLanguage }.Concat(c.Arch.GhidraAlt.Take(1)).OfType<string>().Distinct())
                if (g.HasLanguage(lang) && languages.All(l => l.Item1 != lang)) languages.Add((lang, c.BaseAddress));
        // Common ECU CPUs as rivals, so the answer has to beat them in Ghidra too.
        foreach (var lang in RivalLanguages)
            if (languages.Count < 5 && g.HasLanguage(lang) && languages.All(l => l.Item1 != lang)) languages.Add((lang, null));
        if (languages.Count == 0)
        {
            _ghidraStatus.Text = "Ghidra ในเครื่องนี้ไม่มีภาษาของ CPU ที่ตรวจพบ";
            return;
        }
        _ghidraRun.Enabled = false;
        UseWaitCursor = true;
        try
        {
            var rows = await g.CrossCheckAsync(_result.Image, languages, s => BeginInvoke(() => _ghidraStatus.Text = s), CancellationToken.None);
            _ghidraRows.Items.Clear();
            var ranked = GhidraCheckRow.Rank(rows);
            var winner = ranked.FirstOrDefault(r => r.Clear);
            foreach (var r in ranked)
            {
                var item = new ListViewItem(r.Language);
                item.SubItems.Add(r.FlowInstructions.ToString("N0", CultureInfo.InvariantCulture));
                item.SubItems.Add(r.ErrorsPerK.ToString("0.0", CultureInfo.InvariantCulture));
                item.SubItems.Add(r.ShuffledErrorsPerK.ToString("0.0", CultureInfo.InvariantCulture));
                item.SubItems.Add(r.Enough ? r.Score.ToString("0.00", CultureInfo.InvariantCulture) : "โค้ดน้อยเกินไป");
                if (r == winner) item.Font = new Font(_ghidraRows.Font, FontStyle.Bold);
                _ghidraRows.Items.Add(item);
            }
            _ghidraStatus.Text = rows.Count == 0 ? "Ghidra ไม่ได้ผลลัพธ์"
                : winner == null
                    ? "Ghidra ตัดสินไม่ได้ชัด: ไม่มีภาษาไหนถอดได้สะอาดกว่าไบต์ที่สลับมั่วอย่างชัดเจน (อาจเป็นไฟล์ calibration อย่างเดียว ไฟล์บางส่วน หรือ CPU ที่ Ghidra ไม่มี)"
                    : _result.Best is { } best && (winner.Language == best.GhidraLanguage || best.Arch.GhidraAlt.Contains(winner.Language))
                        ? $"Ghidra ยืนยัน: ภาษา {winner.Language} ถอดได้สะอาดที่สุด (error {winner.ErrorsPerK.ToString("0.0", CultureInfo.InvariantCulture)} ต่อ 1000 คำสั่ง เทียบกับ {winner.ShuffledErrorsPerK.ToString("0.0", CultureInfo.InvariantCulture)} เมื่อสลับไบต์) ตรงกับผลของ ECU ArchID"
                        : $"Ghidra ถอดได้ดีที่สุดด้วย {winner.Language} (ECU ArchID เลือก {_result.Best?.GhidraLanguage ?? "-"})";
        }
        catch (InvalidOperationException ex)
        {
            _ghidraStatus.Text = ex.Message;
        }
        finally
        {
            UseWaitCursor = false;
            _ghidraRun.Enabled = true;
        }
    }

    private static TabPage DatabasePage()
    {
        var page = new TabPage("ฐานข้อมูล CPU") { Padding = new Padding(6) };
        var db = SignatureDb.LoadDefault();
        var archs = List(("CPU", 330), ("Byte order", 80), ("ภาษา Ghidra", 190), ("ตรวจยืนยันด้วย", 160));
        var patterns = List(("รูปแบบ", 220), ("ไบต์", 160), ("ถอดแล้วได้", 150), ("น้ำหนัก", 60), ("อัตราใน CPU อื่น /KB", 140));
        var ecus = new Label { Dock = DockStyle.Top, Height = 34, ForeColor = SystemColors.GrayText };
        foreach (var a in db.Architectures)
        {
            var item = new ListViewItem(a.Name) { Tag = a };
            item.SubItems.Add(a.Endian);
            item.SubItems.Add(a.Ghidra ?? "-");
            item.SubItems.Add(a.Verify == null ? "" : $"{a.Verify.Tool} {a.Verify.Target}");
            archs.Items.Add(item);
        }
        archs.SelectedIndexChanged += (_, _) =>
        {
            patterns.Items.Clear();
            if (archs.SelectedItems.Count == 0 || archs.SelectedItems[0].Tag is not ArchDef a) return;
            ecus.Text = "ใช้ใน: " + a.Ecus;
            foreach (var p in a.Patterns.Concat(a.Markers))
            {
                var item = new ListViewItem(p.Variant != null ? p.Name + " (รุ่นย่อย)" : p.Name);
                item.SubItems.Add(p.Pattern.Describe());
                item.SubItems.Add(p.Expect ?? "");
                item.SubItems.Add(p.Weight.ToString("0.0", CultureInfo.InvariantCulture));
                item.SubItems.Add(p.ForeignRate.ToString("0.00", CultureInfo.InvariantCulture));
                patterns.Items.Add(item);
            }
        };
        var split = new SplitContainer { Dock = DockStyle.Fill, Orientation = Orientation.Horizontal };
        split.Panel1.Controls.Add(archs);
        split.Panel2.Controls.Add(patterns);
        split.Panel2.Controls.Add(ecus);
        page.Controls.Add(split);
        page.Controls.Add(new Label
        {
            Dock = DockStyle.Top, Height = 34, ForeColor = SystemColors.GrayText,
            Text = $"{db.Architectures.Count} ตระกูล CPU / {db.Architectures.Sum(a => a.Patterns.Count + a.Markers.Count)} รูปแบบ ทุกรูปแบบถอดด้วย Ghidra หรือ IDA แล้วได้คำสั่งตามช่อง \"ถอดแล้วได้\"",
        });
        return page;
    }
}
