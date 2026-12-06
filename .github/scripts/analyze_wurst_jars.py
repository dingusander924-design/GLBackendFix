#!/usr/bin/env python3
"""Inspect every mod JAR for declared and bytecode-level LevelExtractor mixin targets."""
import json
import pathlib
import subprocess
import zipfile

ROOT = pathlib.Path(".")
NEEDLES = (b"LevelExtractor", b"net/minecraft/client/renderer/extract/LevelExtractor")
JARS = sorted(p for p in ROOT.glob("*.jar") if p.name != "GLBackendFix-2.0.0.jar")
out = []

def add_class(jar, class_name, reason):
    p = subprocess.run(
        ["javap", "-classpath", str(jar.resolve()), "-p", "-v", class_name],
        capture_output=True, text=True
    )
    dump = p.stdout or p.stderr
    lines = dump.splitlines()
    selected = []
    for i, line in enumerate(lines):
        if any(k in line for k in (
            "LevelExtractor", "org/spongepowered/asm/mixin/Mixin",
            "method=", "at=", "value=", "target=", "remap=",
            "require=", "expect=", "allow=", "MixinExtras"
        )):
            selected.extend(lines[max(0, i-1):min(len(lines), i+2)])
    out.append(f"--- {class_name} [{reason}] ---")
    out.extend(dict.fromkeys(x.strip() for x in selected))
    if p.returncode and not dump:
        out.append(f"javap failed with exit code {p.returncode}")

for jar in JARS:
    out.append(f"\n===== {jar.name} ({jar.stat().st_size} bytes) =====")
    try:
        with zipfile.ZipFile(jar) as z:
            bad = z.testzip()
            out.append(f"ZIP integrity: {'OK' if bad is None else 'BAD: ' + bad}")
            names = set(z.namelist())
            candidates = set()

            # Fabric metadata can point to mixin configs whose names do not end in .mixins.json.
            if "fabric.mod.json" in names:
                try:
                    meta = json.loads(z.read("fabric.mod.json"))
                    declared = meta.get("mixins", []) or []
                    if isinstance(declared, (str, dict)):
                        declared = [declared]
                    for entry in declared:
                        cfg = entry if isinstance(entry, str) else entry.get("config")
                        if cfg and cfg in names:
                            out.append(f"Fabric metadata mixin config: {cfg}")
                            try:
                                data = json.loads(z.read(cfg))
                                package = data.get("package", "")
                                for key in ("mixins", "client", "server"):
                                    for name in data.get(key, []) or []:
                                        if isinstance(name, str):
                                            candidates.add((package + "." + name).strip("."))
                            except Exception as exc:
                                out.append(f"CONFIG ERROR {cfg}: {exc}")
                except Exception as exc:
                    out.append(f"fabric.mod.json parse error: {exc}")

            # Also inspect standalone mixin configs and every class containing the target name.
            configs = sorted(n for n in names if n.endswith(".mixins.json"))
            for cfg in configs:
                try:
                    data = json.loads(z.read(cfg))
                    package = data.get("package", "")
                    for key in ("mixins", "client", "server"):
                        for name in data.get(key, []) or []:
                            if isinstance(name, str):
                                candidates.add((package + "." + name).strip("."))
                except Exception as exc:
                    out.append(f"CONFIG ERROR {cfg}: {exc}")

            bytecode_hits = []
            for name in names:
                if name.endswith(".class"):
                    raw = z.read(name)
                    if any(n in raw for n in NEEDLES):
                        bytecode_hits.append(name[:-6].replace("/", "."))
            candidates.update(bytecode_hits)
            out.append(f"Mixin/class candidates to inspect: {len(candidates)}")
            matches = 0
            for cls in sorted(candidates):
                p = subprocess.run(
                    ["javap", "-classpath", str(jar.resolve()), "-p", "-v", cls],
                    capture_output=True, text=True
                )
                dump = p.stdout or p.stderr
                if any(n.decode() in dump for n in NEEDLES):
                    matches += 1
                    add_class(jar, cls, "bytecode references LevelExtractor")
            if matches == 0:
                out.append("No LevelExtractor class references found.")
    except zipfile.BadZipFile:
        out.append("INVALID ZIP/JAR")

out.append("\n===== END OF ANALYSIS =====")
report = "\n".join(out)
pathlib.Path("mixin-analysis.txt").write_text(report, encoding="utf-8")
print(report)
