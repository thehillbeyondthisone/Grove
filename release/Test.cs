using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Diagnostics;

// Exercise the same Setup code with synthetic pre-installation hashes.
// The test executable and synthetic data are never shipped.
internal static class Test {
    static string tmp, package;
    static string Make(bool absent) {
        string root = Path.Combine(tmp, "Test installation " + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(Path.Combine(root, "bin/plugins"));
        Directory.CreateDirectory(Path.Combine(root, "bin/profiles"));
        File.WriteAllText(Path.Combine(root,"Launcher.exe"),"fixture");
        foreach (var row in Pins.Files.Concat(Pins.Host))
            if (!absent || row[0] != "plugins/vise-luau.asi")
                File.WriteAllText(Path.Combine(root,"bin",row[0]),"original " + row[0]);
        File.WriteAllText(Path.Combine(root,"bin","vise.ini"),"preserve");
        return root;
    }
    static void Original(string root, bool absent) {
        foreach (var row in Pins.Files.Concat(Pins.Host)) {
            string target = Path.Combine(root,"bin",row[0]);
            if (absent && row[0]=="plugins/vise-luau.asi") {
                if (File.Exists(target)) throw new Exception("Unexpected plugin");
            } else if (File.ReadAllText(target)!="original "+row[0]) throw new Exception(target);
        }
        if(File.ReadAllText(Path.Combine(root,"bin/vise.ini"))!="preserve") throw new Exception("Settings changed");
    }
    static void Deny(Action action, string reason) {
        try { action(); } catch (IOException e) {
            if (e.Message.Contains(reason)) return;
            throw;
        }
        throw new Exception("Did not reject " + reason);
    }
    static void Probe(string root, string path, int expected) {
        var info=new ProcessStartInfo(Path.Combine(root,"bin/grove_check.exe"),"\""+path+"\"") {
            UseShellExecute=false, CreateNoWindow=true
        };
        using (var process=Process.Start(info)) {
            if (!process.WaitForExit(15000) || process.ExitCode!=expected)
                throw new Exception("Native approval probe expected " + expected + " for " + path);
        }
    }
    static void Main(string[] args) {
        tmp = args[0]; package = args[1];
        foreach(bool absent in new[]{false,true}) {
            string root=Make(absent);
            var setup=new Setup(root,package);
            File.Copy(args[2],Path.Combine(root,"bin/grove_check.exe"));
            for(int pass=0;pass<2;pass++) {
                setup.Run(true);
                setup.Installed();
                foreach(var row in Pins.Files)
                    if(!File.ReadAllBytes(Path.Combine(root,"bin",row[0])).SequenceEqual(
                        File.ReadAllBytes(Path.Combine(package,"payload",row[0])))) throw new Exception(row[0]);
                var store=new Decisions(root);
                string plugin="plugins/Test mod.asi";
                string native=Path.GetFullPath(Path.Combine(root,"bin",plugin));
                File.WriteAllText(native,"inert approval fixture");
                Probe(root,native,1);
                store.Approve(plugin,store.Current(plugin));
                Probe(root,native,0);
                if (new Decisions(Make(false)).Saved(plugin)!=null) throw new Exception("Cross-install approval");
                File.AppendAllText(native,"changed");
                Probe(root,native,1);
                store.Revoke(plugin);
                File.WriteAllText(native,"inert approval fixture");
                Probe(root,native,1);
                string script="scripts/my mod.luau";
                string entry=Path.Combine(root,"bin",script);
                Directory.CreateDirectory(Path.GetDirectoryName(entry));
                File.WriteAllText(entry,"return true");
                if (!store.Names().Contains(script) || store.Saved(script)!=null ||
                    !Decisions.Eligible("scripts/lib/tools.luau") || !Decisions.Eligible("plugins/MyMod.asi") ||
                    Decisions.Eligible("plugins/VISE-MENU.asi") || Decisions.Eligible("scripts/../extra.luau") ||
                    Decisions.Eligible("scripts/hello.luau")) throw new Exception("Invalid mod list");
                var shown=store.Current(script);
                store.Approve(script,shown);
                if (store.Saved(script)!=shown) throw new Exception("Missing approval");
                File.WriteAllText(entry,"return false");
                Deny(()=>store.Approve(script,shown),"File changed");
                store.Revoke(script);
                if (store.Saved(script)!=null) throw new Exception("Revoke failed");
                store.Approve(script,store.Current(script));
                setup.Run(false);
                if (store.Saved(script)!=null) throw new Exception("Approval survived rollback");
                Original(root,absent);
            }
            Console.WriteLine("PASS install, approve, change, revoke, restore and repeat. Missing Luau " + absent);
        }
        string test=Make(false);
        var s=new Setup(test,package);
        string live=Path.Combine(test,"bin/ViceHook.dll");
        using(File.Open(live,FileMode.Open,FileAccess.Read,FileShare.Read))
            Deny(()=>s.Run(true),"Original files verified");
        Original(test,false);
        Console.WriteLine("PASS failure partway through install restores originals");
        s.Run(true);
        string backup=Path.Combine(test,"Grove Backup 1.1.0/ViceHook.dll");
        File.Copy(backup,live,true);
        s.Run(false);
        Original(test,false);
        Console.WriteLine("PASS interrupted switch recovery");
        s.Run(true);
        File.AppendAllText(backup,"changed");
        Deny(()=>s.Run(false),"Missing or changed");
        File.WriteAllText(backup,"original ViceHook.dll");
        File.WriteAllText(live,"custom");
        Deny(()=>s.Run(false),"Unrecognized");
        if(File.ReadAllText(live)!="custom") throw new Exception("Overwrote user file");
        test=Make(false);
        s=new Setup(test,package);
        File.WriteAllText(Path.Combine(test,"bin/vise_core.dll"),"custom");
        Deny(()=>s.Run(true),"Unrecognized");
        File.WriteAllText(Path.Combine(test,"bin/vise-bundle.json"),"wrong version");
        Deny(()=>s.Run(true),"Missing or changed");
        test=Make(true);
        File.AppendAllText(Path.Combine(package,"payload/ViceHook.dll"),"changed");
        Deny(()=>new Setup(test,package).Run(true),"Missing or changed");
        Original(test,true);
        Console.WriteLine("PASS changed backup, custom runtime, incompatible host and damaged download rejected");
    }
}
