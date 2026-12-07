#!/usr/bin/env python3
"""Deeply inspect exact LevelRenderer mixin annotations and target method bytecode."""
import json, pathlib, subprocess, sys, zipfile

ROOT = pathlib.Path(".")
jars = [
    ROOT / "Wurst-Client-v7.57-MC26.3.jar",
    ROOT / "litematica-fabric-26.3-0.29.1.jar",
    ROOT / "malilib-fabric-26.3-0.30.2.jar",
    ROOT / "optifabric-source/build/libs/OptiFabric-Reforged-2.3.4+mc26.3.jar",
]
out=[]
def emit(s=""): out.append(str(s))
def javap(jar, cls, mode="-v"):
    p=subprocess.run(["javap","-classpath",str(jar.resolve()),"-p",mode,cls],capture_output=True,text=True)
    return p.stdout or p.stderr
for jar in jars:
    emit(f"===== {jar} =====")
    if not jar.is_file():
        emit("MISSING")
        continue
    with zipfile.ZipFile(jar) as z:
        names=set(z.namelist())
        emit(f"JAR OK: {z.testzip() is None}; bytes={jar.stat().st_size}")
        if "fabric.mod.json" in names:
            meta=json.loads(z.read("fabric.mod.json"))
            emit(f"MOD: {meta.get('id')} {meta.get('version')}")
            configs=meta.get("mixins",[]) or []
            if isinstance(configs,(str,dict)): configs=[configs]
            for item in configs:
                cfg=item if isinstance(item,str) else item.get("config")
                if not cfg or cfg not in names: continue
                data=json.loads(z.read(cfg))
                pkg=data.get("package","")
                for section in ("mixins","client","server"):
                    for name in data.get(section,[]) or []:
                        if not isinstance(name,str): continue
                        fq=(pkg+"."+name).strip(".")
                        # Keep all LevelRenderer mixins, plus OptiFabric classes mentioning LevelRenderer.
                        if "LevelRenderer" not in fq: continue
                        emit(f"\n--- {cfg} [{section}] {fq} ---")
                        emit(javap(jar,fq))
        if "OptiFabric" in jar.name:
            for name in names:
                if name.endswith(".class") and ("OptifineFixer" in name or "LevelRenderer" in name):
                    fq=name[:-6].replace("/",".")
                    emit(f"\n--- OPTIFABRIC BYTECODE {fq} ---")
                    emit(javap(jar,fq,"-c"))
emit("\n===== REPORT SUMMARY =====")
emit("This is static bytecode/annotation inspection, not a Minecraft runtime test.")
report="\n".join(out)
pathlib.Path("deep-levelrenderer-report.txt").write_text(report,encoding="utf-8")
print(report)
