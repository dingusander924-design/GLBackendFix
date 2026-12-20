#!/usr/bin/env python3
"""Build the 26.x OptiFabric Reforged source with official OptiFine 26.3 HD U K3 support."""
from pathlib import Path
import re
import subprocess

root = Path("upstream-optifabric")
subprocess.run([
    "git", "clone", "--depth", "1", "--branch", "26.x",
    "https://github.com/Kynarain/OptiFabric-Reforged.git", str(root)
], check=True)

# The current upstream 26.x support table already includes the official final K3
# (not a pre-release). Fail closed if upstream changes the row unexpectedly.
support = root / "src/main/java/kynarain/cn/optifabric/mod/OptifineSupport.java"
support_text = support.read_text(encoding="utf-8")
expected = 'new Build("26.3", "HD_U_K3", "", "OptiFine_26.3_HD_U_K3.jar", null)'
if support_text.count(expected) != 1:
    raise SystemExit("Upstream does not contain the exact official Minecraft 26.3 full-release K3 support row.")

# Give this custom artifact its own version without downgrading the current
# upstream 2.3.9 baseline.
props = root / "gradle.properties"
ptext = props.read_text(encoding="utf-8")
ptext, count = re.subn(r"(?m)^mod_version_base=2\.3\.9$", "mod_version_base=2.3.10", ptext)
if count != 1:
    raise SystemExit("Could not bump exactly one upstream mod_version_base 2.3.9 row.")
props.write_text(ptext, encoding="utf-8")

(root / "FULL_K3_BUILD_NOTES.txt").write_text(
    "OptiFabric Reforged 2.3.10+mc26.3 - OptiFine 26.3 HD U K3 full release\n"
    "Based on Kynarain/OptiFabric-Reforged branch 26.x.\n"
    "The upstream 26.x OptiFine support table explicitly targets the official final "
    "OptiFine_26.3_HD_U_K3.jar (empty preview patch), not a pre-release.\n"
    "This build preserves upstream compatibility code and changes only the mod version "
    "to distinguish this artifact.\n"
    "CI compilation and archive verification do not prove runtime compatibility in Zalith; "
    "a real launch with the user's Android mod set is still required.\n",
    encoding="utf-8"
)
subprocess.run(["chmod", "+x", "gradlew"], cwd=root, check=True)
subprocess.run(["./gradlew", "clean", "build", "--no-daemon", "--console=plain"], cwd=root, check=True)

jar = root / "build/libs/OptiFabric-Reforged-2.3.10+mc26.3.jar"
if not jar.exists() or jar.stat().st_size < 50000:
    raise SystemExit(f"Expected a real mod JAR, got: {jar}")
print(f"Built {jar} ({jar.stat().st_size} bytes)")
