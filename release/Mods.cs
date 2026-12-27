using System;
using System.Collections.Generic;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Threading;
using System.Text.RegularExpressions;
using System.Windows.Forms;
using Microsoft.Win32;

// The game never reads approval metadata supplied by a mod folder.
internal sealed class Decisions {
    readonly string bin, key;
    internal Decisions(string root) {
        bin = Path.Combine(Path.GetFullPath(root), "bin");
        key = @"Software\Grove\Approvals\v1\" + bin;
    }

    internal static bool Eligible(string path) {
        if (path == null || path.Contains("..") ||
            !Regex.IsMatch(path, @"\A(?:scripts/(?:lib/)?[A-Za-z0-9_-][A-Za-z0-9_. -]*\.luau|plugins/[A-Za-z0-9_-][A-Za-z0-9_. -]*\.asi)\z") ||
            Path.GetFileName(path).Length > 200 || path.Equals("scripts/hello.luau", StringComparison.OrdinalIgnoreCase))
            return false;
        return !Pins.Files.Any(p => path.Equals(p[0],StringComparison.OrdinalIgnoreCase));
    }

    internal IEnumerable<string> Names() {
        var all = new SortedSet<string>(StringComparer.OrdinalIgnoreCase);
        foreach (string sub in new[]{"plugins","scripts","scripts/lib"}) {
            string dir = Path.Combine(bin,sub);
            Setup.Safe(dir);
            if (!Directory.Exists(dir)) continue;
            foreach (var f in Directory.EnumerateFiles(dir)) {
                string path = sub + "/" + Path.GetFileName(f);
                if (Eligible(path)) all.Add(path);
            }
        }
        using (var k = Registry.CurrentUser.OpenSubKey(key))
            if (k != null)
                foreach (string name in k.GetValueNames()) if (Eligible(name)) all.Add(name);
        return all;
    }

    internal string Current(string name) {
        if (!Eligible(name)) throw new IOException("Unsupported file.");
        return Setup.Hash(Path.Combine(bin,name));
    }

    internal string Saved(string name) {
        using (var k = Registry.CurrentUser.OpenSubKey(key)) {
            if (k == null) return null;
            var value = k.GetValue(name, null, RegistryValueOptions.DoNotExpandEnvironmentNames);
            if (value == null) return null;
            byte[] hash = value as byte[];
            return hash == null || hash.Length != 32 ? "invalid" :
                BitConverter.ToString(hash).Replace("-","").ToLowerInvariant();
        }
    }

    internal void Approve(string name, string shown) {
        if (shown == null || Current(name) != shown) throw new IOException("File changed. Refresh and review it again.");
        byte[] hash = new byte[32];
        for (int i=0; i<32; ++i) hash[i]=Convert.ToByte(shown.Substring(i*2,2),16);
        using (var k = Registry.CurrentUser.CreateSubKey(key)) k.SetValue(name,hash,RegistryValueKind.Binary);
    }

    internal void Revoke(string name) {
        if (!Eligible(name)) throw new IOException("Unsupported file.");
        using (var k = Registry.CurrentUser.OpenSubKey(key,true))
            if (k != null) k.DeleteValue(name,false);
    }

    internal void Clear() {
        using (var k = Registry.CurrentUser.OpenSubKey(key,true)) {
            if (k == null) return;
            foreach (string name in k.GetValueNames()) if (Eligible(name)) k.DeleteValue(name,false);
            if (k.ValueCount != 0 || k.SubKeyCount != 0) return;
        }
        Registry.CurrentUser.DeleteSubKey(key,false);
    }
}

