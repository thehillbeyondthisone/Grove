"""Static PE inventory. Only read the vendor bundle from memory. No DLL loading or extraction."""
from pathlib import Path
from hashlib import sha256
import io,json,struct,zipfile,re
from prepare import LOCAL, EVIDENCE, PINS, digest

BINS={
    "xinput1_4.dll":"adapters/xinput1_4",
    "vise_core.dll":"core","ViceHook.dll":"compat",
    "vise-luau.asi":"plugins/luau","vise-menu.asi":"plugins/vise-menu",
    "vise-mnk.asi":"plugins/vise-mnk","vise-textures.asi":"plugins/vise-textures",
    "vise-vfs.asi":"plugins/vise-vfs","vise-console.asi":"plugins/vise-console",
    "hello.asi":"plugins/hello-asi","vise_kelvaroq_hook.dll":"adapters/kelvaroq",
}
def fingerprint(d):
    def u32(i): return struct.unpack_from("<I",d,i)[0]
    def u16(i): return struct.unpack_from("<H",d,i)[0]
    def u64(i): return struct.unpack_from("<Q",d,i)[0]
    def sha(block): return sha256(block).hexdigest()
    pe=u32(60)
    if d[:2]!=b"MZ" or d[pe:pe+4]!=b"PE\0\0" or u16(pe+4)!=0x8664 or u16(pe+24)!=0x20b: raise ValueError("not AMD64 PE32+")
    opt=pe+24
    directories=opt+112
    section=opt+u16(pe+20)
    maps=[]
    sections=[]
    for i in range(u16(pe+6)):
        off=section+40*i
        name=d[off:off+8].split(b"\0")[0].decode()
        rva,size,pos,flags=u32(off+12),u32(off+16),u32(off+20),u32(off+36)
        if pos+size>len(d): raise ValueError("invalid section bounds")
        maps.append((rva,rva+size,pos))
        sections.append(dict(name=name,size=size,sha256=sha(d[pos:pos+size]),
                             writable=bool(flags&0x80000000),executable=bool(flags&0x20000000)))
    def raw(rva):
        for a,b,c in maps:
            if a<=rva<b:return c+rva-a
        raise ValueError(("unmapped RVA",rva))
    def cstr(rva):
        start=raw(rva)
        return d[start:d.index(b"\0",start,start+4096)].decode("ascii")
    def imports(delayed):
        start=u32(directories+(13 if delayed else 1)*8)
        ret={}
        if not start: return ret
        pos=raw(start)
        for _ in range(512):
            name=u32(pos+(4 if delayed else 12))
            if not name: return ret
            table=(u32(pos+16) if delayed else u32(pos)) or u32(pos+(12 if delayed else 16))
            symbols=[]
            ptr=raw(table)
            for i in range(65536):
                v=u64(ptr+8*i)
                if not v:break
                symbols.append("#"+str(v&0xffff) if v>>63 else cstr(v+2))
            ret[cstr(name).lower()]=sorted(symbols)
            pos+=32 if delayed else 20
        raise ValueError("excess imports")
    exports=[]
    if u32(directories):
        tab=raw(u32(directories))
        base=u32(tab+16)
        count,nn=u32(tab+20),u32(tab+24)
        if max(count,nn)>100000:raise ValueError("excess exports")
        funcs=raw(u32(tab+28))
        symbols={}
        if nn:
            names,ordinals=raw(u32(tab+32)),raw(u32(tab+36))
            for i in range(nn):
                idx=u16(ordinals+2*i)
                symbols.setdefault(idx,[]).append(cstr(u32(names+4*i)))
        for idx in range(count):
            if u32(funcs+4*idx):
                exports.extend(str(base+idx)+":"+sym for sym in sorted(symbols.get(idx,[""])))
    urls=set()
    for text in (d,d.replace(b"\x00",b"")):
        for s in re.findall(rb'https?://[a-z0-9.-]+',text,re.I):
            urls.add(s[:95].decode("ascii"))
    flags=u16(opt+70)
    debug=u32(directories+6*8)
    metadata={"COFF timestamp":pe+8,"PE checksum":opt+64}
    if debug and u32(directories+6*8+4)>=28:
        metadata["debug directory timestamp"]=raw(debug)+4
    return dict(sha256=sha(d),bytes=len(d),machine="AMD64",timestamp=u32(pe+8),
        metadata_offsets=metadata,certificate_bytes=u32(directories+4*8+4),dll_flags=hex(flags),aslr=bool(flags&64),nx=bool(flags&256),
        cfg=bool(flags&0x4000),sections=sections,imports=imports(False),delay_imports=imports(True),
        exports=exports,url_strings=sorted(urls))

