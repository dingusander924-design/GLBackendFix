#!/usr/bin/env python3
"""Find Wurst mixins whose bytecode directly targets LevelExtractor."""
import json
import pathlib
import subprocess
import tempfile
import zipfile

ROOT = pathlib.Path(".")
JARS = sorted(ROOT.glob("Wurst-Client-*.jar"))
TARGET = "net/minecraft/client/renderer/extract/LevelExtractor"
out = []

for jar in JARS:
    out.append(f"\\n===== {jar.name} ({jar.stat().st_size} bytes) =====")
    with zipfile.ZipFile(jar) as z:
        bad = z.testzip()
        out.append(f"ZIP integrity: {'OK' if bad is None else 'BAD: ' + bad}")
        names = set(z.namelist())
        configs = [n for n in names if n.endswith(".mixins.json")]
        with tempfile.TemporaryDirectory() as td:
            z.extractall(td)
            for cfg in sorted(configs):
                data = json.loads(z.read(cfg))
                package = data.get("package", "")
                classes = []
                for key in ("mixins", "client", "server"):
                    for name in data.get(key, []) or []:
                        if isinstance(name, str):
                            classes.append((package + "." + name).strip("."))
                out.append(f"Config {cfg}: {len(classes)} declared mixins")
                matches = []
                xray = []
                for cls in classes:
                    p = subprocess.run(
                        ["javap", "-classpath", td, "-p", "-v", cls],
                        capture_output=True, text=True
                    )
                    dump = p.stdout or p.stderr
                    if TARGET in dump or "LevelExtractor" in dump:
                        matches.append((cls, dump))
                    if "xray" in cls.lower():
                        xray.append((cls, dump))
                out.append("MIXINS REFERENCING LEVEL EXTRACTOR:")
                if not matches:
                    out.append("  NONE FOUND in declared mixin class bytecode")
                for cls, dump in matches:
                    out.append(f"--- {cls} ---")
                    lines = dump.splitlines()
                    selected = [line for line in lines if "LevelExtractor" in line or "Mixin;" in line or "value=" in line]
                    out.extend(selected[:100])
                out.append("XRAY MIXIN TARGET ANNOTATIONS:")
                for cls, dump in xray:
                    lines = dump.splitlines()
                    annotations = [line for line in lines if "org/spongepowered/asm/mixin/Mixin" in line or "LevelExtractor" in line or "net/minecraft/client/renderer" in line]
                    out.append(f"--- {cls} ---")
                    out.extend(annotations[:60])
pathlib.Path("wurst-analysis.txt").write_text("\\n".join(out), encoding="utf-8")
print("\\n".join(out))