internal sealed class Mods : Form {
    readonly ListView list = new ListView();
    readonly TextBox details = new TextBox();
    readonly Label message = new Label();
    readonly Decisions store;
    readonly Setup setup;
    readonly Color green = Color.FromArgb(16,60,49);
    internal Mods(string root, Setup installed) {
        store = new Decisions(root);
        setup = installed;
        Text = "Grove Mods 1.1";
        Font = new Font("Segoe UI",10);
        StartPosition = FormStartPosition.CenterScreen;
        AutoScaleMode = AutoScaleMode.Dpi;
        ClientSize = new Size(800,530);
        MinimumSize = new Size(750,490);
        BackColor = Color.FromArgb(246,249,246);
        var title = new Label { Text="  Grove   /   Mod approvals", ForeColor=Color.FromArgb(209,244,152),
            BackColor=green, Font=new Font(Font.FontFamily,16,FontStyle.Bold), TextAlign=ContentAlignment.MiddleLeft };
        title.SetBounds(0,0,800,55);
        title.Anchor=AnchorStyles.Left|AnchorStyles.Top|AnchorStyles.Right;
        var path = new Label {Text=root, AutoEllipsis=true, UseMnemonic=false};
        path.SetBounds(20,65,760,24);
        path.Anchor=title.Anchor;
        list.View=View.Details;
        list.FullRowSelect=true;
        list.HideSelection=false;
        list.CheckBoxes=true;
        list.MultiSelect=false;
        list.Columns.Add("File",465);
        list.Columns.Add("Type",130);
        list.Columns.Add("Status",135);
        list.SetBounds(20,95,760,253);
        list.Anchor=title.Anchor|AnchorStyles.Bottom;
        details.SetBounds(20,358,760,29);
        details.ReadOnly=true;
        details.Anchor=AnchorStyles.Left|AnchorStyles.Right|AnchorStyles.Bottom;
        message.SetBounds(20,396,760,51);
        message.Anchor=details.Anchor;
        list.SelectedIndexChanged += delegate {
            details.Text = list.SelectedItems.Count == 0 ? "" :
                "SHA-256   " + ((string)list.SelectedItems[0].Tag ?? "Unavailable");
        };
        Controls.AddRange(new Control[]{title,path,list,details,message});
        AddButton("Refresh",20,110,delegate { Reload(); });
        AddButton("Revoke checked",372,185,delegate { Apply(false); });
        AddButton("Approve checked",568,212,delegate { Apply(true); });
        Reload();
    }
    void AddButton(string label, int x, int width, Action action) {
        var button = new Button { Text=label, BackColor=green, ForeColor=Color.White, FlatStyle=FlatStyle.Flat };
        button.SetBounds(x,459,width,45);
        button.Anchor=AnchorStyles.Bottom | (x==20 ? AnchorStyles.Left : AnchorStyles.Right);
        button.Click += delegate {
            try { action(); }
            catch (Exception e) { MessageBox.Show(this,e.Message,"Grove Mods",MessageBoxButtons.OK,MessageBoxIcon.Warning); }
        };
        Controls.Add(button);
    }
    void Reload() {
        list.Items.Clear();
        details.Text="";
        foreach (var name in store.Names()) {
            string hash=null, status;
            string saved=store.Saved(name);
            try {
                hash=store.Current(name);
                status=hash==null ? "Missing" : saved==null ? "Blocked" : saved==hash ? "Approved" : "Changed";
            } catch (IOException) { status="Unavailable"; }
            catch (UnauthorizedAccessException) { status="Unavailable"; }
            string kind=name.StartsWith("plugins/") ? "Native ASI" :
                name.StartsWith("scripts/lib/") ? "Library" : "Luau script";
            var row=new ListViewItem(new[]{name,kind,status}) { Tag=hash, ToolTipText=name };
            list.ShowItemToolTips=true;
            if (status=="Changed") row.ForeColor=Color.Maroon;
            list.Items.Add(row);
        }
        message.Text=list.Items.Count==0 ? "No extra mods found. Place files in bin\\plugins, bin\\scripts or bin\\scripts\\lib and refresh." :
            "Check files to approve or revoke. Select a row to see its hash. Changed files stay blocked until you approve them again. Include any required libraries.";
    }
    void Apply(bool allow) {
        Setup.Closed();
        if (allow) setup.Installed();
        var rows=list.CheckedItems.Cast<ListViewItem>().ToArray();
        if (rows.Length==0) { message.Text="Check at least one file first."; return; }
        if (allow && rows.Any(r => r.Tag == null)) throw new IOException("Uncheck missing or unavailable files.");
        string notice=allow ? "Only approve files you trust. Scripts can change game state." : "These files will stay on disk.";
        bool native=allow && rows.Any(r=>r.Text.StartsWith("plugins/"));
        if (native) notice+="\n\nNative ASI plugins can run arbitrary code with your Windows permissions.";
        var summary=String.Join("\n",rows.Take(8).Select(r=>r.Text));
        if (rows.Length>8) summary+="\n... and "+(rows.Length-8)+" more checked files";
        if (MessageBox.Show(this,(allow?"Approve ":"Revoke ")+rows.Length+" checked file(s)?\n\n"+summary+
            "\n\n"+notice,"Grove Mods",MessageBoxButtons.YesNo,native?MessageBoxIcon.Warning:MessageBoxIcon.Question,
            MessageBoxDefaultButton.Button2)!=DialogResult.Yes) return;
        Setup.Closed();
        try {
            foreach(var r in rows)
                if (allow) store.Approve(r.Text,(string)r.Tag); else store.Revoke(r.Text);
        } finally { Reload(); }
        message.Text=(allow?"Approved ":"Revoked ")+rows.Length+" file(s). Changes apply on the next launch.";
    }
    [STAThread]
    static void Main() {
        Application.EnableVisualStyles();
        try {
            bool created;
            using (var guard=new Mutex(true,@"Local\GroveSetup110",out created))
            using (var folder=new FolderBrowserDialog()) {
                if (!created) throw new IOException("Close the other Grove window first.");
                folder.Description="Choose the iFruit Play folder where you installed Grove 1.1.";
                folder.ShowNewFolderButton=false;
                if(folder.ShowDialog()!=DialogResult.OK) return;
                var setup=new Setup(folder.SelectedPath,AppDomain.CurrentDomain.BaseDirectory);
                setup.Installed();
                Application.Run(new Mods(folder.SelectedPath,setup));
            }
        } catch(Exception e) { MessageBox.Show(e.Message,"Grove Mods",MessageBoxButtons.OK,MessageBoxIcon.Warning); }
    }
}
