# VRChat Worlds in Unity 6

## Choose the target

This skill targets Unity 6 only. As checked on 2026-12-29, the [Unity 6 Open Beta](https://ask.vrchat.com/t/developer-update-19-november-2026/49409)
uses **6000.0.67f1** with Worlds and Base **3.11.0-beta.1 through beta.3**
and the **Built-in Render Pipeline**. The [stable SDK 3.10.7](https://creators.vrchat.com/releases/release-3-10-7/)
is a Unity 2022.3 migration input. An Editor upgrade alone cannot migrate that SDK.

Check the [beta Editor pin](https://vrc-beta-docs.netlify.app/sdk/upgrade/current-unity-version/)
and [SDK release notes](https://vrc-beta-docs.netlify.app/releases/release-3-11-0/)
for the requested channel before changing versions. A later release needs fresh
evidence. Do not downgrade it to make the bundled check pass.

- **New world** — Use the [Unity 6 Worlds template](https://vrc-beta-docs.netlify.app/sdk/upgrade/worlds-and-avatars-in-6000/)
  in a compatible Creator Companion (VCC). Confirm the resulting Editor and SDK
  versions. Skip legacy scene conversions.
- **Existing Unity 6 project** — Check saved versions and the selected live Editor
  before a version-dependent operation. For a local fix, inspect only the affected
  features below. Do not rerun the entire migration.
- **Unity 2022 source** — Identify migration risks without changing the original.
  Ongoing edits, builds and uploads in the old version are out of scope. Only
  an explicit migration request proceeds to [Migration](#migration).

## Offline version check

Run `python3 scripts/audit_vrchat_world.py --project "/path/to/World" --summary`
from the skill folder. The summary skips Git, scene inventory and file hashing.
Omit `--summary` when those details matter. Both forms check the same Unity 6
target without starting an Editor. For a requested report, use `--output` with
a destination outside the project.

| Result | Meaning | Next step |
| --- | --- | --- |
| `PASS` (0) | Saved Editor version and resolved Worlds/Base pair match the reviewed target. | Check the live Editor and relevant SDK state for Editor work. |
| `FAIL` (1) | The Editor differs from this target, a known incompatible SDK or conflicting versions were found, or metadata is malformed. | Inspect `errors` and reconcile the source and target before acting. |
| `BLOCKED` (1) | Version evidence is missing, a declared version needs reconciliation, or the SDK is outside the reviewed releases. | Inspect `unity6.unverified` and check the actual package resolution or newer release notes. |

An invalid project directory or arguments return 2. VPM `dependencies` can be
ranges. The check flags differing literal versions and leaves range resolution
to the package manager. Use `locked` in `Packages/vpm-manifest.json` and the
packages' own `Packages/com.vrchat.{worlds,base}/package.json` files. A lock alone cannot
prove installation, compilation, scene conversion, or upload readiness.
Schema 2 always enforces the version check. Older calls with `--unity6` still work.

## Migration

Follow [VRChat's project migration guide](https://vrc-beta-docs.netlify.app/sdk/upgrade/unity-6000/).
Treat the migration as a separate operation from testing or publishing.

1. Verify a recoverable copy of the full project, including modified or untracked
   assets and their `.meta` files. Check any local packages outside the project.
   VCC backup ZIPs omit edits in `Udon`, `UdonSharp` and `VRChat Examples`.
   Keep the original intact. An exported `.unitypackage` is insufficient.
2. With the working copy still on 2022.3.22f1, capture relevant Console and SDK Builder
   findings, scene paths and a baseline for affected behavior or visuals. Flag
   source blockers before conversion. Verify third-party package support for the target.
3. Ensure the copy is closed and saved. Never close a user session without
   consent. Use a Unity 6-capable VCC and select **Migrate to Unity 6000** for
   that copy. Verify its path when VCC opens it. Installing an Editor in Hub
   does not update the SDK. Avoid rewriting `ProjectVersion.txt` by hand.
4. Allow import, API updates and domain reload to settle. Review changes from
   **VRChat SDK → Utilities → Upgrade Wizard** and outstanding SDK alerts.
   Review each migrated scene individually. Record completed conversions to
   avoid applying them twice. Resolve errors before saving further scene edits.
5. Recheck the saved version pair, diff of packages/settings/assets, new Console
   messages, SDK Builder alerts, UdonSharp compilation and affected serialized
   bindings. Compare against the baseline. Only run authorized runtime tests.
   If migration fails, make a fresh copy from the preserved source. Never
   reopen the converted project in the older Editor.

## Feature checks

Use the [VRChat change list](https://vrc-beta-docs.netlify.app/sdk/upgrade/unity-6000/#changes-in-unity-6000)
for affected content. Distinguish automatic edits from remaining work.

| Affected feature | Action and observable check |
| --- | --- |
| Rigidbody velocity | Inspect Unity API Updater changes from `Rigidbody.velocity` to `linearVelocity` in UdonSharp. Use the wizard for Udon Graph. For custom UASM generators update the `UnityEngineRigidbody` externs from `__get_velocity` / `__set_velocity` to `__get_linearVelocity` / `__set_linearVelocity`. Regenerate and verify the backing program. Leave `VRCPlayerApi.GetVelocity()` and unrelated APIs alone. |
| Forces and torque | Review `AddForce`, `AddTorque`, their relative variants, `AddForceAtPosition` and `AddExplosionForce` using `Acceleration` or `VelocityChange`. VRChat suggests `ForceMode.Force` with mass scaling. Check the actual timestep, inertia, application point and intended impulse before adapting each call. Compare linear and angular motion against the baseline. Avoid a global replacement. |
| TextMeshPro | Review the wizard's TMP resource/shader update. For each migrated scene still needing color conversion, use the wizard **or** **VRChat SDK → Utilities → Convert Current Scene TextMeshPro Colors → To Gamma** once. Compare text against the original under the same lighting. Keep glyph atlas regeneration separate. |
| Particles | For Ring Buffer **Loop Until Replaced**, observe sustained emission at **Max Particles**. Adjust the limit only if emission stalls and the target performance budget permits it. |
| Navigation | Look for `NavMeshAgent` and `NavMeshObstacle` on the same object. Review the wizard/Builder fix that removes the obstacle and check avoidance, priority and route behavior. Preserve unrelated obstacles. |
| Lighting | Unity 6 removes automatic baked lighting. Inspect the Lighting Data Asset, lightmaps and environment probes after import. If a rebake is in scope, generate lighting explicitly and compare representative views. See [Unity's upgrade guide](https://docs.unity.com/en-us/engine/6000.0/manual/upgrade-guides/upgrade-guide-unity6). |

## Build Profiles

The offline `buildSettings` list covers global scene entries only. A Unity 6
profile can override them. For a Unity player build, read the effective scene
list in the selected Editor, preserving order and enabled flags. In Editor
code, with `UnityEditor` and `UnityEditor.Build.Profile` available, use

```csharp
var profile = BuildProfile.GetActiveBuildProfile();
var scenes = profile == null ? EditorBuildSettings.globalScenes : profile.GetScenesForBuild();
```

A [null profile](https://docs.unity3d.com/6000.0/Documentation/ScriptReference/Build.Profile.BuildProfile.GetActiveBuildProfile.html)
means a platform profile is active. [GetScenesForBuild](https://docs.unity3d.com/6000.0/Documentation/ScriptReference/Build.Profile.BuildProfile.GetScenesForBuild.html)
handles a custom profile with or without an override. Separately verify the
intended VRChat scene, its `VRCSceneDescriptor` and the SDK Builder target.
Never infer the upload scene from the first entry or switch profiles to inspect them.

## Unity Pipeline

Use the [official Unity CLI and Pipeline package](https://docs.unity.com/en-us/unity-cli/unity-pipeline/unity-pipeline-package)
when available for a running Unity 6 Editor. For discovery, substitute the
absolute path of the intended project.

```sh
unity pipeline editors
unity command --project-path="/absolute/path/to/World"
```

Match the reported path, Editor version, connected Pipeline instance and
available commands before invoking anything. Keep the explicit project path on
subsequent commands. Installing Pipeline changes the project and can install
agent skills. Skip installation, login, and arbitrary code evaluation during
diagnosis. If disconnected, continue offline checks or use a verified,
authorized [MCP connection](unity-mcp-workflow.md) for independent work.

Apply the [same preflight and recovery rules](safe-mutation-workflow.md)
to either transport. A disconnect during import or reload leaves the action
unresolved. Inspect the original run and saved state before any retry.

## Upload

The first successful Unity 6 upload blocks later Unity 2022 uploads for the
**same world ID**. A local backup cannot undo that restriction. Confirm that
the requested upload covers this ID and the one-way transition. Check the
target platforms and test results before publishing.

[SDK 3.11.0-beta.3](https://vrc-beta-docs.netlify.app/releases/release-3-11-0/)
also requires the world's AI usage disclosure for scripted uploads.
Use the creator's actual selection. Never guess `ai_none`, combine it with
other AI tags, or change remote metadata during a local migration.
