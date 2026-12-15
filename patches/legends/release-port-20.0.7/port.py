"""Independent 20.0.7 RU rebase. Review needs no assets. Delivery always requires the complete pinned asset ZIP."""
from pathlib import Path
from contextlib import ExitStack
from hashlib import sha256
import hashlib
import argparse, json, os, subprocess, tempfile, zlib

HERE=Path(__file__).resolve().parent
BASE="4e7bdb3e3ba20890ce684e06d575614fb7652aee"
CORE=dict(name="mod_legends-20.0.7.zip",size=5539978,entries=4545,sha256="6270e593041efcae007e71f6b13cf6d7003742cbd294e39e92ef6cf420c4aaa4")
ASSETS=dict(name="mod_legends-assets-20.0.7.zip",size=399451235,entries=9978,sha256="013773a4891870c38cdeb25d0d63af8ad732e0d42adb144df69f6782dbf42b64")
CONTRACT="scripts/contracts/contracts/legend_preemptive_beasts_contract.nut"
OLD_LINE_SHA="a523b9171adc02848de2718791b46ac58b08e3260afde98f975fef3b825202c5"
NEW_LINE_SHA="e3e6d9e028334421a42f8644d7d1d6dbccfa556523a57773a7a0ea1222572147"
PROOF_SHA="57c5987ab8e4cadba2f3773ade078cd908e194af3a085ec307cfeeac5c0c4eeb"
PRELOAD="scripts/!mods_preload/zzz_bbru_legends20_ru.nut"
ASSET_MEMBER="scripts/!mods_preload/mod_legends_assets.nut"
COMPILER="9c56f6d0961bd602fcf2cfaec045e8ad5bb1fda4eba774c8f119bc50ab42fc57"

def need(condition,message):
    if not condition: raise ValueError(message)

def sha(data):
    return sha256(data).hexdigest()

def checked(path,pin):
    data=path.read_bytes()
    need(sha(data)==pin,"Pin differs: "+str(path))
    return data

def require_assets(review,assets):
    need((review and assets is None) or (not review and assets is not None and assets.name==ASSETS["name"]),
         "Full verification and output require the original 20.0.7 asset archive")

def replace_once(old,new,translated,before,after):
    need(before!=after and old.count(before)==translated.count(before)==1 and old.replace(before,after)==new,
         "Author contract delta or localized preimage changed")
    result=translated.replace(before,after)
    need(result.count(after)==1 and result.replace(after,before)==translated,"Non-reversible contract change")
    return result

def merge_contract(old,new,translated):
    left=old.splitlines(keepends=True)
    right=new.splitlines(keepends=True)
    need(len(left)==len(right)==1387 and sha(left[109])==OLD_LINE_SHA and sha(right[109])==NEW_LINE_SHA,
         "Unexpected upstream contract line")
    return replace_once(old,new,translated,left[109],right[109])

def streaming_digest(stream,algorithm):
    need(algorithm=="sha256","Unsupported digest")
    result=sha256()
    for chunk in iter(lambda:stream.read(256*1024),b""):
        result.update(chunk)
    return result

def load_tools(code,filename):
    # The unchanged, pinned 206 builder imports hashlib.file_digest (Python 3.11+).
    # Provide it only during module import in this single-process CLI.
    tools={"__name__":"pinned_206","__file__":str(filename)}
    fallback=not hasattr(hashlib,"file_digest")
    if fallback:hashlib.file_digest=streaming_digest
    try:
        exec(compile(code,str(filename),"exec"),tools)
    finally:
        if fallback:del hashlib.file_digest
    return tools

def inherited(proof,sources):
    evidence=json.loads(checked(proof,PROOF_SHA))
    rows=evidence["compiled"]
    need(evidence["compiler_sha256"]==COMPILER and len(rows)==4 and rows.keys()==sources.keys()
         and all(row["returncode"]==0 and sha(sources[k])==row["source_sha256"]
                 for k,row in rows.items()),"Prior compile evidence does not cover these exact sources")
    return rows

def edit_preload(data):
    need(sha(data)=="c53ca0b919fd496f737ac17169fbcfb44e96c46d39a2b5bcf1028d4a686a6ce3","RU 206 preload differs")
    changed=data.replace(b"20.0.6",b"20.0.7")
    need(data.count(b"20.0.6")==4 and [i for i,(a,b) in enumerate(zip(data.splitlines(),changed.splitlines()),1) if a!=b]==[12,19,20]
         and sha(changed)=="0708af08380dc819ac2559e421d7e90cd333084e28b70be37c2a49e8416fed16","Unexpected dependency changes")
    return changed

