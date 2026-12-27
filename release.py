"""Produce the public Windows ZIP from a verified example-policy build."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile
from harden import ROOT, LOCAL, POLICY, MODS, EVIDENCE, NAMES, location, output, fingerprint, digest

VERSION = "1.1.0"
NAME = f"Grove-{VERSION}-windows-x64"
SRC = ROOT / "release"


def require(ok, what):
    if not ok:
        raise ValueError(what)


def read(file):
    return json.loads(file.read_bytes())


def compile_setup(work, runtime, host, target, test=False):
    source = ["internal static class Pins {"]
    for label, data in [("Files", runtime), ("Host", host)]:
        source.append("internal static readonly string[][] " + label + " = {")
        for path, hashes in data.items():
            values = [path, *hashes]
            if test:
                values[1] = hashlib.sha256(("original " + path).encode()).hexdigest()
            source.append("new string[] {" + ",".join(map(json.dumps, values)) + "},")
        source.append("};")
    table = work / ("Fixture.cs" if test else "Pins.cs")
    table.write_text("\n".join(source) + "\n}\n")
    csc = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    args = [csc, "/nologo", "/optimize+", "/platform:x64", "/warnaserror+",
            "/r:System.Windows.Forms.dll", "/r:System.Drawing.dll", "/out:" + str(target)]
    if test:
        args += ["/target:exe", "/main:Test", SRC / "Test.cs"]
    else:
        args += ["/target:winexe", "/main:Mods" if target.name == "Grove Mods.exe" else "/main:Setup"]
    subprocess.run([*args, table, SRC / "Setup.cs", SRC / "Mods.cs"], cwd=work, check=True)


def main():
    build = read(EVIDENCE / "player.json")
    require(POLICY == ROOT / "examples/policy.json" and build["policy"] == digest(POLICY)
            and MODS == {"scripts/hello.luau": digest(ROOT / "examples/hello.luau")},
            "Only the example policy is publishable")
    canvas = read(EVIDENCE / "canvas-fixed.json")
    require(canvas["exit"] == 0 and canvas["core"] == digest(output("vise_core.dll"))
            and canvas["test"] == digest(ROOT / "player/canvas.cpp")
            and canvas["library"] == digest(LOCAL / "player/core/vise_dx12_overlay.lib"),
            "Run the current canvas regression")
    require(not (ROOT / "player-pins.json").exists(), "Unexpected private policy")
    base = read(SRC / "upstream.json")
    allowed = {location(n) for n in NAMES}
    hosts = {"vise-bundle.json", "profiles/1.0.2.1.json", "profiles/natives.1.0.2.1.json"}
    require(set(base) == allowed | hosts and set(build["units"]) == allowed, "Unexpected layout")
    require(all(re.fullmatch("[a-f0-9]{64}", v) for v in base.values()), "Invalid baseline pin")
    work = Path(tempfile.mkdtemp(prefix="release-", dir=LOCAL))
    files = {}
    runtime, host = {}, {}
    for path, original in base.items():
        if path in hosts:
            host[path] = [original]
            continue
        data = output(Path(path).name).read_bytes()
        pe = fingerprint(data)
        require(pe["sha256"] == build["units"][path]["sha256"]
                and all(pe[k] for k in ("nx", "aslr", "cfg")), path)
        runtime[path] = [original, pe["sha256"]]
        files["payload/" + path] = data
    setup = work / "Grove Setup.exe"
    compile_setup(work, runtime, host, setup)
    files[setup.name] = setup.read_bytes()
    manager = work / "Grove Mods.exe"
    compile_setup(work, runtime, host, manager)
    files[manager.name] = manager.read_bytes()
    files["README.txt"] = (SRC / "README.txt").read_bytes()
    files["examples/hello.luau"] = (ROOT / "examples/hello.luau").read_bytes()
    files["policy.json"] = POLICY.read_bytes()
    files["inputs.json"] = (ROOT / "inputs.json").read_bytes()
    for label, rel in {"VISE": "source/LICENSE", "ViceHook": "source/docs/licenses/vicehook.txt",
                       "Luau": "luau/LICENSE.txt", "Lua": "luau/lua_LICENSE.txt",
                       "ImGui": "imgui/LICENSE.txt"}.items():
        files["notices/" + label + ".txt"] = (LOCAL / rel).read_bytes()
    for path, data in files.items():
        for encoding in ("utf-8", "utf-16-le"):
            for marker in ("\\users\\", "/users/", str(ROOT), "player-pins.json"):
                require(marker.lower().encode(encoding) not in data.lower(), "Local path in " + path)
    files["SHA256SUMS.txt"] = "".join(
        hashlib.sha256(data).hexdigest() + "  " + path + "\n" for path, data in sorted(files.items())
    ).encode()
    archive = work / (NAME + ".zip")
    with ZipFile(archive, "x", compression=ZIP_DEFLATED, compresslevel=9) as z:
        for path, data in sorted(files.items()):
            z.writestr(NAME + "/" + path, data)
    with ZipFile(archive) as z:
        require(z.testzip() is None and len(z.namelist()) == len(files), "ZIP integrity")
        z.extractall(work / "extract")
    extracted = work / "extract" / NAME
    for path, data in files.items():
        require((extracted / path).read_bytes() == data, path)
    test = work / "Test.exe"
    compile_setup(work, runtime, host, test, test=True)
    gate = LOCAL / "player/grove_check.exe"
    require(digest(gate) == build["tools"][gate.name], "Guard changed")
    subprocess.run([test, work, extracted, gate], check=True, cwd=work)
    # Test.cs intentionally damages the disposable extraction. The ZIP stays pristine.
    with ZipFile(archive) as z:
        for path, data in files.items():
            require(z.read(NAME + "/" + path) == data, path)
    sums = digest(archive) + "  " + archive.name + "\n"
    (work / "SHA256SUMS.txt").write_bytes(sums.encode())
    print(archive)
    print(sums)


if __name__ == "__main__":
    main()
