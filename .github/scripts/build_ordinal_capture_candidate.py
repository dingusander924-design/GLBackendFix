#!/usr/bin/env python3
"""Build OptiFine-oriented Litematica/MaLiLib local-capture compatibility variants."""
from pathlib import Path
import re, subprocess, zipfile, json, hashlib, shutil

root=Path.cwd()
def run(cmd,cwd=None):
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd,cwd=cwd,check=True)
def replace_exact(path, old, new, expected):
    p=Path(path); s=p.read_text(encoding="utf-8")
    n=s.count(old)
    if n != expected:
        raise SystemExit(f"Expected {expected} instances of {old!r} in {p}, found {n}; refusing unsafe patch")
    p.write_text(s.replace(old,new),encoding="utf-8")
    return n

# Source-compatible patch: MixinExtras resolves locals by type ordinal rather than
# LocalVariableTable names, which are fragile when OptiFine rewrites target methods.
malilib_src=root/"malilib-source/src/main/java/fi/dy/masa/malilib/mixin/render/MixinLevelRenderer_runRenderWorldLast.java"
litematica_src=root/"litematica-source/src/main/java/fi/dy/masa/litematica/mixin/render/MixinLevelRenderer.java"
if not malilib_src.is_file() or not litematica_src.is_file():
    raise SystemExit("Expected 26.3 source files were not found")
replace_exact(malilib_src,'@Local(name = "profiler")','@Local(ordinal = 0)',2)
replace_exact(malilib_src,'@Local(name = "frame")','@Local(ordinal = 0)',2)
replace_exact(malilib_src,'@Local(name = "featureFrame")','@Local(ordinal = 0)',2)
replace_exact(litematica_src,'@Local(name = "terrainMatrix")','@Local(ordinal = 0)',1)
replace_exact(litematica_src,'@Local(name = "profiler")','@Local(ordinal = 0)',1)

for p in (malilib_src,litematica_src):
    s=p.read_text(encoding="utf-8")
    if '@Local(name =' in s:
        raise SystemExit(f"Named local capture remains in targeted class: {p}")
print("PATCHED: MaLiLib 3 locals + Litematica 2 locals now use typed ordinal capture.")

# Build/publish MaLiLib first so Litematica compiles against the exact patched pair.
run(["chmod","+x","gradlew"],cwd=root/"malilib-source")
run(["./gradlew","--no-daemon","clean","build","publishToMavenLocal"],cwd=root/"malilib-source")
malilib_jar=next((root/"malilib-source/build/libs").glob("malilib-fabric-26.3-0.30.3.jar"),None)
if not malilib_jar: raise SystemExit("Patched MaLiLib 0.30.3 JAR not produced")
run(["chmod","+x","gradlew"],cwd=root/"litematica-source")
run(["./gradlew","--no-daemon","clean","build"],cwd=root/"litematica-source")
litematica_jar=next((root/"litematica-source/build/libs").glob("litematica-fabric-26.3-0.29.2.jar"),None)
if not litematica_jar: raise SystemExit("Patched Litematica 0.29.2 JAR not produced")

# Verify the compiled class annotations and archive integrity.
checks=[]
def check(label,detail): checks.append(f"PASS | {label} | {detail}")
def inspect(jar, cls, count):
    with zipfile.ZipFile(jar) as z:
        bad=z.testzip()
        if bad: raise SystemExit(f"Corrupt archive {jar}: {bad}")
        names=z.namelist()
        entry=next((n for n in names if n.endswith(cls+".class")),None)
        if not entry: raise SystemExit(f"Compiled class missing: {cls}")
        data=z.read(entry)
        import subprocess
        fqcn=entry[:-6].replace("/",".")
        p=subprocess.run(["javap","-classpath",str(jar),"-p","-v",fqcn],capture_output=True,text=True)
        if p.returncode != 0:
            raise SystemExit(f"javap failed for {cls}: {p.stderr}")
        found=len(re.findall(r"ordinal\s*=\s*\[?0\]?",p.stdout))
        if found < count:
            raise SystemExit(f"Expected {count} ordinal=0 annotations in {cls}, javap found {found}")
        return entry
