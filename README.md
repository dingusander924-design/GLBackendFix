# GLBackendFix

A Fabric client mod targeting Minecraft 26.3 and Fabric Loader 0.20.1.

## What it changes

The mixin redirects the SDL OpenGL procedure-address lookup inside
`GlBackend.loadLibrary()V` to LWJGL's active `GLFunctionProvider`. This is
intended to address the OpenGL function-address mismatch seen on some
alternative OpenGL backend/runtime combinations.

## Build

The GitHub Actions workflow builds with Java 25 and Gradle 9.7.1. It checks
the output archive, required entries, mod metadata, and the compiled
runtime-visible Mixin annotation before publishing the JAR as a workflow
artifact.

## Important testing note

A successful compile and archive check do not prove runtime compatibility.
The resulting JAR still needs to be tested in the target launcher and
graphics-wrapper combination. The redirect also requires the target
Minecraft class and method signature to remain as expected.
