import json, pathlib, zipfile, subprocess, tempfile

ROOT = pathlib.Path(".")
JARS = sorted(ROOT.glob("Wurst-Client-*.jar"))
out = []
for jar in JARS:
    out.append(f"\n===== {jar.name} ({jar.stat().st_size} bytes) =====")
    with zipfile.ZipFile(jar) as z:
        bad = z.testzip()
        out.append(f"ZIP integrity: {'OK' if bad is None else 'BAD: '+bad}")
        names = z.namelist()
        out.append("Xray-named entries:")
        out.extend("  " + n for n in names if "xray" in n.lower())
        out.append("Mixin configuration files:")
        configs = [n for n in names if n.endswith(".mixins.json") or n.endswith("mixins.json")]
        for cfg in configs:
            out.append(f"--- {cfg} ---")
            try:
                data = json.loads(z.read(cfg))
                out.append(json.dumps(data, indent=2))
            except Exception as e:
                out.append(f"Could not parse: {e}")
        # Decompile bytecode signatures for Xray-named classes and mixin classes named in configs.
        targets = set(n[:-6].replace("/", ".") for n in names if n.endswith(".class") and ("xray" in n.lower() or "plugin" in n.lower() or "bbemodcompat" in n.lower() or "levelextractor" in n.lower() or "remoteview" in n.lower()))
        for cfg in configs:
            try:
                data = json.loads(z.read(cfg))
                pkg = data.get("package", "")
                if data.get("plugin"):
                    targets.add(data["plugin"])
                for key in ("mixins", "client", "server"):
                    for cls in data.get(key, []) or []:
                        if isinstance(cls, str):
                            targets.add((pkg + "." + cls).strip("."))
            except Exception:
                pass
        if targets:
            with tempfile.TemporaryDirectory() as td:
                z.extractall(td)
                for cls in sorted(targets):
                    out.append(f"--- javap {cls} ---")
                    p = subprocess.run(["javap", "-classpath", td, "-p", "-c", "-v", cls],
                                       capture_output=True, text=True)
                    out.append((p.stdout or p.stderr)[:18000])
        else:
            out.append("No Xray-named classes or mixin targets found.")
pathlib.Path("wurst-analysis.txt").write_text("\n".join(out), encoding="utf-8")
print("\n".join(out)[:55000])
