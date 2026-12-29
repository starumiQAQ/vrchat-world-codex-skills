---
name: design-modular-vrchat-world
description: Design VRChat world modules, ownership and spatial interfaces for Unity 6. Use when boundaries need definition or revision. Skip local implementation and coordinate conversion.
---

# Design Modular VRChat World

Give the designer a layout players can navigate and the builder a way to
check it. The implementation target is a VRChat world in Unity 6. Keep this
work at the design level. Do not mutate a project, run Apply or enter Play Mode.

## Match the requested scope

- **Quick** — For one module or connection, describe the relevant purpose,
  users, local frame, bounds, entry, exit, sightline, interaction surface,
  owner and implementation order. If the request concerns just one interface,
  answer that part directly.
- **Full** — For a new world, multiple interacting areas or a changed route,
  trace player actions from arrival through choices, feedback and recovery.
  Derive a module graph, module cards, spatial constraints, semantic hierarchy
  and an integration plan. Identify unresolved decisions that affect the design.

When a persistent plan is requested, adapt the
[module plan template](assets/module-plan-template.md). Otherwise answer in
the requested form. Use project names and separate proposed dimensions from
measurements. If a dimension is missing, state the constraint it must satisfy.

## Resolve ownership and test the layout

Use the [module model](references/module-model.md) to distinguish walking,
doors, teleports, views and state dependencies. Identify both ends of a shared
connection, its owner and the parts that move together. An edge can transmit
state or provide a view without allowing travel.

For [spatial checks](references/spatial-reasoning.md), reason in the relevant
world, module, surface, camera or Canvas frame. Check the design from the
player's approach. For a doorway between independently movable modules,
compare both ports in one frame after placement. Thresholds should align,
outward normals oppose, up axes agree and the usable route remain clear.
Use project tolerances when available. A matching top-down outline alone
cannot establish headroom, reach or visibility.

For [hierarchy changes](references/semantic-hierarchy.md), preserve existing
roots, prefab links, runtime owners and serialized references. Keep the
module's structure, colliders, interaction, presentation and anchors together.
Preserve world transforms unless relocation is intentional. Keep only genuinely
shared systems global.

For broad changes, plan a graybox of the route and a functional slice of one
module before repeating it. Walk each user role through connections and
recovery paths on paper. Identify the observable check that would expose a
bad placement or a broken state transition. Label untested assumptions.

## Implementation handoff

Use the project's handoff format when one exists. Otherwise, for an
implementation-ready plan, supply these fields.

```text
Module in scope:
Existing owner or proposed root:
Local frame and bounds:
Ports and placement surfaces:
Objects that move together:
Cross-module interfaces:
Do-not-touch boundaries:
Graybox completion condition:
Open decisions:
```

Use `coordinate-transform-audit` for an unresolved frame conversion.
Pass the boundary to `build-vrchat-world` only when implementation is requested.
