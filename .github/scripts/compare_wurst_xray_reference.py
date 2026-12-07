#!/usr/bin/env python3
"""Compare Wurst 1.21.11 reference and MC 26.3 mixin declarations and X-ray bytecode."""
import json, pathlib, subprocess, zipfile

ROOT = pathlib.Path(".")
JARS = [
    ROOT / "Wurst-Client-v7_57-MC1_21_11-OptiFine.jar",
    ROOT / "Wurst-Client-v7.57-MC26.3.jar",
]
TERMS = ("xray", "blockrenderer", "chunkrenderer", "renderlayer", "worldrenderer",
         "levelrenderer", "sodium", "optifine", "occlusion", "blockrender")
out = []

for jar in JARS:
    out.append("\n" + "=" * 88)
    out.append(f"JAR: {jar.name}")
    if not jar.exists():
        out.append("MISSING")
        continue
    out.append(f"SIZE: {jar.stat().st_size}")
    try:
        with zipfile.ZipFile(jar) as z:
            names = set(z.namelist())
            bad = z.testzip()
            out.append(f"ZIP: {'OK' if bad is None else 'BAD: ' + bad}")
            metadata = {}
            if "fabric.mod.json" in names:
                metadata = json.loads(z.read("fabric.mod.json"))
                out.append("FABRIC MIXIN DECLARATIONS:")
                declared = metadata.get("mixins", []) or []
                if isinstance(declared, (str, dict)): declared = [declared]
                configs = []
                for entry in declared:
                    cfg = entry if isinstance(entry, str) else entry.get("config")
                    if cfg: configs.append(cfg)
            else:
                configs = []
            configs = sorted(set(configs + [n for n in names if n.endswith(".mixins.json")]))
            classes = set()
            for cfg in configs:
                if cfg not in names: continue
                try:
                    data = json.loads(z.read(cfg))
                except Exception as exc:
                    out.append(f"CONFIG ERROR {cfg}: {exc}")
                    continue
                package = data.get("package", "")
                out.append(f"  CONFIG {cfg} package={package}")
                for section in ("mixins", "client", "server"):
                    entries = data.get(section, []) or []
                    if entries: out.append(f"    [{section}]")
                    for item in entries:
                        if not isinstance(item, str): continue
                        fqcn = (package + "." + item).strip(".")
                        classes.add(fqcn)
                        out.append("      " + fqcn)
            out.append("MIXIN CONFIG ROOT FIELDS: " + json.dumps(
                {k: v for k, v in data.items() if k not in ("mixins", "client", "server")},
                sort_keys=True))
            out.append("X-RAY / RENDER RELATED MIXIN CLASS BYTECODE:")
            # Dump the complete plugin decision logic; older Wurst builds may
            # selectively disable OptiFine-conflicting X-ray mixins here.
            plugin_class = "net.wurstclient.WurstMixinPlugin"
            if plugin_class.replace(".", "/") + ".class" in names:
                out.append("\\n--- FULL MIXIN PLUGIN BYTECODE " + plugin_class + " ---")
                p = subprocess.run(["javap", "-classpath", str(jar.resolve()), "-p", "-c", "-v", plugin_class],
                                   capture_output=True, text=True)
                out.append(p.stdout or p.stderr)
            # Restrict javap to relevant declared mixins and X-ray/render class names.
            # Scanning every class constant pool for generic words such as "render"
            # makes the comparison needlessly slow without identifying extra mixins.
            hits = [name[:-6].replace("/", ".") for name in sorted(names)
                    if name.endswith(".class") and any(t in name.lower() for t in TERMS)]
            relevant_declared = {c for c in classes if any(t in c.lower() for t in TERMS)}
            for cls in sorted(set(hits) | relevant_declared):
                out.append(f"\n--- javap {cls} ---")
                p = subprocess.run(["javap", "-classpath", str(jar.resolve()), "-p", "-v", cls],
                                   capture_output=True, text=True)
                dump = p.stdout or p.stderr
                lines = dump.splitlines()
                keep = []
                for i, line in enumerate(lines):
                    if any(t in line.lower() for t in TERMS) or any(k in line for k in (
                        "org.spongepowered.asm.mixin.Mixin", "org.spongepowered.asm.mixin.injection",
                        "org.spongepowered.asm.mixin.Shadow", "org.spongepowered.asm.mixin.Unique",
                        "method=", "at=", "target=", "ordinal=", "remap=", "require=",
                        "expect=", "allow=", "cancellable=")):
                        keep.extend(lines[max(0, i-1):min(len(lines), i+2)])
                out.extend(dict.fromkeys(x.rstrip() for x in keep))
                if not keep: out.append("(No matching annotation/constant lines; inspect class name and method list above.)")
    except Exception as exc:
        out.append(f"ERROR: {type(exc).__name__}: {exc}")

# Explicitly report X-ray feature entry points separately from rendering mixins.
# This helps distinguish the feature implementation from optional renderer hooks.
for jar in JARS:
    if not jar.exists():
        continue
    out.append("\\nX-RAY FEATURE CLASS CHECK: " + jar.name)
    try:
        with zipfile.ZipFile(jar) as z:
            names = set(z.namelist())
            xray_classes = sorted(n for n in names if n.endswith(".class") and
                                  ("xray" in n.lower() or "xrayhack" in n.lower()))
            out.append(f"  X-ray-related class files: {len(xray_classes)}")
            for name in xray_classes:
                out.append("  " + name)
            out.append("  XRayHack present: " +
                       str("net/wurstclient/hacks/XRayHack.class" in names))
    except Exception as exc:
        out.append(f"  X-ray class scan error: {exc}")

report = "\\n".join(out) + "\\n"
pathlib.Path("wurst-xray-reference-comparison.txt").write_text(report, encoding="utf-8")
print(report)
