using System;
using System.IO;
using System.Diagnostics;
using System.Reflection;
using System.Security.Cryptography;
using System.Windows.Forms;
using System.Threading;

[assembly: AssemblyTitle("Grove Setup")]
[assembly: AssemblyProduct("Grove")]
[assembly: AssemblyVersion("1.1.0.0")]

internal sealed class Setup {
    const string Title = "Grove 1.1.0";
    const string Luau = "plugins/vise-luau.asi";
    const string Missing = "luau-absent.txt";
    readonly string bin, backup, payload;

    internal Setup(string root, string package) {
        root = Path.GetFullPath(root);
        if (root.StartsWith(@"\\") || new DriveInfo(Path.GetPathRoot(root)).DriveType != DriveType.Fixed)
            throw new IOException("Select an installation on a local fixed drive.");
        bin = Path.Combine(root, "bin");
        backup = Path.Combine(root, "Grove Backup 1.1.0");
        payload = Path.Combine(package, "payload");
        if (!File.Exists(Path.Combine(root, "Launcher.exe")) || !Directory.Exists(Path.Combine(bin,"plugins")))
            throw new IOException("Choose the iFruit Play folder containing Launcher.exe and bin.");
        Safe(backup);
        Safe(bin);
    }

    // All relative names come from the compiled table. Reject junctions and links.
    internal static void Safe(string path) {
        for (string p = Path.GetFullPath(path); p != null; p = Path.GetDirectoryName(p)) {
            try {
                if ((File.GetAttributes(p) & FileAttributes.ReparsePoint) != 0)
                    throw new IOException("Linked paths are unsupported. Check " + p);
            } catch (FileNotFoundException) { } catch (DirectoryNotFoundException) { }
        }
    }

    internal static string Hash(string file) {
        Safe(file);
        if (Directory.Exists(file)) throw new IOException("Expected a file at " + file);
        if (!File.Exists(file)) return null;
        using (var input = File.OpenRead(file))
        using (var hash = SHA256.Create())
            return BitConverter.ToString(hash.ComputeHash(input)).Replace("-", "").ToLowerInvariant();
    }

    static void Verify(string file, string expected) {
        if (Hash(file) != expected)
            throw new IOException("Missing or changed file. Check " + file);
    }

    internal static void Closed() {
        foreach (string name in new[]{"Launcher","larp","vodka","vodka-launcher","game_scarlett_master","iFruit Mods"})
            if (Process.GetProcessesByName(name).Length != 0)
                throw new IOException("Close iFruit Play, the game and the mod manager first.");
    }

    string Original(string[] row) {
        string marker = Path.Combine(backup, Missing);
        if (row[0] == Luau && Hash(marker) != null) {
            Verify(marker, "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855");
            return null;
        }
        return row[1];
    }

    internal void Installed() {
        Closed();
        foreach (var row in Pins.Host) Verify(Path.Combine(bin,row[0]), row[1]);
        foreach (var row in Pins.Files) Verify(Path.Combine(bin,row[0]), row[2]);
    }

    void Snapshot() {
        if (Directory.Exists(backup)) return;
        if (File.Exists(backup)) throw new IOException("Backup path is occupied.");
        string stage = backup + "-" + Guid.NewGuid().ToString("N");
        Directory.CreateDirectory(Path.Combine(stage, "plugins"));
        foreach (var row in Pins.Files) {
            string src = Path.Combine(bin, row[0]), dst = Path.Combine(stage, row[0]);
            if (row[0] == Luau && Hash(src) == null) {
                using (File.Create(Path.Combine(stage, Missing))) {}
                continue;
            }
            Verify(src, row[1]);
            File.Copy(src, dst);
            Verify(dst, row[1]);
        }
        Directory.Move(stage, backup);
    }

