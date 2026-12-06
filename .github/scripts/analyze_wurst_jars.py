#!/usr/bin/env python3
"""Analyze mod JAR mixins for LevelExtractor references without modifying any mod."""
import json
import pathlib
import subprocess
import tempfile
import zipfile

ROOT = pathlib.Path(".")
TARGET = "net/minecraft/client/renderer/extract/LevelExtractor"
JARS = sorted(p for p in ROOT.glob("*.jar") if p.name != "GLBackendFix-2.0.0.jar")
out = []
summary = []

for jar in JARS:
    out.append(f"\n===== {jar.name} ({jar.stat().st_size} bytes) =====")
    try:
        with zipfile.ZipFile(jar) as z:
            bad = z.testzip()
            out.append(f"ZIP integrity: {'OK' if bad is None else 'BAD: ' + bad}")
            names = set(z.namelist())
            configs = sorted(n for n in names if n.endswith(".mixins.json"))
            if not configs:
                out.append("No Mixin config found.")
                continue

            with tempfile.TemporaryDirectory() as td:
                z.extractall(td)
                for cfg in configs:
                    try:
                        data = json.loads(z.read(cfg))
                    except Exception as exc:
                        out.append(f"CONFIG ERROR {cfg}: {exc}")
                        continue

                    package = data.get("package", "")
                    classes = []
                    for key in ("mixins", "client", "server"):
                        for name in data.get(key, []) or []:
                            if isinstance(name, str):
                                classes.append((package + "." + name).strip("."))
                    out.append(f"Config {cfg}: {len(classes)} declared mixins")
                    matches = []
                    for cls in classes:
                        p = subprocess.run(
                            ["javap", "-classpath", td, "-p", "-v", cls],
                            capture_output=True, text=True
                        )
                        dump = p.stdout or p.stderr
                        if "LevelExtractor" in dump or TARGET in dump:
                            lines = dump.splitlines()
                            selected = [line.strip() for line in lines
                                        if "LevelExtractor" in line
                                        or "org/spongepowered/asm/mixin/Mixin" in line
                                        or "method=" in line
                                        or "value=" in line]
                            matches.append((cls, selected[:100]))
                    if matches:
                        summary.append((jar.name, cfg, [x[0] for x in matches]))
                        out.append("DECLARED MIXINS REFERENCING LevelExtractor:")
                        for cls, lines in matches:
                            out.append(f"--- {cls} ---")
                            out.extend(lines)
                    else:
                        out.append("No declared mixin bytecode reference to LevelExtractor found.")
    except zipfile.BadZipFile:
        out.append("INVALID ZIP/JAR")

out.append("\n===== SUMMARY: LevelExtractor mixin references =====")
if summary:
    for jar, cfg, classes in summary:
        out.append(f"{jar} | {cfg}: " + ", ".join(classes))
else:
    out.append("No direct LevelExtractor references found in declared mixin classes.")
pathlib.Path("mixin-analysis.txt").write_text("\n".join(out), encoding="utf-8")
print("\n".join(out))
