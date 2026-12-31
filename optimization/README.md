# Optimization Mod

Client-side Fabric performance mod for **Minecraft 1.21.11**, Fabric Loader 0.18.4, and Java 21.

## What it optimizes

- **Dense item-drop areas:** scans loaded item entities once per client tick, prioritizes the nearest drops, and limits how many item models are submitted for rendering.
- **Item render distance:** skips item models beyond a configurable distance.
- **Low overhead:** selection is calculated once per tick; the render hook uses a cached ID set instead of repeatedly searching the world.
- **Multiplayer-safe:** all changes are client-side rendering only. Item entities still exist, can still be picked up, and are still processed by the server.

## Important limits

This mod cannot make Donut SMP run redstone clocks, hoppers, item merging, farms, or other server-authoritative simulation faster. Those systems run on the server. The mod reduces the client cost of displaying dense item drops; it does not alter farm mechanics or fake server updates.

Culling means some distant or excess item drops are not drawn. They remain present and functional in the world. Set `max-rendered-item-entities=0` to render every loaded item entity, or raise the limit if you want more drops visible.

## Configuration

The file `config/optimization-mod.properties` is created on first launch:

| Setting | Default | Meaning |
|---|---:|---|
| `enable-item-entity-optimization` | `true` | Master switch |
| `max-rendered-item-entities` | `250` | Maximum nearest item entities rendered; `0` disables the count cap |
| `item-entity-render-distance` | `128` | Maximum item render distance in blocks |
| `item-entity-scan-distance` | `160` | Radius used to find and prioritize item entities |

## Build

GitHub Actions builds and verifies **`optimization mod.jar`**. Open the repository's Actions tab and run **Build Optimization Mod** if you want to trigger it manually.
