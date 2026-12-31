# Optimization Mod

Standalone Fabric client mod project for Minecraft 26.3 / Fabric Loader 0.20.1 / Java 25.

## Important multiplayer boundary

Donut SMP runs the authoritative game simulation on its servers. A client-only JAR cannot make server-side redstone clocks, hopper transfers, item merging, mob AI, or farm throughput execute faster. Attempting to fake or skip those updates locally would desynchronize the client or break farm behavior. This project therefore keeps server-authoritative mechanics untouched and is designed as a client performance companion.

## GL backend

Keep `GLBackendFix-2.0.0.jar` installed alongside `optimization mod.jar`. GLBackendFix handles the graphics-backend procedure lookup; this mod is not a replacement for it.

## Build

GitHub Actions builds with Java 25 and Gradle 9.8.0. The output artifact is named `optimization mod.jar`.

## Current scope

This first build establishes the isolated 26.3 client mod and reproducible artifact pipeline. No unsupported mixins or server-side behavior changes are included. Runtime profiling on the target launcher is required before adding targeted item-entity or block-entity render patches.
