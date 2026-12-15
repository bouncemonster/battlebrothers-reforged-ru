"""Add four display-only strings on top of the exact 20.0.7 camp revision."""
import argparse,runpy,json,hashlib,subprocess
from contextlib import ExitStack
from pathlib import Path
from zipfile import ZipFile
from io import BytesIO
def sha(x):return hashlib.sha256(x).hexdigest()
def need(x,msg):
    if not x:raise ValueError(msg)
KEY='ui/screens/menu/modules/campaign_menu/save_campaign_menu_module.js'
TARGETS={107:('"Cancel"','"Отмена"'),322:("'New Savegame'","'Новое сохранение'"),
         510:('>Name:</div>','>Имя:</div>'),547:("'Enter Name'","'Имя сохранения'")}
def localize(raw):
    need(sha(raw)=='48d4d01983801794dce8c701249b54ff0ddc1a4154349487ee87f7c09994b24a','save module drift')
    lines=raw.splitlines(keepends=True)
    for n,(old,new) in TARGETS.items():
        a,b=old.encode(),new.encode()
        before=lines[n-1]
        need(before.count(a)==1 and b not in before,n)
        lines[n-1]=before.replace(a,b)
        need(lines[n-1].replace(b,a)==before,n)
    return b''.join(lines)
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('core','source','port','out'):parser.add_argument('--'+key,type=Path,required=True)
    args=parser.parse_args()
    need(sha(args.port.read_bytes())=='3927dcd6432a182df45652ad15c058ec529050f223adafe984e253188d40d5bd','unknown port')
    api=runpy.run_path(str(args.port))
    script=args.source/'patches/legends/release-port-20.0.6/build.py'
    tools=api['load_tools'](api['checked'](script,'75852d74b308e2b295b086f9d9b72c90786e5ebe1085a549c60a06db1276dc70'),script)
    pin=dict(size=5573151,entries=4545,sha256='fc3b959e1531f88692e43114bb8786f0e280f2798bcaaa659460ffd5e60cd078')
    with ExitStack() as stack:
        z=tools['pinned_archive'](stack,args.core,pin)
        raw=z.read(KEY)
        result=localize(raw)
        for bad in (raw+b' ',result):
            try:localize(bad)
            except ValueError:pass
            else:raise ValueError('reapplication')
        subprocess.run(['node','--check','-'],input=result,check=True)
        built=tools['rewrite'](z,{KEY:result},4544)
        with ZipFile(BytesIO(built)) as final:need(final.read(KEY)==result and not final.testzip(),'CRC')
    with args.out.open('xb') as f:f.write(built)
    need(sha(args.out.read_bytes())==sha(built),'readback')
    print(json.dumps(dict(input=pin['sha256'],member=KEY,lines=list(TARGETS),changed=1,unchanged=4544,output=sha(built),size=len(built),js_syntax=True,native=False),indent=2))
if __name__=='__main__':main()