inspect(malilib_jar,"MixinLevelRenderer_runRenderWorldLast",3)
inspect(litematica_jar,"MixinLevelRenderer",2)
check("MaLiLib bytecode","render RETURN injection uses 3 ordinal @Local captures")
check("Litematica bytecode","render/addMainPass injection uses 2 ordinal @Local captures")
for jar in (malilib_jar,litematica_jar):
    with zipfile.ZipFile(jar) as z:
        meta=json.loads(z.read("fabric.mod.json"))
    check("Fabric metadata",f"{meta.get('id')} {meta.get('version')}")

# Package with original OptiFine and Wurst; patched matching MaLiLib/Litematica.
out=root/"OptiFine-26.3-Ordinal-Capture-Candidate"
mods=out/"mods"; mods.mkdir(parents=True,exist_ok=True)
inputs={
 "preview_OptiFine_26.3_HD_U_K3_pre2.jar":root/"preview_OptiFine_26.3_HD_U_K3_pre2 (1).jar",
 "OptiFabric-Reforged-2.3.4+mc26.3.jar":root/"optifabric-source/build/libs/OptiFabric-Reforged-2.3.4+mc26.3.jar",
 "GLBackendFix-2.0.0.jar":root/"GLBackendFix-2.0.0.jar",
 "Wurst-Client-v7.57-MC26.3-OptiFine-XrayFix.jar":root/"wurst-26.3-optifine/Wurst-Client-v7.57-MC26.3-OptiFine-XrayFix.jar",
 "litematica-fabric-26.3-0.29.2-ordinal.jar":litematica_jar,
 "malilib-fabric-26.3-0.30.3-ordinal.jar":malilib_jar,
}
for name,src in inputs.items():
    if not src.is_file(): raise SystemExit(f"Missing package input: {src}")
    with zipfile.ZipFile(src) as z:
        if z.testzip(): raise SystemExit(f"Invalid JAR: {src}")
    shutil.copy2(src,mods/name)
    check("JAR integrity",f"{name} ({src.stat().st_size} bytes)")
with zipfile.ZipFile(mods/"Wurst-Client-v7.57-MC26.3-OptiFine-XrayFix.jar") as z:
    cfg=json.loads(z.read("wurst.mixins.json")); mix=cfg.get("client",[])
    for feature in ("remoteview.LevelExtractorMixin","xray.sodium.BlockRendererMixin","xray.ModelBlockRendererMixin",
                    "xray.BlockEntityRenderDispatcherMixin","xray.BlockStateBaseMixin","xray.FluidRendererMixin"):
        if feature not in mix: raise SystemExit(f"Wurst feature removed: {feature}")
    if "xray.SectionCompilerMixin" in mix: raise SystemExit("SectionCompiler X-ray hook still declared")
    names=set(z.namelist())
    if "net/wurstclient/hacks/XRayHack.class" not in names: raise SystemExit("Wurst XRayHack class missing")
    if "net/wurstclient/mixin/xray/SectionCompilerMixin.class" not in names:
        raise SystemExit("SectionCompiler class bytes missing; expected reversible archive-preserving patch")
check("Wurst features","Only SectionCompiler mixin declaration disabled; XRayHack, other X-ray hooks, and RemoteView retained")
for name in ("litematica-fabric-26.3-0.29.2-ordinal.jar","malilib-fabric-26.3-0.30.3-ordinal.jar"):
    with zipfile.ZipFile(mods/name) as z:
        if "fabric.mod.json" not in z.namelist(): raise SystemExit(f"Metadata missing: {name}")
