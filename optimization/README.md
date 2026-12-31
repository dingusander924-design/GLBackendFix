# Optimization Mod

Aggressive client-side rendering optimization for Minecraft **1.21.11**, Fabric Loader 0.18.4, and Java 21.

## Features

- Selects only the nearest 100 dropped-item entities for rendering from a 256-block scan radius; refreshes the selection every 10 client ticks.
- Skips dropped-item rendering beyond 96 blocks.
- Cancels ordinary world particles at the particle-manager entry point, including dispenser/crafter and other block/action particles.
- Preserves the two standard entity potion-effect particle types (ambient and regular), when enabled.
- All controls are configurable in `config/optimization-mod.properties`.

## Rendering scope

The mod deliberately avoids changing block models, textures, lighting, animations, entity appearance, or world geometry. It reduces work by culling excess distant dropped-item models and skipping non-potion particle creation. No new menus or keybinds are added; configuration remains a plain properties file.

## Important limits

This is client-side rendering culling. It does not remove entities from the world, stop their server-side ticking, accelerate item merging, hoppers, redstone, or increase the farm's server-authoritative production rate. It cannot guarantee that a server or client will never crash. The particle filter also intentionally suppresses all non-potion particles, which removes visual feedback such as block breaking, explosions, smoke, and dispenser/crafter effects.

## Configuration

| Setting | Default | Meaning |
|---|---:|---|
| `enable-item-entity-optimization` | `true` | Enable dropped-item culling |
| `max-rendered-item-entities` | `100` | Maximum nearest item entities rendered; 0 disables the count cap |
| `item-entity-render-distance` | `96` | Maximum dropped-item render distance |
| `item-entity-scan-distance` | `256` | Radius used to find and prioritize loaded item entities |
| `disable-non-potion-particles` | `true` | Suppress all non-potion particles |
| `keep-potion-effect-particles` | `true` | Keep regular and ambient entity potion-effect particles |

## Build

GitHub Actions builds and verifies **`optimization mod.jar`**. A successful build verifies compilation and archive contents, not runtime performance; test it in a copy of the world first.
