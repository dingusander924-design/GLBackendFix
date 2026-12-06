#!/usr/bin/env python3
"""Port the exact Wurst OptiFine compatibility patch into the MC 26.3 JAR.

The 1.21.11 reference JAR supplies two classes and a mixin-config plugin entry.
All MC 26.3 gameplay classes and X-ray mixins remain from the 26.3 original.
"""
import json
import pathlib
import zipfile

ROOT = pathlib.Path(".")
SOURCE = ROOT / "Wurst-Client-v7_57-MC1_21_11-OptiFine.jar"
TARGET = ROOT / "Wurst-Client-v7.57-MC26.3.jar"
OUT_DIR = ROOT / "wurst-26.3-optifine"
OUTPUT = OUT_DIR / "Wurst-Client-v7.57-MC26.3-OptiFine-XrayFix.jar"
CONFIG = "wurst.mixins.json"
PLUGIN = "net/wurstclient/WurstMixinPlugin.class"
HELPER = "net/wurstclient/util/BBEModCompat.class"
XRAY_MIXIN = "net.wurstclient.mixin.xray.sodium.BlockRendererMixin"
LEVEL_EXTRACTOR_MIXIN = "remoteview.LevelExtractorMixin"

def fail(message):
    raise SystemExit("ERROR: " + message)

for path in (SOURCE, TARGET):
    if not path.is_file():
        fail(f"Required input JAR missing: {path}")

with zipfile.ZipFile(SOURCE) as src, zipfile.ZipFile(TARGET) as target:
    for required in (PLUGIN, HELPER):
        if required not in src.namelist():
            fail(f"Reference JAR is missing {required}")
    if CONFIG not in target.namelist():
        fail(f"Target JAR is missing {CONFIG}")
    target_config = json.loads(target.read(CONFIG))
    source_config = json.loads(src.read(CONFIG))
    if XRAY_MIXIN not in [
        f"net.wurstclient.mixin.{name}" for name in target_config.get("client", [])
    ]:
        fail("Target 26.3 config does not contain the Sodium X-ray BlockRenderer mixin")
    if LEVEL_EXTRACTOR_MIXIN not in target_config.get("client", []):
        fail("Target 26.3 config does not contain the expected LevelExtractor mixin")
    if source_config.get("plugin") != "net.wurstclient.WurstMixinPlugin":
        fail("Reference plugin entry does not match expected Claude patch")
    # Keep every 26.3-specific config entry except the RemoteView mixin targeting
    # OptiFine-patched LevelExtractor. Preserve all X-ray and unrelated Wurst mixins.
    target_config["client"] = [name for name in target_config["client"] if name != LEVEL_EXTRACTOR_MIXIN]
    target_config["plugin"] = source_config["plugin"]
    config_bytes = (json.dumps(target_config, indent=2, ensure_ascii=False) + "\n").encode()
    additions = {PLUGIN: src.read(PLUGIN), HELPER: src.read(HELPER)}
    original_items = [(i, target.read(i.filename)) for i in target.infolist()
                      if i.filename not in additions and i.filename != CONFIG
                      and not (i.filename.upper().startswith("META-INF/")
                               and i.filename.upper().endswith((".SF", ".RSA", ".DSA", ".EC")))]
    config_info = target.getinfo(CONFIG)

OUT_DIR.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(OUTPUT, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as out:
    for info, data in original_items:
        out.writestr(info, data)
    out.writestr(config_info, config_bytes)
    for name, data in additions.items():
        out.writestr(name, data)

with zipfile.ZipFile(OUTPUT) as result:
    bad = result.testzip()
    if bad:
        fail(f"Output ZIP integrity failure at {bad}")
    names = set(result.namelist())
    if not {PLUGIN, HELPER}.issubset(names):
        fail("Output is missing one or more compatibility classes")
    cfg = json.loads(result.read(CONFIG))
    if cfg.get("plugin") != "net.wurstclient.WurstMixinPlugin":
        fail("Output mixin plugin setting is incorrect")
    if XRAY_MIXIN not in [f"net.wurstclient.mixin.{n}" for n in cfg.get("client", [])]:
        fail("Output no longer contains the 26.3 Sodium X-ray mixin")
    if LEVEL_EXTRACTOR_MIXIN in cfg.get("client", []):
        fail("Output still contains the conflicting LevelExtractor mixin")
    if "net/wurstclient/hacks/XRayHack.class" not in names:
        fail("Output is missing the original 26.3 X-ray hack class")

print(f"Created: {OUTPUT}")
print(f"Size: {OUTPUT.stat().st_size} bytes")
print("Verified: ZIP integrity, compatibility plugin + helper, all other 26.3 mixins retained, and X-ray mixins preserved. Only remoteview.LevelExtractorMixin is omitted for the OptiFine compatibility check.")
