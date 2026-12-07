#!/usr/bin/env python3
"""Create an OptiFine-oriented Wurst 26.3 candidate from the repository's baseline JAR.

The 1.21.11 OptiFine reference has no xray.SectionCompilerMixin. This 26.3-only
hook rewrites SectionCompiler.getOrBeginLayer and is not required for the core
XRayHack implementation. Disable only that additional hook; retain the rest
of X-ray, RemoteView, and every other Wurst feature.
"""
import json
import pathlib
import zipfile

ROOT = pathlib.Path(".")
TARGET = ROOT / "Wurst-Client-v7.57-MC26.3.jar"
OUT_DIR = ROOT / "wurst-26.3-optifine"
OUTPUT = OUT_DIR / "Wurst-Client-v7.57-MC26.3-OptiFine-XrayFix.jar"
CONFIG = "wurst.mixins.json"
REMOVE = "xray.SectionCompilerMixin"
KEEP = (
    "xray.BlockEntityRenderDispatcherMixin",
    "xray.BlockStateBaseMixin",
    "xray.FluidRendererMixin",
    "xray.ModelBlockRendererMixin",
    "xray.indigo.AltModelBlockRendererImplMixin",
    "xray.sodium.AbstractBlockRenderContextMixin",
    "xray.sodium.BlockRendererMixin",
    "xray.sodium.DefaultFluidRendererMixin",
    "remoteview.LevelExtractorMixin",
)

def fail(message):
    raise SystemExit("ERROR: " + message)

if not TARGET.is_file():
    fail(f"Required MC 26.3 baseline JAR missing: {TARGET}")

with zipfile.ZipFile(TARGET) as source:
    bad = source.testzip()
    if bad:
        fail(f"Input JAR is corrupt at {bad}")
    names = set(source.namelist())
    if CONFIG not in names:
        fail(f"Target JAR is missing {CONFIG}")
    if "net/wurstclient/hacks/XRayHack.class" not in names:
        fail("Target JAR is missing its original XRayHack class")

    cfg = json.loads(source.read(CONFIG))
    client = cfg.get("client", [])
    if REMOVE not in client:
        fail(f"Expected 26.3-only X-ray hook not found: {REMOVE}")
    for feature in KEEP:
        if feature not in client:
            fail(f"Required X-ray/RemoteView mixin missing from baseline: {feature}")

    cfg["client"] = [name for name in client if name != REMOVE]
    config_bytes = (json.dumps(cfg, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    entries = [(info, source.read(info.filename)) for info in source.infolist()
               if info.filename != CONFIG
               and not (info.filename.upper().startswith("META-INF/")
                        and info.filename.upper().endswith((".SF", ".RSA", ".DSA", ".EC")))]
    config_info = source.getinfo(CONFIG)

OUT_DIR.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(OUTPUT, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as result:
    for info, data in entries:
        result.writestr(info, data)
    result.writestr(config_info, config_bytes)

with zipfile.ZipFile(OUTPUT) as result:
    bad = result.testzip()
    if bad:
        fail(f"Output ZIP integrity failure at {bad}")
    names = set(result.namelist())
    cfg = json.loads(result.read(CONFIG))
    if REMOVE in cfg.get("client", []):
        fail("Output still declares the disabled SectionCompiler X-ray hook")
    for feature in KEEP:
        if feature not in cfg.get("client", []):
            fail(f"Output unexpectedly lost required feature mixin: {feature}")
    if "net/wurstclient/hacks/XRayHack.class" not in names:
        fail("Output is missing the original XRayHack feature class")
    for cls in ("BlockEntityRenderDispatcherMixin", "BlockStateBaseMixin",
                "FluidRendererMixin", "ModelBlockRendererMixin"):
        if f"net/wurstclient/mixin/xray/{cls}.class" not in names:
            fail(f"Output is missing core X-ray implementation class: {cls}")

print(f"Created: {OUTPUT}")
print(f"Size: {OUTPUT.stat().st_size} bytes")
print("Verified: disabled only xray.SectionCompilerMixin.")
print("Verified: XRayHack, core X-ray mixins, Sodium/Indigo optional hooks, and RemoteView remain.")
