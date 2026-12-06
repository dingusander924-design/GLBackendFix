from pathlib import Path
from zipfile import ZipFile

jar = Path("build/libs/GLBackendFix-2.0.0.jar")
assert jar.is_file(), f"Missing expected output: {jar}"

with ZipFile(jar) as archive:
    bad_entry = archive.testzip()
    assert bad_entry is None, f"Corrupt ZIP entry: {bad_entry}"

    names = set(archive.namelist())
    required = {
        "fabric.mod.json",
        "glbackendfix.mixins.json",
        "dev/glbackendfix/mixin/GlBackendMixin.class",
    }
    missing = required - names
    assert not missing, f"Missing required JAR entries: {sorted(missing)}"

    class_bytes = archive.read("dev/glbackendfix/mixin/GlBackendMixin.class")
    mixin_descriptor = b"Lorg/spongepowered/asm/mixin/Mixin;"
    assert mixin_descriptor in class_bytes, (
        "Compiled GlBackendMixin.class does not contain the runtime @Mixin annotation descriptor"
    )

    metadata = archive.read("fabric.mod.json").decode("utf-8")
    assert '"id": "glbackendfix"' in metadata
    assert '"version": "2.0.0"' in metadata

print(f"PASS: {jar} is a valid archive with mod metadata, mixin config, and @Mixin annotation.")
