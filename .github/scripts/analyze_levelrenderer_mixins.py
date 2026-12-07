#!/usr/bin/env python3
"""Trace every mod's LevelRenderer mixin declarations and bytecode references."""
import json, pathlib, re, subprocess, zipfile
ROOT=pathlib.Path(".")
TARGETS=(b"net/minecraft/client/renderer/LevelRenderer", b"net/minecraft/client/renderer/LevelRenderer")
OUT=[]
def emit(s=""): OUT.append(str(s))
for jar in sorted(ROOT.glob("*.jar")):
    emit(f"\n===== {jar.name} ({jar.stat().st_size} bytes) =====")
    try:
        with zipfile.ZipFile(jar) as z:
            bad=z.testzip()
            emit("ZIP: "+("OK" if bad is None else "BAD "+bad))
            names=set(z.namelist())
            configs=set()
            if "fabric.mod.json" in names:
                try:
                    meta=json.loads(z.read("fabric.mod.json"))
                    mix=meta.get("mixins",[]) or []
                    if isinstance(mix,(str,dict)): mix=[mix]
                    for x in mix:
                        cfg=x if isinstance(x,str) else x.get("config")
                        if cfg: configs.add(cfg)
                    emit("MOD: "+str(meta.get("id"))+" "+str(meta.get("version")))
                except Exception as e: emit("fabric.mod.json ERROR "+repr(e))
            configs.update(n for n in names if n.endswith(".mixins.json"))
            seen=set()
            for cfg in sorted(configs):
                if cfg not in names: continue
                try: data=json.loads(z.read(cfg))
                except Exception as e: emit(f"CONFIG ERROR {cfg}: {e}"); continue
                pkg=data.get("package","")
                for section in ("mixins","client","server"):
                    for cls in data.get(section,[]) or []:
                        if not isinstance(cls,str): continue
                        fq=(pkg+"."+cls).strip(".")
                        if fq in seen: continue
                        seen.add(fq)
                        p=subprocess.run(["javap","-classpath",str(jar.resolve()),"-p","-v",fq],capture_output=True,text=True)
                        dump=p.stdout or p.stderr
                        if "LevelRenderer" in dump or "LevelRenderer" in cls:
                            emit(f"\n--- DECLARED {cfg} [{section}] {fq} ---")
                            for line in dump.splitlines():
                                if any(k in line for k in ("LevelRenderer","org/spongepowered/asm/mixin/Mixin","org/spongepowered/asm/mixin/injection/","method=","target=","remap=","require=","expect=","allow=","@At","@Redirect","@Inject","@Modify")):
                                    emit(line.strip())
            hits=[]
            for n in names:
                if n.endswith(".class"):
                    raw=z.read(n)
                    if any(t in raw for t in TARGETS):
                        hits.append(n[:-6].replace("/","."))
            for fq in sorted(set(hits)-seen):
                p=subprocess.run(["javap","-classpath",str(jar.resolve()),"-p","-v",fq],capture_output=True,text=True)
                dump=p.stdout or p.stderr
                if "LevelRenderer" in dump:
                    emit(f"\n--- BYTECODE REF {fq} ---")
                    for line in dump.splitlines():
                        if any(k in line for k in ("LevelRenderer","org/spongepowered/asm/mixin/Mixin","method=","target=","remap=","require=","expect=","allow=")):
                            emit(line.strip())
            emit(f"Mixin configs scanned: {len(configs)}; bytecode LevelRenderer refs: {len(hits)}")
    except zipfile.BadZipFile: emit("INVALID JAR")
report="\n".join(OUT)
pathlib.Path("levelrenderer-mixin-report.txt").write_text(report,encoding="utf-8")
print(report)
