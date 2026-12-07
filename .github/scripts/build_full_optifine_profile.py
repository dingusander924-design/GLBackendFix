#!/usr/bin/env python3
"""Assemble a complete, reproducible OptiFine-first Minecraft 26.3 test profile.

Performs archive integrity, metadata, duplicate-mod, mixin-config, class-presence,
feature-preservation, hash, and package checks. Does not claim runtime success.
"""
from pathlib import Path
import hashlib, json, zipfile

root = Path.cwd()
out = root / "OptiFine-26.3-Full-Test-Profile"
out.mkdir(exist_ok=True)
profile = out / "mods"
profile.mkdir(exist_ok=True)

sources = {
    "preview_OptiFine_26.3_HD_U_K3_pre2.jar": root / "preview_OptiFine_26.3_HD_U_K3_pre2 (1).jar",
    "OptiFabric-Reforged-2.3.4+mc26.3.jar": root / "optifabric-source/build/libs/OptiFabric-Reforged-2.3.4+mc26.3.jar",
    "GLBackendFix-2.0.0.jar": root / "build/libs/GLBackendFix-2.0.0.jar",
    "Wurst-Client-v7.57-MC26.3.jar": root / "Wurst-Client-v7.57-MC26.3.jar",
    "litematica-fabric-26.3-0.29.1.jar": root / "litematica-fabric-26.3-0.29.1.jar",
    "malilib-fabric-26.3-0.30.2.jar": root / "malilib-fabric-26.3-0.30.2.jar",
}
checks=[]
def ok(name, detail): checks.append(f"PASS | {name} | {detail}")
def fail(name, detail): raise SystemExit(f"FAIL | {name} | {detail}")

metas={}
for dest, src in sources.items():
    if not src.is_file(): fail("required input", f"missing {src}")
    try:
        with zipfile.ZipFile(src) as z:
            bad=z.testzip()
            if bad: fail("zip integrity", f"{src.name}: {bad}")
            names=set(z.namelist())
            if dest.startswith("preview_OptiFine"):
                if not any(n.endswith("net/optifine/Config.class") for n in names):
                    fail("OptiFine signature", "Config.class missing")
                ok("OptiFine signature", "K3 pre2 contains net/optifine/Config.class")
            else:
                if "fabric.mod.json" not in names: fail("Fabric metadata", f"{src.name}: missing")
                meta=json.loads(z.read("fabric.mod.json"))
                metas[dest]=meta
                configs=meta.get("mixins",[]) or []
                if isinstance(configs,(str,dict)): configs=[configs]
                for entry in configs:
                    cfg=entry if isinstance(entry,str) else entry.get("config")
                    if cfg and cfg not in names: fail("mixin config", f"{src.name}: {cfg} missing")
                    if cfg:
                        data=json.loads(z.read(cfg))
                        for section in ("mixins","client","server"):
                            for mix in data.get(section,[]) or []:
                                if not isinstance(mix,str): continue
                                full=(data.get("package","").replace(".","/")+"/"+mix.replace(".","/")+".class").lstrip("/")
                                if full not in names: fail("mixin class", f"{src.name}: {full} missing")
                ok("Fabric metadata and mixins", f"{src.name}: {meta.get('id')} {meta.get('version')}; all declared configs/classes exist")
    except zipfile.BadZipFile as e: fail("zip integrity", f"{src.name}: {e}")
    target=profile/dest
    target.write_bytes(src.read_bytes())
    ok("copied exact candidate", f"{dest} ({target.stat().st_size} bytes)")

expected={
 "OptiFabric-Reforged-2.3.4+mc26.3.jar":("optifabric_reforged","2.3.4+mc26.3"),
 "GLBackendFix-2.0.0.jar":("glbackendfix",None),
 "Wurst-Client-v7.57-MC26.3.jar":("wurst",None),
 "litematica-fabric-26.3-0.29.1.jar":("litematica",None),
 "malilib-fabric-26.3-0.30.2.jar":("malilib",None),
}
for file,(modid,version) in expected.items():
    m=metas[file]
    if m.get("id")!=modid: fail("mod identity",f"{file}: expected {modid}, got {m.get('id')}")
    if version and m.get("version")!=version: fail("mod version",f"{file}: expected {version}, got {m.get('version')}")
    ok("mod identity",f"{file}: {modid} {m.get('version')}")

