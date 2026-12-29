---
name: build-vrchat-world
description: Implement, diagnose or migrate VRChat Worlds for Unity 6. Use for UdonSharp, generated assets, Editor operations and SDK checks. Unity 2022 is a migration source only.
---

# Build VRChat World

Resolve the requested behavior in the smallest affected part of the world.
Read the target project's rules and identify the owner of the change. Prefer
current files, serialized references, scoped Git changes and the selected
Editor session over handoffs or past results. Preserve unrelated work.

**Unity 6 is the only development and release target.** For Unity 2022, limit
work to migration assessment and an explicitly requested migration on a copy.
Do not maintain, build or publish a 2022 world, or migrate it implicitly.

## Choose the evidence the task needs

- **Offline documentation or authoring** — Validate the changed data or format
  locally. Skip Editor discovery, version audits and compilation unless the
  requested conclusion depends on them.
- **Diagnosis** — Test the reported cause against current evidence, including
  plausible alternatives. Keep inspection read-only. Do not refresh, run a
  builder, save, enter Play Mode or install a bridge to collect evidence.
- **Unity work** — Before version-dependent edits or Editor operations,
  identify the project path, saved Editor and resolved Worlds/Base packages.
  From this skill directory, check missing or disputed version evidence with

  ```sh
  python3 scripts/audit_vrchat_world.py --project "/path/to/World" --summary
  ```

  A `PASS` covers saved versions only. Check the actual Editor session, scene
  and SDK target for live work. A conflicting or unknown version blocks the
  dependent action. Use [the Unity 6 guide](references/unity6.md) for version
  decisions, new projects, migrations, feature changes and Build Profiles.
  A 2022 source should fail this target check before conversion.

Use `design-modular-vrchat-world` when ownership or spatial interfaces need
design. For uncertain import axes or parent transforms, resolve the mapping
with `coordinate-transform-audit` before moving objects. Ordinary local
changes inside a known frame can proceed directly.

## Change and verify

**Source.** Follow authoring data through its importer to the serialized
reference and runtime consumer. Fix the owning source. For generated assets,
Bake or TMP atlases use [generated content](references/generated-content-workflow.md).
After a related edit batch, check the resulting import, compilation, domain
reload and new Console errors. Verify the changed behavior at the requested
level. If the Editor is unavailable, finish independent source checks and
identify what they leave unverified.

**Scene or prefab.** Use [safe mutation](references/safe-mutation-workflow.md).
Invoke only the authorized Apply once. Its read-only preflight must check the
exact instance, scene, saved state, idle Editor, Play Mode transitions, Prefab
Stage and required UdonSharp ProgramAssets. On failure, leave the target
untouched. Group the declared edits under one Undo, run targeted checks, roll
back on pre-save failure, then save once on success. Confirm stable writeback
and the current run's compact result. Treat one-shot builders as frozen unless
explicitly authorized for reuse.

**Runtime or release.** Play Mode, ClientSim, a build and an upload each need
scope covering that operation. Follow [lifecycle and acceptance](references/unity-lifecycle-and-acceptance.md)
for ownership, timeouts, cleanup and durable evidence. Before a requested
[upload](references/unity6.md#upload), verify the world ID, disclosure and
one-way transition. A successful Unity 6 upload prevents Unity 2022 uploads
to that same world.

## Editor connections and recovery

Choose [Unity Pipeline](references/unity6.md#unity-pipeline) or
[Unity MCP](references/unity-mcp-workflow.md) for the intended session.
Never start batch mode on an open project or close the user's Editor without
consent. A return, timeout, disconnect, `STARTED` or `PENDING` cannot establish
completion. Reconnect read-only and check the same run, saved targets and new
Console evidence. Do not repeat a possibly active mutation via either bridge.
After two failures of the same method, preserve evidence and change diagnosis.

Continue independent work if one check is blocked. Ask only when an unresolved
choice changes ownership, side effects or the requested deliverable. Report
the observed result and any gap that affects it. For visual or motion issues,
compare matching viewpoints or time intervals when recordings are available.

## Udon and gameplay

For local-only effects such as a player's checkpoint or respawn, guard the
callback before changing local state.

```csharp
if (player == null || !player.isLocal) return;
```

A roster may need remote [player join events](https://creators.vrchat.com/worlds/udon/graph/event-nodes/#onplayerjoined).
Preserve the feature's authority and synchronization rules. Never apply that
local filter indiscriminately or add synchronization to a local mechanic.

Create UdonSharp components in Editor code with
`gameObject.AddUdonSharpComponent<MyBehaviour>()`. Check the backing program
and serialized references after compilation. Consult
[world implementation](references/vrchat-world-implementation.md) for movement,
traps and respawn, and [feature contracts](references/vrchat-world-feature-contracts.md)
for networking, animation, external events, world UI or program serialization.
