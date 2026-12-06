#!/usr/bin/env python3
"""Patch the OptiFabric 26.x source to preserve Litematica's LevelExtractor local capture."""
from pathlib import Path
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else "optifabric-source")
fixer = root / "src/main/java/kynarain/cn/optifabric/patcher/fixes/OptifineFixer.java"
props = root / "gradle.properties"

if not fixer.is_file() or not props.is_file():
    raise SystemExit("OptiFabric 26.x source tree is incomplete")

source = fixer.read_text(encoding="utf-8")
anchor = '''\t\tregisterFix("net/minecraft/client/renderer/extract/LevelExtractor",
\t\t\t\tnew DropVanillaAbsentOverloadsFix("extractBlockOutline"));
'''
addition = anchor + '''
\t\t// Litematica 26.3's MixinLevelExtractor captures the Frustum local in LevelExtractor.extract
\t\t// with MixinExtras @Local. OptiFine recompiles this method and can shift the game's locals;
\t\t// align the patched method's local slots with vanilla before Mixin applies, preserving
\t\t// Litematica's piecewise schematic-render preparation instead of disabling that injection.
\t\tregisterFix("net/minecraft/client/renderer/extract/LevelExtractor",
\t\t\t\tnew LocalSlotLayoutFix(null, "extract"));
'''
if "new LocalSlotLayoutFix(null, \"extract\")" not in source:
    if anchor not in source:
        raise SystemExit("Expected LevelExtractor extractBlockOutline fixer block was not found; refusing unsafe patch")
    source = source.replace(anchor, addition, 1)
    fixer.write_text(source, encoding="utf-8")

text = props.read_text(encoding="utf-8")
import re
match = re.search(r"(?m)^mod_version_base=(.+)$", text)
if not match:
    raise SystemExit("mod_version_base was not found")
if match.group(1).strip() not in ("2.3.2", "2.3.3", "2.3.4"):
    raise SystemExit(f"Unexpected OptiFabric base version: {match.group(1)}")
text = re.sub(r"(?m)^mod_version_base=.+$", "mod_version_base=2.3.4", text, count=1)
props.write_text(text, encoding="utf-8")

assert "new LocalSlotLayoutFix(null, \"extract\")" in fixer.read_text(encoding="utf-8")
assert re.search(r"(?m)^mod_version_base=2\.3\.4$", props.read_text(encoding="utf-8"))
print("Applied Litematica/OptiFine LevelExtractor.extract local-layout compatibility patch.")
print("Preserved all Litematica mixins; no rendering injections were removed.")
print("Target artifact: OptiFabric-Reforged-2.3.4+mc26.3.jar")
