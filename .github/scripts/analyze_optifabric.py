#!/usr/bin/env python3
import json, re, zipfile
from pathlib import Path

ROOT = Path(".")
OF = ROOT / "preview_OptiFine_26.3_HD_U_K3_pre2 (1).jar"
OP = ROOT / "OptiFabric-Reforged-2.3.1-mc26.3.jar"
LOG = ROOT / "latest.log"
out = []
def emit(s=""): out.append(str(s))
def read_json(z, name):
    try: return json.loads(z.read(name).decode("utf-8"))
    except Exception as e:
        emit(f"Could not parse {name}: {e}")
        return {}
def class_strings(data):
    # Class files store many relevant names as modified-UTF8 constants.
    # This deliberately reports candidates, not a decompiled source listing.
    raw = data.decode("latin1", "ignore")
    vals = re.findall(r"[A-Za-z0-9_/$;.<>-]{5,}", raw)
    return sorted(set(v for v in vals if any(k in v.lower() for k in
        ("mixin", "net/minecraft", "net/optifine", "optifabric", "reflector", "render", "extract"))))
def inspect(path, label):
    emit(f"## {label}")
    if not path.exists():
        emit(f"MISSING: {path}")
        return
    emit(f"File size: {path.stat().st_size:,} bytes")
    try:
        with zipfile.ZipFile(path) as z:
            names = z.namelist()
            emit(f"ZIP entries: {len(names)}")
            for meta in ("fabric.mod.json", "META-INF/MANIFEST.MF", "optifabric.mixins.json",
                         "optifabric.refmap.json", "optifine/Config.class"):
                if meta in names:
                    emit(f"Present: {meta}")
            if "fabric.mod.json" in names:
                emit("fabric.mod.json:")
                emit(json.dumps(read_json(z, "fabric.mod.json"), indent=2))
            mixin_files = [n for n in names if n.endswith(".mixins.json") or
                           (n.endswith(".json") and "mixin" in n.lower())]
            for n in mixin_files:
                emit(f"Mixin config {n}:")
                emit(json.dumps(read_json(z, n), indent=2))
            if label == "OptiFabric":
                classes = [n for n in names if n.endswith(".class") and ("mixin" in n.lower() or "plugin" in n.lower())]
                emit(f"Mixin/plugin classes found: {len(classes)}")
                for n in classes:
                    emit(f"Class {n}")
                    for s in class_strings(z.read(n))[:100]:
                        emit(f"  {s}")
            if label == "OptiFine":
                hits = [n for n in names if n.endswith(".class") and
                        any(k in n.lower() for k in ("config.class", "reflector.class", "render"))]
                emit("OptiFine class candidates:")
                for n in hits[:80]: emit(f"  {n}")
                for n in names:
                    if n.endswith(".class") and ("Config" in n or "Version" in n):
                        ss = class_strings(z.read(n))
                        ss = [x for x in ss if any(k in x.lower() for k in ("optifine", "hd_u", "26.3", "pre2", "version"))]
                        if ss:
                            emit(f"Version strings from {n}:")
                            for s in ss[:40]: emit(f"  {s}")
    except Exception as e:
        emit(f"JAR inspection failed: {type(e).__name__}: {e}")
    emit()

inspect(OP, "OptiFabric")
inspect(OF, "OptiFine")
emit("## latest.log validation")
if LOG.exists():
    log = LOG.read_text(errors="replace")
    for term in ("OptiFabric", "OptiFine", "Mixin transformation", "LevelExtractor",
                 "ExceptionInInitializerError", "NoClassDefFoundError", "Caused by:"):
        emit(f"{term}: {'FOUND' if term.lower() in log.lower() else 'NOT FOUND'}")
    emit("Relevant log lines:")
    lines = log.splitlines()
    matches = [i for i, line in enumerate(lines) if any(t.lower() in line.lower() for t in
        ("OptiFabric", "OptiFine", "Mixin transformation", "LevelExtractor",
         "ExceptionInInitializerError", "NoClassDefFoundError", "InvalidMixinException"))]
    selected = set()
    for i in matches:
        selected.update(range(max(0, i-3), min(len(lines), i+7)))
    for i in sorted(selected): emit(f"{i+1}: {lines[i]}")
    if not matches: emit("No OptiFine/OptiFabric startup or crash signatures were found in latest.log.")
else:
    emit("latest.log is missing.")
emit()
emit("## Interpretation")
emit("This report inspects the exact repository JARs and the supplied latest.log.")
emit("It does not claim runtime compatibility. A targeted patch must be based on the failing mixin and exact crash stack.")
Path("optifabric-compatibility-report.txt").write_text("\n".join(out), encoding="utf-8")
print("\n".join(out))
