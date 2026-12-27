"""Validate the sealed archives, reconstruct Git tree identity and stage an offline source build."""
import hashlib
import base64
import re
import json
from pathlib import Path, PurePosixPath
import tarfile
import zipfile

ROOT = Path(__file__).resolve().parent
LOCAL = ROOT / "local"
PINS = json.loads((ROOT / "inputs.json").read_text())
EVIDENCE = ROOT / "evidence"

def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def git_id(kind, data):
    return hashlib.sha1(kind + b" " + str(len(data)).encode() + b"\0" + data).digest()

def tree_id(tree):
    body = b""
    for name, item in sorted(tree.items(), key=lambda p: (p[0]+("/" if isinstance(p[1],dict) else "")).encode()):
        mode, oid = (b"40000", tree_id(item)) if isinstance(item,dict) else item
        body += mode + b" " + name.encode() + b"\0" + oid
    return git_id(b"tree", body)

def content(path):
    if path.suffix == ".nupkg":
        # Only follow header includes under the C++/WinRT projection. No SDK executables.
        with zipfile.ZipFile(path) as archive:
            prefix = "c/include/10.0.22621.0/cppwinrt/"
            names = {n.lower():n for n in archive.namelist()}
            pending = {"winrt/windows.data.json.h","winrt/windows.foundation.collections.h"}
            seen = set()
            while pending:
                name = pending.pop()
                if name in seen:
                    continue
                seen.add(name)
                data = archive.read(names[prefix+name])
                for include in re.findall(rb'^\s*#\s*include\s*[<"](winrt/[^">]+)[">]',data,re.M|re.I):
                    pending.add(include.decode("ascii").lower())
                yield "sdk/"+name, data, False
    elif path.suffix == ".gz":
        with tarfile.open(path, "r:gz") as archive:
            for ent in archive:
                if ent.isdir():
                    continue
                if not ent.isfile() or ent.size > 64*1024*1024:
                    raise ValueError(ent.name)
                yield ent.name, archive.extractfile(ent).read(), bool(ent.mode & 0o111)
    else:
        with zipfile.ZipFile(path) as archive:
            for ent in archive.infolist():
                if ent.is_dir():
                    continue
                if (ent.external_attr >> 16) & 0o170000 == 0o120000 or ent.file_size > 64*1024*1024:
                    raise ValueError(ent.filename)
                yield ent.filename, archive.read(ent), False

def staged(info):
    archive = LOCAL / "input" / info["file"]
    if digest(archive) != info["sha256"]:
        raise RuntimeError("Wrong archive SHA-256 for "+archive.name)
    if "sha512_base64" in info:
        with archive.open("rb") as f:
            if base64.b64encode(hashlib.file_digest(f,"sha512").digest()).decode() != info["sha512_base64"]:
                raise RuntimeError("NuGet catalog mismatch")
    dest = LOCAL / info["dest"]
    wanted = {}
    tree = {}
    used = set()
    parents = set()
    if LOCAL.is_junction() or LOCAL.is_symlink():
        raise RuntimeError("Refusing redirected local root")
    for key, data, execute in content(archive):
        parts = PurePosixPath(key).parts
        if not parts or any(v in key for v in ("\\", ":", "\0")) or any(
                p in ("/","..",".",".git") or p.endswith((".", " ")) for p in parts):
            raise ValueError(key)
        if archive.suffix == ".whl":
            if parts[:2] != ("cmake", "data"):
                continue
        else:
            parts = parts[1:]
        rel = "/".join(parts)
        if not parts or rel.casefold() in used:
            raise ValueError(key)
        used.add(rel.casefold())
        target = dest.joinpath(*parts)
        if not target.is_relative_to(LOCAL) or target.is_reserved():
            raise ValueError(key)
        if target.parent not in parents:
            for folder in target.parents:
                if folder == LOCAL or folder in parents: break
                if folder.is_junction() or folder.is_symlink(): raise RuntimeError(folder)
                parents.add(folder)
        parent = tree
        for part in parts[:-1]:
            parent = parent.setdefault(part, {})
        # The release's .gitattributes expands this one LF blob to CRLF in tar exports.
        canonical = data.replace(b"\r\n", b"\n") if rel == "scripts/Install-VISE.cmd" else data
        parent[parts[-1]] = (b"100755" if execute else b"100644", git_id(b"blob", canonical))
        wanted[target] = data
    git_tree = tree_id(tree).hex()
    if info["dest"] == "source" and git_tree != PINS["tree"]:
        raise RuntimeError(f"Git tree mismatch {git_tree}")
    if dest.exists():
        extra = [p for p in dest.rglob("*") if p.is_file() and p not in wanted]
        if extra:
            raise RuntimeError(f"Unexpected staged files: {extra[:4]}")
    for parent in sorted(parents):
        if not parent.exists(): parent.mkdir(parents=True, exist_ok=True)
    for path, data in wanted.items():
        if path.is_symlink() or path.is_junction():
            raise RuntimeError(path)
        if not path.exists():
            with path.open("xb") as f:
                f.write(data)
        if path.read_bytes() != data:
            raise RuntimeError(f"Staged file differs: {path}")
    print(archive.name, len(wanted), "files verified", git_tree if info["dest"]=="source" else "",flush=True)
    return {"file":archive.name,"sha256":info["sha256"],"files":len(wanted),
            "bytes":sum(map(len,wanted.values())), **({"git_tree":git_tree} if info["dest"]=="source" else {})}

if __name__ == "__main__":
    EVIDENCE.mkdir(exist_ok=True)
    results = [staged(i) for i in PINS["inputs"]]
    (EVIDENCE / "verified-inputs.json").write_text(json.dumps(results,indent=2)+"\n")
