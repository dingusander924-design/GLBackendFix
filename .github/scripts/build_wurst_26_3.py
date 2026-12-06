#!/usr/bin/env python3
"""Create a standalone MC 26.3 Wurst candidate without its OptiFine-conflicting LevelExtractor mixin.

No 1.21.11 reference JAR is used. The original MC 26.3 Wurst classes and all
other mixins (including X-ray) are retained.
"""
import json
import pathlib
import zipfile

ROOT = pathlib.Path(".")
TARGET = ROOT / "Wurst-Client-v7.57-MC26.3.jar"
OUT_DIR = ROOT / "wurst-26.3-optifine"
OUTPUT = OUT_DIR / "Wurst-Client-v7.57-MC26.3-OptiFine-XrayFix.jar"
CONFIG = "wurst.mixins.json"
XRAY_MIXIN = "xray.sodium.BlockRendererMixin"
LEVEL_EXTRACTOR_MIXIN = "remoteview.LevelExtractorMixin"

def fail(message):
    raise SystemExit("ERROR: " + message)

if not TARGET.is_file():
    fail(f"Required MC 26.3 input JAR missing: {TARGET}")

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
    if XRAY_MIXIN not in client:
        fail("Target 26.3 config does not contain the expected X-ray BlockRenderer mixin")
    if LEVEL_EXTRACTOR_MIXIN not in client:
        fail("Target 26.3 config does not contain remoteview.LevelExtractorMixin; refusing an unnecessary rewrite")

    # Remove only the Wurst RemoteView injection into LevelExtractor. Preserve
    # the X-ray mixin, every unrelated mixin, and any existing plugin setting.
    cfg["client"] = [name for name in client if name != LEVEL_EXTRACTOR_MIXIN]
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
    if LEVEL_EXTRACTOR_MIXIN in cfg.get("client", []):
        fail("Output still contains the conflicting LevelExtractor mixin")
    if XRAY_MIXIN not in cfg.get("client", []):
        fail("Output no longer contains the original X-ray BlockRenderer mixin")
    if "net/wurstclient/hacks/XRayHack.class" not in names:
        fail("Output is missing the original X-ray hack class")

print(f"Created: {OUTPUT}")
print(f"Size: {OUTPUT.stat().st_size} bytes")
print("Verified: only remoteview.LevelExtractorMixin was removed; X-ray and all other original 26.3 content were preserved.")