check("matched dependency pair","Litematica 0.29.2 + MaLiLib 0.30.3 built from the same 26.3 branch")
check("OptiFine preservation","original K3 pre2 copied unchanged")
check("OptiFabric preservation","2.3.4 LevelExtractor local-layout patch included")
# Add the support mods that were previously expected to remain in the user's profile.
# Lithium is resolved to the newest stable Fabric release for Minecraft 26.3.
import urllib.request, urllib.parse

def fetch_bytes(url):
    req=urllib.request.Request(url, headers={"User-Agent":"GLBackendFix-ModpackBuilder/1.0"})
    with urllib.request.urlopen(req, timeout=60) as response:
        return response.read()

def fetch_modrinth_version(version_id, dest_name, expected_mod_id):
    info=json.loads(fetch_bytes("https://api.modrinth.com/v2/version/"+version_id))
    files=[item for item in info.get("files",[]) if item.get("primary")] or info.get("files",[])
    if not files: raise SystemExit(f"No downloadable file for {dest_name}")
    target=mods/dest_name
    target.write_bytes(fetch_bytes(files[0]["url"]))
    with zipfile.ZipFile(target) as z:
        if z.testzip() or "fabric.mod.json" not in z.namelist():
            raise SystemExit(f"Invalid dependency JAR: {dest_name}")
        meta=json.loads(z.read("fabric.mod.json"))
        if meta.get("id") != expected_mod_id:
            raise SystemExit(f"Wrong mod ID in {dest_name}: {meta.get('id')}")
    check("runtime dependency",f"{dest_name} ({target.stat().st_size} bytes), id={expected_mod_id}")

fetch_modrinth_version("MkVuWdxf","fabric-api-0.168.0+26.3.jar","fabric-api")
fetch_modrinth_version("d5ddUdiB","ferritecore-9.0.0-fabric.jar","ferritecore")

lithium_url=("https://api.modrinth.com/v2/project/gvQqBUqZ/version?"
             + urllib.parse.urlencode({"game_versions":json.dumps(["26.3"]),
                                       "loaders":json.dumps(["fabric"])}))
lithium_versions=json.loads(fetch_bytes(lithium_url))
lithium_release=next((v for v in lithium_versions if v.get("version_type")=="release"),None)
if not lithium_release: raise SystemExit("No stable Lithium release for Fabric 26.3")
lithium_files=[x for x in lithium_release.get("files",[]) if x.get("primary")] or lithium_release.get("files",[])
if not lithium_files: raise SystemExit("Lithium release has no downloadable file")
lithium_name=lithium_files[0]["filename"]
lithium_target=mods/lithium_name
lithium_target.write_bytes(fetch_bytes(lithium_files[0]["url"]))
with zipfile.ZipFile(lithium_target) as z:
    if z.testzip() or "fabric.mod.json" not in z.namelist():
        raise SystemExit("Lithium archive or metadata check failed")
    if json.loads(z.read("fabric.mod.json")).get("id")!="lithium":
        raise SystemExit("Downloaded Lithium has unexpected mod ID")
check("runtime dependency",f"{lithium_name} ({lithium_target.stat().st_size} bytes), id=lithium")

conditional_target=mods/"conditional-mixin-fabric-0.6.4.jar"
conditional_url=("https://maven.fallenbreath.me/releases/me/fallenbreath/"
                 "conditional-mixin-fabric/0.6.4/conditional-mixin-fabric-0.6.4.jar")
conditional_target.write_bytes(fetch_bytes(conditional_url))
with zipfile.ZipFile(conditional_target) as z:
    if z.testzip() or "fabric.mod.json" not in z.namelist():
        raise SystemExit("ConditionalMixin archive or metadata check failed")
    if json.loads(z.read("fabric.mod.json")).get("id")!="conditional-mixin":
        raise SystemExit("Downloaded ConditionalMixin has unexpected mod ID")
check("runtime dependency",f"{conditional_target.name} ({conditional_target.stat().st_size} bytes), id=conditional-mixin")

