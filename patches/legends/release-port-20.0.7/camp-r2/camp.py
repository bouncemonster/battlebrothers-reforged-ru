"""Two string edits for Legends 20.0.7 RU. No dependency or profile changes."""
from pathlib import Path
from contextlib import ExitStack
from hashlib import sha256
import argparse, json, os, runpy, zipfile

MEMBER="scripts/states/world/camp_manager.nut"
BEFORE="77dded1902e021cca3bbdd35b238b95e34b236321eeaea798d6be24b8d715c06"
R1="0c056f7639717bad29e9a00c80bf4615227082794a73870f4ec190e354aff87a"
AUTHOR="6270e593041efcae007e71f6b13cf6d7003742cbd294e39e92ef6cf420c4aaa4"
PORT="3927dcd6432a182df45652ad15c058ec529050f223adafe984e253188d40d5bd"
TITLE="Лагерь отряда «"
SUBTITLE="Пока отряд на привале, распределите обязанности в лагере."
PROOF="dd5cd598dda30f984ddbccd065298adf6dfedce49bc3d206b31f1f5eef208c9f"

def sha(raw):
    return sha256(raw).hexdigest()

def need(value,message):
    if not value: raise ValueError(message)

def localize(raw):
    need(sha(raw)==BEFORE,"Unexpected camp script")
    rows=raw.splitlines(keepends=True)
    label,subtitle=rows[548:550]
    left,expr=label.split(b" = ")
    company=expr.split(b" + ")[0]
    need(left.strip()==b"Title" and company==b"::World.Assets.getName()" and subtitle.strip().startswith(b"SubTitle = "),"Header shape")
    rows[548]=left+b' = "'+TITLE.encode()+b'" + '+company+' + "»",\n'.encode()
    rows[549]=subtitle.split(b'"')[0]+b'"'+SUBTITLE.encode()+b'",\n'
    after=b"".join(rows)
    need([i for i,(before,now) in enumerate(zip(raw.splitlines(),after.splitlines()),1) if before!=now]==[549,550],"Extra edits")
    need(after.count(company)==raw.count(company) and after.count(TITLE.encode())==after.count(SUBTITLE.encode())==1,"Lost dynamic company name")
    return after

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port",type=Path,required=True)
    parser.add_argument("--source",type=Path,required=True)
    parser.add_argument("--core",type=Path,required=True)
    parser.add_argument("--out",type=Path)
    option=parser.add_mutually_exclusive_group(required=True)
    option.add_argument("--compiler",type=Path)
    option.add_argument("--proof",type=Path)
    args=parser.parse_args()
    need(sha(args.port.read_bytes())==PORT,"Use exact 20.0.7 recipe")
    api=runpy.run_path(str(args.port))
    legacy=args.source/"patches/legends/release-port-20.0.6/build.py"
    tools=api["load_tools"](api["checked"](legacy,"75852d74b308e2b295b086f9d9b72c90786e5ebe1085a549c60a06db1276dc70"),legacy)
    fingerprint=sha(args.core.read_bytes())
    need(fingerprint==R1 or (args.out is None and fingerprint==AUTHOR),"Output requires exact localized R1")
    if args.out:need(not os.path.lexists(args.out),"Use fresh output")
    with ExitStack() as stack:
        pin=dict(size=5573055 if fingerprint==R1 else 5539978,entries=4545,sha256=fingerprint)
        archive=tools["pinned_archive"](stack,args.core,pin)
        raw=archive.read(MEMBER)
        body=localize(raw)
        for bad in (raw+b" ",body):
            try:localize(bad)
            except ValueError:pass
            else:raise ValueError("Reapplication must fail")
        if args.compiler:
            compiled=api["smoke"](args.compiler.resolve(),{MEMBER:body})[MEMBER]
        else:
            compiled=json.loads(api["checked"](args.proof,PROOF))["compile"]
        need(compiled["returncode"]==0 and sha(body)==compiled["source_sha256"],"Compile evidence differs")
        result=dict(input=fingerprint,member=MEMBER,before=BEFORE,after=sha(body),edited_lines=[549,550],
                    compile=compiled,compiler_sha256=api["COMPILER"],fresh_compile=bool(args.compiler),
                    installed=False,native_verified=False)
        if fingerprint==R1:
            built=tools["rewrite"](archive,{MEMBER:body},4544)
            result.update(output_sha256=sha(built),output_size=len(built),unchanged=4544)
            if args.out:
                with args.out.open("xb") as file:file.write(built)
                need(args.out.read_bytes()==built,"Readback failed")
    print(json.dumps(result,indent=2))

if __name__=="__main__":main()
