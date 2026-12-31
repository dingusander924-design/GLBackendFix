# Optimization Mod

Standalone Fabric client mod for Minecraft 26.3, Fabric Loader 0.20.1, and Java 25.

## Compatibility

Install `optimization mod.jar` alongside `GLBackendFix-2.0.0.jar`. GLBackendFix corrects the OpenGL backend function lookup; it is a separate companion and is not replaced by this mod.

## Visual and multiplayer guarantees

- No custom menus, HUD, textures, shaders, or visual settings are added or changed.
- No client-side changes are made to item pickup, item merging, hopper transfers, redstone timing, mob AI, or other server-authoritative mechanics.
- Donut SMP owns the authoritative simulation. A client JAR cannot make a giant redstone farm transfer items or run redstone faster on the server. Trying to skip or fake those updates would cause desynchronization and incorrect farm behavior.
- Any future rendering optimization must preserve the same visible result and be verified against dense item-entity and block-entity scenes before being enabled.

## Build

The GitHub Actions workflow `.github/workflows/build-optimization.yml` builds with Java 25 and Gradle 9.8.0. It verifies the Fabric metadata and uploads the file as an Actions artifact. The JAR inside the artifact is named exactly `optimization mod.jar`.

Run the workflow from the repository's Actions tab using **Build Optimization Mod → Run workflow**.