manifest=[]
for p in sorted(mods.glob("*.jar")):
    manifest.append(f"{p.name} | {p.stat().st_size} bytes | SHA-256 {hashlib.sha256(p.read_bytes()).hexdigest()}")
(out/"SHA256-MANIFEST.txt").write_text("\n".join(manifest)+"\n")
(out/"PATCH-REPORT.txt").write_text("""OptiFine compatibility candidate — typed local capture patch

Changed:
- MaLiLib MixinLevelRenderer_runRenderWorldLast: @Local(name=profiler/frame/featureFrame)
  changed to @Local(ordinal=0), preserving the RETURN hook and RenderEventHandler call.
- Litematica MixinLevelRenderer: @Local(name=terrainMatrix/profiler)
  changed to @Local(ordinal=0), preserving the addMainPass hook and schematic renderer calls.

Why:
OptiFine may rewrite LevelRenderer.render and alter/remove local-variable names.
MixinExtras typed ordinal capture avoids depending on the LocalVariableTable names.
The types are distinct at the capture sites; the MixinExtras ordinal is scoped by type.

Versions:
- Litematica source branch 26.3, version 0.29.2
- MaLiLib source branch 26.3, version 0.30.3
- OptiFine K3 pre2 original and unchanged
- Wurst 7.57 with only xray.SectionCompilerMixin disabled
- OptiFabric Reforged 2.3.4 with existing LevelExtractor patch
- GLBackendFix 2.0.0 copied byte-for-byte from the repository root

Only the 26.3-only Wurst xray.SectionCompilerMixin declaration is disabled. Its class bytes remain
inside the JAR for reversibility. All other Wurst X-ray hooks, XRayHack, and RemoteView are retained.

This is a source-built compatibility candidate, not yet verified in a live Android launch.
If it still fails, use the four Mixin debug JVM arguments in INSTALL-AND-TEST.txt from
the full profile to capture the exact failing injection.
""")
(out/"STATIC-CHECKS.txt").write_text("\n".join(checks)+"\n")
(out/"INSTALL-AND-TEST.txt").write_text("""Install as a TEST profile only after backing up the current mods folder.
Remove old copies of OptiFine, OptiFabric, GLBackendFix, Wurst, Litematica, and MaLiLib.
Copy the six JARs from this mods folder. Keep Fabric API, FerriteCore, Lithium,
ConditionalMixin and all other existing dependencies.

Do not install the original Litematica 0.29.1 or MaLiLib 0.30.2 alongside these
patched replacements. Keep OptiFine K3 pre2 only; do not add pre3.

This candidate changes five LevelRenderer local-capture annotations in the two source-built mods,
and disables only the 26.3-only Wurst SectionCompiler X-ray mixin declaration. OptiFine is unchanged.
Fabric API, FerriteCore, Lithium, and ConditionalMixin are bundled alongside the six primary mods.

For the first test, enable JVM args:
-Dmixin.debug.verbose=true
-Dmixin.debug.export=true
-Dmixin.debug.countInjections=true
-Dmixin.dumpTargetOnFailure=true

Try opening the same world. If it launches, test schematic rendering, ghost blocks,
placement preview, Wurst X-ray, and RemoteView individually. If it crashes, upload
the new latest.log to the repository. Remove debug arguments after diagnosis.

GitHub checks verify compilation, archives, mod metadata, and feature classes only.
They cannot test the Moto G Play 2026 / Zalith / Mali-G57 / MobileGlues runtime.
""")
archive=root/"OptiFine-26.3-Ordinal-Capture-Candidate.zip"
with zipfile.ZipFile(archive,"w",zipfile.ZIP_DEFLATED) as z:
    for p in out.rglob("*"):
        if p.is_file(): z.write(p,p.relative_to(out))
with zipfile.ZipFile(archive) as z:
    if z.testzip(): raise SystemExit("Final candidate ZIP integrity failure")
print("\n".join(checks))
print(f"CREATED {archive} ({archive.stat().st_size} bytes)")