# Verify important user-facing features remain present in the original Wurst/Litematica archives.
with zipfile.ZipFile(profile/"Wurst-Client-v7.57-MC26.3.jar") as z:
    names=set(z.namelist())
    cfg=json.loads(z.read("wurst.mixins.json"))
    mixins=cfg.get("client",[])
    for mix in ("remoteview.LevelExtractorMixin","xray.sodium.BlockRendererMixin"):
        if mix not in mixins: fail("Wurst feature preservation",f"{mix} missing")
    if "net/wurstclient/hacks/XRayHack.class" not in names: fail("Wurst X-ray","XRayHack.class missing")
    ok("Wurst feature preservation","X-ray classes/mixin and RemoteView LevelExtractor mixin retained")
with zipfile.ZipFile(profile/"litematica-fabric-26.3-0.29.1.jar") as z:
    names=set(z.namelist())
    if not any("MixinLevelRenderer.class" in n for n in names): fail("Litematica rendering","LevelRenderer mixin missing")
    if not any("MixinLevelExtractor.class" in n for n in names): fail("Litematica extractor","LevelExtractor mixin missing")
    ok("Litematica feature preservation","LevelRenderer and LevelExtractor mixin classes retained")
with zipfile.ZipFile(profile/"OptiFabric-Reforged-2.3.4+mc26.3.jar") as z:
    names=set(z.namelist())
    cls=next((n for n in names if n.endswith("OptifineFixer.class")),None)
    if not cls: fail("OptiFabric patch","OptifineFixer.class missing")
    data=z.read(cls)
    if b"LevelExtractor" not in data or b"LocalSlotLayoutFix" not in data:
        fail("OptiFabric patch","Litematica LevelExtractor local-layout fix not found")
    ok("OptiFabric compatibility patch","LevelExtractor local-layout patch present; no mixin intentionally disabled")

# Hashes and manifest.
manifest=[]
for p in sorted(profile.glob("*.jar")):
    manifest.append(f"{p.name} | {p.stat().st_size} bytes | SHA-256 {hashlib.sha256(p.read_bytes()).hexdigest()}")
(out/"SHA256-MANIFEST.txt").write_text("\n".join(manifest)+"\n")
(out/"STATIC-CHECKS.txt").write_text("\n".join(checks)+"\n")
(out/"INSTALL-AND-TEST.txt").write_text("""Minecraft 26.3 / Fabric Loader 0.20.1 — OptiFine-first full profile

This folder contains six exact JARs: OptiFine K3 pre2, OptiFabric Reforged 2.3.4,
GLBackendFix 2.0.0, Wurst 7.57, Litematica 0.29.1, and MaLiLib 0.30.2.

IMPORTANT:
- Back up the existing mods folder.
- Remove old duplicate copies of these six mods before installing these files.
- Keep Fabric API, FerriteCore, Lithium, ConditionalMixin and other required dependencies.
- Do not add OptiFine pre3 alongside pre2.
- This profile keeps OptiFine installed and retains Wurst X-ray/RemoteView and Litematica
  LevelRenderer/LevelExtractor mixin classes.
- The OptiFine JAR is the original K3 pre2 file, byte-for-byte unchanged.
- The OptiFabric build contains the existing LevelExtractor local-slot compatibility patch.
- No OptiFine features or visual settings have been deliberately removed.

NEXT DIAGNOSTIC LAUNCH:
Temporarily add these JVM arguments in Zalith's Java/JVM arguments field:
-Dmixin.debug.verbose=true
-Dmixin.debug.export=true
-Dmixin.debug.countInjections=true
-Dmixin.dumpTargetOnFailure=true

Launch once with OptiFine enabled. If it crashes, upload the new latest.log to the
GitHub repository. The extra Mixin output should expose the exact failing mixin/injection.
Remove the debug arguments after diagnosis; exported class files can be large.

This package has passed static archive/config/class checks only. GitHub Actions cannot
emulate your Moto G Play 2026, Mali-G57, MobileGlues, OpenGL ES 3.2, Zalith 2.9.1,
or Java 25 runtime. A successful Android launch is still required before calling it fixed.
""")
import zipfile as zf
archive=root/"OptiFine-26.3-Full-Test-Profile.zip"
with zf.ZipFile(archive,"w",zf.ZIP_DEFLATED) as z:
    for p in out.rglob("*"):
        if p.is_file(): z.write(p,p.relative_to(out))
with zf.ZipFile(archive) as z:
    if z.testzip(): fail("package integrity","zip validation failed")
ok("final package integrity",f"{archive.name} {archive.stat().st_size} bytes; six JARs; manifests and instructions included")
print("\n".join(checks))
print(f"PACKAGE={archive}")
