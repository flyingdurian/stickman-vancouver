#!/usr/bin/env python3
"""Package only an actual gate-passed standalone Windows x64 embedded-PCK export."""
import hashlib,json,re,struct,sys,zipfile
from pathlib import Path

def require(ok,reason):
    if not ok:
        raise RuntimeError(reason)

def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

def verify_embedded_pe(path):
    # Godot 4.5.1 Windows fixup_embedded_pck patches the PE "pck" section.
    # Check both its pack header and the Godot pack footer, not just .exe suffix.
    total=path.stat().st_size
    with path.open("rb") as f:
        require(f.read(2)==b"MZ","Windows executable missing DOS header")
        f.seek(0x3c)
        pe=struct.unpack("<I",f.read(4))[0]
        require(0x40<=pe<=total-24,"invalid PE offset")
        f.seek(pe)
        require(f.read(4)==b"PE\0\0","missing PE signature")
        coff=f.read(20)
        machine,sections=struct.unpack_from("<HH",coff)
        opt_size=struct.unpack_from("<H",coff,16)[0]
        require(machine==0x8664,"not AMD64")
        require(1<=sections<=96 and opt_size>=2,"invalid PE section table")
        require(struct.unpack("<H",f.read(2))[0]==0x20b,"not PE32+")
        start=pe+24+opt_size
        require(start+sections*40<=total,"truncated PE section table")
        found=[]
        for i in range(sections):
            f.seek(start+i*40)
            row=f.read(40)
            if row[:8].rstrip(b"\0")==b"pck":
                size,offset=struct.unpack_from("<II",row,16)
                found.append((offset,size))
        require(len(found)==1,"expected exactly one embedded pck section")
        offset,size=found[0]
        require(offset>=start+sections*40 and size>=44 and offset+size<=total,"invalid embedded pack extent")
        f.seek(offset)
        head=f.read(32)
        pad=head.find(b"GDPC")
        require(0<=pad<=7,"missing embedded Godot pack header")
        magic,fmt,major,minor,patch=struct.unpack_from("<4sIIII",head,pad)
        require((major,minor,patch)==(4,5,1),"unexpected embedded Godot version")
        f.seek(offset+size-12)
        pack_bytes,footer=struct.unpack("<Q4s",f.read(12))
        require(footer==b"GDPC" and pack_bytes==size-pad-12,"embedded PCK footer/extent mismatch")
    return {"machine":"AMD64","format":"PE32+","embedded_pck_bytes":pack_bytes,"pck_format":fmt,"godot":"4.5.1-stable"}

def main():
    out,dest=map(Path,sys.argv[1:3])
    source=sys.argv[3]
    require(re.fullmatch(r"[0-9a-f]{40}",source) is not None,"exact source SHA required")
    exe=out/"Windows"/"stickman_rainline_06.exe"
    require(not list(exe.parent.glob("*.pck")),"unexpected external PCK")
    require(not list(exe.parent.glob("*.dll")),"unexpected dependency DLL")
    pe=verify_embedded_pe(exe)
    summaries={}
    for label,folder in [("source",out),("exported_linux",out/"exported_controls")]:
        summaries[label]={}
        for name,rel in [("main","controls-results.json"),("regression","regression/controls-results.json")]:
            raw=json.loads((folder/rel).read_text())
            require(isinstance(raw,dict) and raw and all(v is True for v in raw.values()),f"incomplete {label}/{name}")
            summaries[label][name]={"passed":len(raw),"total":len(raw),"evidence_sha256":digest(folder/rel)}
    sha=digest(exe)
    manifest={"title":"STICKMAN: VANCOUVER — Rainline Yard 06","status":"internal engineering candidate; independent Windows QA and Creative Director acceptance pending",
              "source":source,"engine":pe,"executable":{"name":exe.name,"bytes":exe.stat().st_size,"sha256":sha},
              "validation":summaries,"limitations":["Linux exported runtime tested; native Windows execution not yet independently verified","software-rendered capture and Dummy audio do not establish hardware performance or listening quality","test yard, not production city","no creative sign-off"]}
    readme=f"""STICKMAN: VANCOUVER — RAINLINE YARD 06
Private internal Windows x64 engineering candidate
Source: {source}

Extract this ZIP to a local folder and run stickman_rainline_06.exe.
No Godot editor or separate PCK is required. Unsigned internal executable.
Verify the executable against SHA256SUMS before running.

Controls:
WASD move / steer, Shift sprint, Space vehicle brake.
J light attack, K heavy, L low kick, Shift+L high kick.
J-J-K and J-L are ordinary buffered combination paths; B guard / timed parry.
Q evade, F combat focus, R aim high/body, E interact / enter / exit.
I shop, X cycle vehicle inspection, C switch crash target and reset.
T reset current arena, Y toggle original/stylized character look.
V releases the one-shot independent impact sled in the reinforced test bay.
Escape quit.

Playtest targets: deep front/rear/side damage, detachable doors/wheels and
persistent wreck, physical chain reactions, planted movement/combos, high
kick launch, local injuries, varied NPC defense and earned Puff Paddle.
Engineering checks do not establish creative quality.
Native Windows execution, audio listening and performance require independent QA.
"""
    dest.mkdir(parents=True,exist_ok=True)
    package=dest/f"STICKMAN_VANCOUVER_Rainline_Yard_06_{source[:12]}_Windows.zip"
    tmp=package.with_suffix(".zip.tmp")
    try:
        with zipfile.ZipFile(tmp,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
            z.write(exe,exe.name)
            z.writestr("README.txt",readme)
            z.writestr("SHA256SUMS",f"{sha}  {exe.name}\n")
            z.writestr("CANDIDATE_MANIFEST.json",json.dumps(manifest,indent=2)+"\n")
        with zipfile.ZipFile(tmp) as z:
            require(z.testzip() is None,"candidate ZIP CRC error")
            require(set(z.namelist())=={exe.name,"README.txt","SHA256SUMS","CANDIDATE_MANIFEST.json"},"unexpected package files")
            with z.open(exe.name) as f:
                require(hashlib.file_digest(f,"sha256").hexdigest()==sha,"candidate payload SHA mismatch")
        tmp.replace(package)
    finally:
        if tmp.exists():tmp.unlink()
    print("ENGINE013_WINDOWS_PACKAGE",package.name,"sha256="+digest(package),"exe_sha256="+sha,"embedded_pck_bytes="+str(pe["embedded_pck_bytes"]))

if __name__=="__main__":
    main()
