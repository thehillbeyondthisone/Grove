"""Test the default policy without a game or an installation."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from harden import BUILD, EVIDENCE, LOCAL, NAMES, POLICY, ROOT, digest, location, output, save


def require(value, message):
    if not value:
        raise RuntimeError(message)


def main():
    manifest = json.loads((EVIDENCE / "player.json").read_bytes())
    require(POLICY == ROOT / "examples/policy.json" and manifest["policy"] == digest(POLICY),
            "Build with the example policy first")
    lab = Path(tempfile.mkdtemp(dir=LOCAL / "tmp", prefix="test-"))
    scratch = lab / "scratch"
    scratch.mkdir()
    for rel, sha in manifest["tools"].items():
        require(digest(BUILD / rel) == sha, rel)
        shutil.copyfile(BUILD / rel, lab / Path(rel).name)
    for name in NAMES:
        rel = location(name)
        save(lab / rel, output(name).read_bytes())
        require(digest(lab / rel) == manifest["units"][rel]["sha256"], rel)

    env = {"SYSTEMROOT": os.environ["SystemRoot"], "PATH": os.environ["SystemRoot"] + "\\System32"}
    for key in ("USERPROFILE", "APPDATA", "LOCALAPPDATA", "HOME", "TMP", "TEMP"):
        env[key] = str(scratch)

    def run(name, args, code, marker):
        result = subprocess.run(args, cwd=scratch, env=env, timeout=45, text=True,
                                errors="replace", stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        valid = result.returncode == code and marker in result.stdout
        if code and "GROVE_UNEXPECTED" in result.stdout:
            valid = False
        require(valid, str(name) + "\n" + result.stdout[-1200:])
        print("PASS", name)

    gate = lab / "grove_check.exe"
    plugin = lab / location("vise-luau.asi")
    for name in NAMES[2:]:
        run(name, [gate, lab / location(name)], 0, "approved and locked")
    for wrong in (lab / "plugins/other.asi", lab / "other" / plugin.name):
        save(wrong, plugin.read_bytes())
        run(wrong.relative_to(lab), [gate, wrong], 1, "denied")
    menu = lab / location("vise-menu.asi")
    save(menu, b"invalid image")
    run("changed image", [gate, menu], 1, "denied")
    run("missing image", [gate, lab / "plugins/missing.asi"], 1, "denied")

    source = (ROOT / "examples/hello.luau").read_bytes()
    for case, filename, data in [
        ("approved", "hello.luau", source),
        ("changed", "hello.luau", b'vise.log("GROVE_UNEXPECTED")\n'),
        ("renamed", "extra.luau", source),
    ]:
        scripts = lab / case
        save(scripts / "tests/smoke.test.luau", b"-- Offline test\n")
        save(scripts / filename, data)
        args = [lab / "vise-mod-test.exe", scripts, "--verbose", "--plugin", plugin,
                "--lib", LOCAL / "source/scripts/lib", "--natives",
                LOCAL / "source/profiles/natives.1.0.2.1.json", "--seconds", "3.0"]
        if case == "approved":
            run(case, args, 0, "Grove initialized @hello.luau")
        else:
            run(case, args, 1, "Luau reload rejected by Grove policy")


if __name__ == "__main__":
    main()