def smoke(compiler,sources):
    checked(compiler,COMPILER)
    outcome={}
    with tempfile.TemporaryDirectory(dir=HERE,prefix="compile-") as work:
        for i,(member,body) in enumerate(sources.items()):
            src=Path(work)/f"{i}.nut"
            dst=src.with_suffix(".cnut")
            src.write_bytes(body)
            code=subprocess.run([str(compiler),"-c","-o",str(dst),str(src)],cwd=work,capture_output=True,timeout=12)
            need(code.returncode==0 and dst.is_file() and dst.stat().st_size>0 and src.read_bytes()==body,
                 "Compilation failed: "+member+" "+code.stderr[:240].decode(errors="replace"))
            outcome[member]=dict(source_sha256=sha(body),compiled_sha256=sha(dst.read_bytes()),returncode=0)
    return outcome

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source",type=Path,required=True,help="Battle Brothers public-source root")
    parser.add_argument("--artifacts",type=Path,default=HERE.parents[1])
    parser.add_argument("--core",type=Path,default=HERE/CORE["name"])
    parser.add_argument("--assets",type=Path)
    compiler=parser.add_mutually_exclusive_group(required=True)
    compiler.add_argument("--compiler",type=Path)
    compiler.add_argument("--validated-compiles",type=Path,help="Pinned four-source Windows receipt")
    parser.add_argument("--receipt",type=Path)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--review-only",action="store_true")
    mode.add_argument("--verify-only",action="store_true")
    mode.add_argument("--out",type=Path)
    args=parser.parse_args()
    require_assets(args.review_only,args.assets)
    for target in (args.receipt,args.out):
        if target is not None:need(not os.path.lexists(target),"Use a fresh destination")
    a=args.artifacts
    patches=args.source/"patches/legends"
    prior=patches/"release-port-20.0.6"
    code=checked(prior/"build.py","75852d74b308e2b295b086f9d9b72c90786e5ebe1085a549c60a06db1276dc70")
    tools=load_tools(code,prior/"build.py")
    m=json.loads(checked(prior/"manifest.json",tools["MANIFEST_SHA256"]))
    verification=json.loads(checked(prior/"verification.json","2d818944fe8150f65f503ff8884e2ad34e046881a20d2b9eadedcd35ef157ae7"))
    source=a/"legends-upstream-20.0.6-20261213"
    ru=source/"ru-port-r1/build-r1"
    pins=m["archives"]
    archive=tools["pinned_archive"]
    pipeline=patches/"camp-events-20.0.4-20.0.5/build.py"
    dataset=patches/"escaped-slaves-20.0.5/translations.json"
    with ExitStack() as stack:
        old=archive(stack,source/pins["new_core"]["name"],pins["new_core"])
        author=archive(stack,args.core,CORE)
        def ru_input(name,entries):
            item=verification["outputs"][name]
            return archive(stack,ru/name,dict(size=item["bytes"],entries=entries,sha256=item["sha256"]))
        russian=ru_input("mod_legends-20.0.6-bbru-r1.zip",4544)
        companion=ru_input("mod_bbru_legends_ru-20.0.6-r1.zip",49)
        with ExitStack() as legacy:
            o205=archive(legacy,a/"battle-brothers-legends205-20261211"/pins["official_205"]["name"],pins["official_205"])
            r205=archive(legacy,a/"legends-origin-intros-20261211-r1/build-20.0.5"/pins["baseline_205"]["name"],pins["baseline_205"])
            data=tools["transfer_members"](o205,r205,old,m["transfer"])
            c205=archive(legacy,a/"simundis-deck-fleet-20261212-08d9/town-details/compact"/pins["companion_205"]["name"],pins["companion_205"])
            prev=tools["port_preload"](c205,m["companion"])
            need(c205.namelist()==companion.namelist() and all(companion.read(k)==prev.get(k,c205.read(k)) for k in c205.namelist()),"Companion preimage changed")
        del o205,r205,c205
        events=tools["translate_escaped"](author,m["escaped"],pipeline.read_bytes(),dataset.read_bytes(),str(pipeline))
        need(not events.keys()&data.keys(),"Event overlap")
        data.update(events)
        need(len(data)==78 and old.namelist()==russian.namelist() and
             all(russian.read(k)==data.get(k,old.read(k)) for k in old.namelist()),"206 local layer differs")
        names=set(author.namelist())
        need(set(old.namelist())<=names and names-set(old.namelist())=={"mod_legends/config/z_legends_runechosen_runes.nut"},"Unexpected author inventory")
        delta={k:sha(author.read(k)) for k in names if k not in old.NameToInfo or old.read(k)!=author.read(k)}
        delta_pin=sha(json.dumps(delta,sort_keys=True,separators=(",",":")).encode())
        need(delta_pin=="5deb3e87fd540ca0bb4207420f28925084609a0dac1d9d5571505b086e4ba2f6"
             and len(delta)==453 and delta.keys()&data.keys()=={CONTRACT},"Unexpected author change or conflict")
        data[CONTRACT]=merge_contract(old.read(CONTRACT),author.read(CONTRACT),data[CONTRACT])
        need(sha(data[CONTRACT])=="043ec681b8f7ad0573b3e7f713171ccb761f65a89cda8fc903ae70c031b49408","Unexpected contract output")
        protected=set(m["required_new_ui"])|set(m["preserve_authored_changes"])
        need(protected<=names and not protected&data.keys(),"Protected UI or source would change")
        registration=author.read("scripts/!mods_preload/register_legends.nut")
        need(b'Version = "20.0.7"' in registration and b'"mod_legends_assets(>=20.0.7)"' in registration,"Author dependency differs")
        companion_changes={PRELOAD:edit_preload(companion.read(PRELOAD))}
        all_names=names|set(companion.namelist())
        need(len({k.casefold() for k in all_names})==len(names)+49,"Cross-package collision")
        moved=set(m["removed_core_now_in_assets"])
        need(not moved&all_names,"Previously moved PNG in another package")
        if not args.review_only:
            assets=archive(stack,args.assets,ASSETS)
            asset_names=set(assets.namelist())
            need(moved<=asset_names and not {k.casefold() for k in asset_names}&{k.casefold() for k in all_names},
                 "Assets overlap or moved PNGs missing")
            need(sha(assets.read(ASSET_MEMBER))=="503e9e2443272325e367e60c63ef2ec5a0a3b03d1460f084294649808bfbf1d6"
                 and sha("\n".join(sorted(asset_names)).encode())=="51a0a1e5b2efeb95cb7cf0d697100e65c92e62e3b62ef80d4acefb77cb30ed73",
                 "Assets inventory or preload mismatch")
        outputs={"mod_legends-20.0.7-bbru-r1.zip":tools["rewrite"](author,data,4467),
                 "mod_bbru_legends_ru-20.0.7-r1.zip":tools["rewrite"](companion,companion_changes,48)}
    focus={CONTRACT:data[CONTRACT],**events,**companion_changes}
    compiled=inherited(args.validated_compiles,focus) if args.validated_compiles else smoke(args.compiler.resolve(),focus)
    result=dict(status="CORE_COMPANION_REVIEW_ONLY" if args.review_only else "BUILT" if args.out else "VERIFIED_IN_MEMORY",
                base_revision=BASE,core=CORE,assets_required=ASSETS,assets_full_verified=not args.review_only,
                installed=False,native_verified=False,author_edits=452,author_additions=1,author_delta_sha256=delta_pin,
                transferred_unchanged=77,merged=[CONTRACT],core_author_unchanged=4467,companion_unchanged=48,
                compiler_sha256=COMPILER,compiled=compiled,
                compile_evidence="inherited_exact_hashes" if args.validated_compiles else "fresh_windows",
                compile_receipt_sha256=PROOF_SHA if args.validated_compiles else None,
                outputs={name:dict(sha256=sha(body),bytes=len(body)) for name,body in outputs.items()},
                zlib=zlib.ZLIB_RUNTIME_VERSION,recipe_sha256=sha(Path(__file__).read_bytes()))
    receipt=(json.dumps(result,indent=2)+"\n").encode()
    if args.out:
        args.out.mkdir(exist_ok=False)
        for name,body in outputs.items():
            dest=args.out/name
            with dest.open("xb") as f:f.write(body)
            checked(dest,sha(body))
        with (args.out/"build-receipt.json").open("xb") as f:f.write(receipt)
    if args.receipt:
        with args.receipt.open("xb") as f:f.write(receipt)
    print(receipt.decode())

if __name__=="__main__":main()