def built(folder):
    return {n:fingerprint((folder/sub/n).read_bytes()) for n,sub in BINS.items()}

def reference(path):
    if digest(path)!=PINS["windows_zip_sha256"]: raise ValueError("unrecognized upstream archive")
    binaries={}
    with zipfile.ZipFile(path) as z:
        for e in z.infolist():
            name=Path(e.filename).name
            if e.file_size>30000000:raise ValueError("unexpected large entry")
            if name in BINS:
                if name in binaries: raise ValueError("duplicate binary")
                binaries[name]=fingerprint(z.read(e))
            elif e.filename.endswith("/optional/kerosene.zip"):
                with zipfile.ZipFile(io.BytesIO(z.read(e))) as nested:
                    for inner in nested.infolist():
                        if inner.filename.endswith(".asi") and inner.file_size<40000000:
                            binaries["optional/"+Path(inner.filename).name]=fingerprint(nested.read(inner))
    if set(BINS)-set(binaries)-{"vise_kelvaroq_hook.dll"}:raise ValueError("missing components")
    return binaries

def delta(before,after):
    def api(item):
        return {kind+":"+lib+"!"+name for kind in ("imports","delay_imports") for lib,values in item[kind].items() for name in values}
    def code(item):
        return [(s["name"],s["sha256"]) for s in item["sections"] if s["executable"]]
    return dict(same_sha256=before["sha256"]==after["sha256"],
                same_executable_sections=code(before)==code(after),
                same_exports=before["exports"]==after["exports"],
                export_count=len(after["exports"]),
                only_prior_imports=sorted(api(before)-api(after)),only_new_imports=sorted(api(after)-api(before)),
                only_prior_exports=sorted(set(before["exports"])-set(after["exports"])),
                only_new_exports=sorted(set(after["exports"])-set(before["exports"])))
def report(label,items):
    (EVIDENCE/(label+".json")).write_text(json.dumps(items,indent=2,sort_keys=True)+"\n",encoding="utf-8")

if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--archive",type=Path,help="Optional unmodified VISE 1.1.0 Windows Runner ZIP for static comparison")
    parser.add_argument("--replay",action="store_true")
    args=parser.parse_args()
    first=built(LOCAL/"win64")
    report("win64-pe",first)
    (EVIDENCE/"sha256.txt").write_text("".join(x["sha256"]+"  local/win64/"+BINS[n]+"/"+n+"\n" for n,x in first.items()))
    def compare(label,prior,current):
        changes={n:delta(prior[n],current[n]) for n in sorted(prior.keys()&current.keys())}
        if label=="local-vs-replay":
            for n,x in changes.items():
                left,right=[(LOCAL/d/BINS[n]/n).read_bytes() for d in ("win64","replay")]
                diff={i for i,(a,b) in enumerate(zip(left,right)) if a!=b}
                x["differing_bytes"]=len(diff)+abs(len(left)-len(right))
                known=set()
                x["changed_metadata"]=[]
                for field,pos in prior[n]["metadata_offsets"].items():
                    if current[n]["metadata_offsets"].get(field)!=pos:continue
                    section=set(range(pos,pos+4))
                    known.update(section)
                    if section & diff: x["changed_metadata"].append(field)
                x["unexplained_byte_differences"]=len(diff-known)+abs(len(left)-len(right))
        report(label,changes)
        print(label,len(changes),"compared")
        for n,x in changes.items():
            print(n,"identical:",x["same_sha256"],"code:",x["same_executable_sections"],"exports:",x["same_exports"],
                  "imports -/+",len(x["only_prior_imports"]),len(x["only_new_imports"]))
    if args.archive:
        vendor=reference(args.archive)
        report("official-pe",vendor)
        compare("official-vs-local",vendor,first)
    if args.replay:
        replay=built(LOCAL/"replay")
        report("replay-pe",replay)
        compare("local-vs-replay",first,replay)
