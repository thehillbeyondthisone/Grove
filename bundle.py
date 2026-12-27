"""Stage the eight player files and notices in a new local directory."""
import json
import tempfile
from pathlib import Path
from harden import EVIDENCE, LOCAL, NAMES, POLICY, digest, fingerprint, location, output, save


def main():
    build = json.loads((EVIDENCE / "player.json").read_bytes())
    if build["policy"] != digest(POLICY):
        raise ValueError("Rebuild after changing the policy")
    files = {}
    for name in NAMES:
        path = location(name)
        data = output(name).read_bytes()
        pe = fingerprint(data)
        if pe["sha256"] != build["units"][path]["sha256"] or not all(pe[k] for k in ("nx", "aslr", "cfg")):
            raise ValueError(path)
        files["bin/" + path] = data
    for name, rel in {"VISE": "source/LICENSE", "ViceHook": "source/docs/licenses/vicehook.txt", "Luau": "luau/LICENSE.txt",
                      "Lua": "luau/lua_LICENSE.txt", "ImGui": "imgui/LICENSE.txt"}.items():
        files["notices/" + name + ".txt"] = (LOCAL / rel).read_bytes()
    dest = Path(tempfile.mkdtemp(prefix="Grove-", dir=LOCAL))
    for path, data in files.items():
        save(dest / path, data)
    sums = "".join(digest(dest / path) + "  " + path + "\n" for path in sorted(files))
    save(dest / "SHA256SUMS.txt", sums)
    print(dest)


if __name__ == "__main__":
    main()
