#!/usr/bin/env python3
"""Build Kynarain's 26.x OptiFabric source as a pre3-targeted diagnostic 2.3.3 artifact."""
from pathlib import Path
import re, subprocess, sys

root = Path("upstream-optifabric")
subprocess.run([
    "git", "clone", "--depth", "1", "--branch", "26.x",
    "https://github.com/Kynarain/OptiFabric-Reforged.git", str(root)
], check=True)

support = root / "src/main/java/kynarain/cn/optifabric/mod/OptifineSupport.java"
text = support.read_text(encoding="utf-8")
old = 'new Build("26.3", "HD_U_K3", "pre2", "preview_OptiFine_26.3_HD_U_K3_pre2.jar", NOTE_NO_SHADERS)'
new = 'new Build("26.3", "HD_U_K3", "pre3", "preview_OptiFine_26.3_HD_U_K3_pre3.jar", NOTE_NO_SHADERS)'
if text.count(old) != 1:
    raise SystemExit("Could not find exactly one upstream 26.3 K3 pre2 support row; refusing an unsafe edit.")
support.write_text(text.replace(old, new), encoding="utf-8")

props = root / "gradle.properties"
ptext = props.read_text(encoding="utf-8")
ptext, count = re.subn(r"(?m)^mod_version_base=2\.3\.1$", "mod_version_base=2.3.3", ptext)
if count != 1:
    raise SystemExit("Could not bump exactly one mod_version_base 2.3.1 row.")
props.write_text(ptext, encoding="utf-8")

notes = root / "PRE3_BUILD_NOTES.txt"
notes.write_text(
    "OptiFabric Reforged 2.3.3+mc26.3 - K3 pre3 diagnostic build\n"
    "Based on upstream Kynarain/OptiFabric-Reforged branch 26.x.\n"
    "Changes: support-table recommendation updated from K3 pre2 to K3 pre3; "
    "mod version bumped to 2.3.3.\n"
    "The existing 26.3 bytecode patcher and LevelExtractor fixes are retained unchanged.\n"
    "CI compile/archive checks do not prove the mod launches in Zalith on Android. "
    "A real launch with the target mod set is still required.\n",
    encoding="utf-8"
)
subprocess.run(["chmod", "+x", "gradlew"], cwd=root, check=True)
subprocess.run(["./gradlew", "clean", "build", "--no-daemon", "--console=plain"], cwd=root, check=True)
jar = root / "build/libs/OptiFabric-Reforged-2.3.3+mc26.3.jar"
if not jar.exists() or jar.stat().st_size < 50000:
    raise SystemExit(f"Expected a real mod JAR, got: {jar}")
print(f"Built {jar} ({jar.stat().st_size} bytes)")