    void Check(bool install) {
        Closed();
        Safe(backup);
        if (install) {
            foreach (var row in Pins.Host) Verify(Path.Combine(bin, row[0]), row[1]);
            foreach (var row in Pins.Files) Verify(Path.Combine(payload, row[0]), row[2]);
        }
        bool saved = Directory.Exists(backup);
        if (!install && !saved) throw new IOException("No Grove backup found for this installation.");
        foreach (var row in Pins.Files) {
            string current = Hash(Path.Combine(bin, row[0]));
            string original = saved ? Original(row) : row[1];
            if (saved) Verify(Path.Combine(backup, row[0]), original);
            if (current == original || (!saved && row[0] == Luau && current == null)) continue;
            if (saved && row[2] == current) continue;
            throw new IOException("Unrecognized file or version. No overwrite allowed for " + row[0] +
                ". This package needs the original Windows VISE 1.1.0 files.");
        }
    }

    void Switch(bool install) {
        foreach (var row in Pins.Files) {
            string target = Path.Combine(bin, row[0]);
            string original = Original(row);
            string desired = install ? row[2] : original;
            if (Hash(target) == desired) continue;
            string prior = install ? original : row[2];
            Verify(target, prior);
            string tmp = Path.Combine(backup, Guid.NewGuid().ToString("N") + ".tmp");
            if (desired == null) {
                File.Move(target, tmp);
            } else {
                File.Copy(Path.Combine(install ? payload : backup, row[0]), tmp);
                Verify(tmp, desired);
                Verify(target, prior);
                if (prior == null) File.Move(tmp, target);
                else File.Replace(tmp, target, null);
            }
            Verify(target, desired);
        }
        foreach (var row in Pins.Files)
            Verify(Path.Combine(bin, row[0]), install ? row[2] : Original(row));
    }

    internal void Run(bool install) {
        Check(install);
        if (install) {
            Snapshot();
            new Decisions(Path.GetDirectoryName(bin)).Clear();
            Check(true);
        }
        if (!install) new Decisions(Path.GetDirectoryName(bin)).Clear();
        try { Switch(install); }
        catch (Exception error) {
            if (!install) throw;
            try { Check(false); Switch(false); }
            catch (Exception recovery) {
                throw new IOException(error.Message + "\nKeep the backup and retry Restore before playing.\n" + recovery.Message);
            }
            throw new IOException("Install stopped. Original files verified.\n" + error.Message);
        }
    }

    [STAThread]
    static void Main() {
        Application.EnableVisualStyles();
        try {
            bool created;
            using (var guard = new Mutex(true, @"Local\GroveSetup110", out created))
            using (var folder = new FolderBrowserDialog()) {
                if (!created) throw new IOException("Grove Setup is already running.");
                folder.Description = "Choose your iFruit Play folder containing Launcher.exe and bin.";
                folder.ShowNewFolderButton = false;
                if (folder.ShowDialog() != DialogResult.OK) return;
                var setup = new Setup(folder.SelectedPath, AppDomain.CurrentDomain.BaseDirectory);
                bool install = !Directory.Exists(setup.backup);
                if (!install) {
                    setup.Check(false);
                    install = Array.TrueForAll(Pins.Files, row =>
                        Hash(Path.Combine(setup.bin, row[0])) == setup.Original(row));
                }
                string prompt = install ?
                    "Install Grove and keep a verified backup?\n\nOpen Grove Mods after installation to approve your plugins and Luau scripts. Other mods are blocked by default." :
                    "Restore the original VISE files and clear your Grove mod approvals for this folder?";
                if (MessageBox.Show(prompt + "\n\n" + folder.SelectedPath, Title,
                    MessageBoxButtons.YesNo, MessageBoxIcon.Question, MessageBoxDefaultButton.Button2) != DialogResult.Yes) return;
                setup.Run(install);
                MessageBox.Show((install ? "Grove installed. Open Grove Mods to approve mods. Run Setup again to restore." : "Original files restored.") +
                    "\n\nBackup\n" + setup.backup, Title);
            }
        } catch (Exception e) { MessageBox.Show(e.Message, Title, MessageBoxButtons.OK, MessageBoxIcon.Warning); }
    }
}
