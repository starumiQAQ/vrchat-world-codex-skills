"""Exercise the public CLI using temporary Unity project metadata. No Editor needed."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "build-vrchat-world/scripts/audit_vrchat_world.py"
EDITOR = "6000.0.67f1"
SDK = "3.11.0-beta.3"
WORLDS = "com.vrchat.worlds"
BASE = "com.vrchat.base"
VPM = "Packages/vpm-manifest.json"


class Unity6AuditTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.project = Path(temp.name) / "World with spaces"
        self.project.mkdir()

    def write(self, relative, data):
        path = self.project / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        if not isinstance(data, str):
            data = json.dumps(data)
        path.write_text(data, encoding="utf-8")

    def editor(self, version=EDITOR, revision=None):
        self.write(
            "ProjectSettings/ProjectVersion.txt",
            f"\ufeffm_EditorVersion: {version}\n"
            f"m_EditorVersionWithRevision: {revision or version} (abcdef)\n",
        )

    def lock(self, worlds=SDK, base=SDK):
        self.write(VPM, {
            "dependencies": {WORLDS: {"version": "3.11.x"}},
            "locked": {WORLDS: {"version": worlds}, BASE: {"version": base}},
        })

    def audit(self, expected, *args):
        cmd = [sys.executable, "-X", "utf8", str(SCRIPT), "--project", str(self.project), *args]
        result = subprocess.run(cmd, capture_output=True, encoding="utf-8", timeout=20)
        code = 0 if expected == "PASS" else 1
        self.assertEqual(result.returncode, code, result.stderr or result.stdout)
        report = json.loads(result.stdout)
        self.assertEqual(report["status"], expected, report)
        return report

    def test_supported_lock_and_global_scene_order(self):
        self.editor()
        self.lock()
        self.write("ProjectSettings/EditorBuildSettings.asset", """EditorBuildSettings:
  m_Scenes:
  - enabled: 1
    path: Assets/Start.unity
    guid: 1234
  - enabled: 0
    path: Assets/Archive.unity
    guid: 5678
  m_configObjects:
  - enabled: 1
    path: Assets/Unrelated.asset
""")
        report = self.audit("PASS")
        self.assertEqual(report["unity6"]["resolvedVersions"], {WORLDS: SDK, BASE: SDK})
        self.assertEqual(report["unity6"]["localPackages"], {})
        self.assertEqual(report["unity6"]["activeBuildProfile"], "NOT_CHECKED")
        settings = report["buildSettings"]
        self.assertEqual(settings["sceneScope"], "GLOBAL_ONLY")
        self.assertEqual(settings["scenePaths"], ["Assets/Start.unity", "Assets/Archive.unity"])
        self.assertEqual([item["enabled"] for item in settings["scenes"]], [True, False])

    def test_unity6_escaped_chinese_scene_path(self):
        self.editor()
        self.lock()
        # Unity 6000.0.67f1 serializes this name as a quoted scalar in the global list.
        path = "Assets/Scenes/测试 大厅 Probe2.unity"
        self.write(path, "scene\n")
        self.write("ProjectSettings/EditorBuildSettings.asset", r"""EditorBuildSettings:
  m_Scenes:
  - enabled: 1
    path: "Assets/Scenes/\u6D4B\u8BD5 \u5927\u5385 Probe2.unity"
    guid: a9d9f57e60379834a9d8bc4b77933c3f
  - enabled: 0
    path: Assets/Scenes/VRCDefaultWorldScene.unity
    guid: 5f75817dbaa6a63458a2a9159bc49e73
  m_configObjects: {}
""")
        report = self.audit("PASS")
        settings = report["buildSettings"]
        self.assertEqual(settings["scenePaths"], [path, "Assets/Scenes/VRCDefaultWorldScene.unity"])
        self.assertEqual([item["enabled"] for item in settings["scenes"]], [True, False])
        scenes = {item["path"]: item["exists"] for item in report["agentsAndScenes"]["majorScenes"]}
        self.assertTrue(scenes[path])
        self.assertFalse(scenes["Assets/Scenes/VRCDefaultWorldScene.unity"])
        record = next(row for row in report["coreFiles"] if row["path"] == path)
        self.assertEqual(len(record["sha256"]), 64)

    def test_single_quoted_scene_path_with_apostrophe(self):
        self.editor()
        self.lock()
        path = "Assets/Scenes/Player's #1.unity"
        self.write(path, "scene\n")
        self.write("ProjectSettings/EditorBuildSettings.asset", """EditorBuildSettings:
  m_Scenes:
  - enabled: 1
    path: 'Assets/Scenes/Player''s #1.unity'
    guid: 1234
""")
        report = self.audit("PASS")
        self.assertEqual(report["buildSettings"]["scenePaths"], [path])
        self.assertEqual(report["agentsAndScenes"]["majorScenes"], [{"path": path, "exists": True}])

    def test_local_packages_and_report_do_not_modify_project(self):
        self.editor()
        for name in (WORLDS, BASE):
            self.write(f"Packages/{name}/package.json", {"name": name, "version": SDK})

        def snapshot():
            return {p: (p.read_bytes(), p.stat().st_mtime_ns)
                    for p in self.project.rglob("*") if p.is_file()}

        before = snapshot()
        output = self.project.parent / "reports/audit.json"
        report = self.audit("PASS", "--output", str(output))
        self.assertEqual(snapshot(), before)
        self.assertEqual(report, json.loads(output.read_text(encoding="utf-8")))
        self.assertEqual(report["unity6"]["localPackages"], {WORLDS: SDK, BASE: SDK})

    def test_wrong_editor_or_inconsistent_revision(self):
        self.lock()
        for editor, revision in [("2022.3.22f1", None), ("6000.0.68f1", None),
                                 (EDITOR, "6000.0.68f1")]:
            with self.subTest(editor=editor, revision=revision):
                self.editor(editor, revision)
                self.assertTrue(self.audit("FAIL")["errors"])

    def test_missing_project_metadata_and_blank_editor(self):
        self.assertTrue(self.audit("BLOCKED")["unity6"]["unverified"])
        self.editor("", EDITOR)
        self.lock()
        report = self.audit("BLOCKED")
        self.assertEqual(report["projectVersion"]["m_EditorVersion"], "")

    def test_dependency_declarations_do_not_prove_resolution(self):
        self.editor()
        self.write(VPM, {"dependencies": {WORLDS: {"version": SDK}, BASE: "3.11.x"}})
        self.write("Packages/manifest.json", {"dependencies": {WORLDS: f"file:{WORLDS}"}})
        self.assertEqual(self.audit("BLOCKED")["unity6"]["resolvedVersions"], {})

    def test_base_alone_does_not_identify_a_world(self):
        self.editor()
        self.write(VPM, {"locked": {BASE: {"version": SDK}}})
        self.assertEqual(self.audit("BLOCKED")["unity6"]["resolvedVersions"], {BASE: SDK})

    def test_incompatible_and_mixed_sdk_pairs(self):
        self.editor()
        self.lock("3.10.7", "3.10.7")
        self.audit("FAIL")
        self.lock(SDK, "3.11.0-beta.2")
        self.audit("FAIL")

    def test_reviewed_earlier_betas(self):
        self.editor()
        for sdk in ("3.11.0-beta.1", "3.11.0-beta.2"):
            with self.subTest(sdk=sdk):
                self.lock(sdk, sdk)
                self.audit("PASS")

    def test_outdated_literal_declaration_needs_reconciliation(self):
        self.editor()
        self.lock()
        self.write("Packages/manifest.json", {"dependencies": {WORLDS: "3.10.7"}})
        self.assertTrue(self.audit("BLOCKED")["unity6"]["unverified"])

    def test_wrong_package_identity_overrides_good_lock(self):
        self.editor()
        self.lock()
        self.write(f"Packages/{WORLDS}/package.json", {"name": BASE, "version": SDK})
        self.audit("FAIL")

    def test_conflicting_lock_and_package(self):
        self.editor()
        self.lock()
        self.write(f"Packages/{WORLDS}/package.json", {"name": WORLDS, "version": "3.11.0-beta.1"})
        self.assertNotIn(WORLDS, self.audit("FAIL")["unity6"]["resolvedVersions"])

    def test_unreviewed_sdk_is_not_assumed_compatible(self):
        self.editor()
        self.lock("3.11.0-beta.99", "3.11.0-beta.99")
        self.assertTrue(self.audit("BLOCKED")["unity6"]["unverified"])

    def test_malformed_manifest_cannot_pass(self):
        self.editor()
        for data in ["{", {"locked": []}, {"locked": {WORLDS: {"version": 1}}}]:
            with self.subTest(data=data):
                self.write(VPM, data)
                self.assertTrue(self.audit("FAIL")["errors"])

    def test_legacy_project_cannot_pass_in_any_mode(self):
        self.editor("2022.3.22f1")
        self.lock("3.10.7", "3.10.7")
        for flags in [(), ("--summary",), ("--unity6",), ("--summary", "--unity6")]:
            with self.subTest(flags=flags):
                report = self.audit("FAIL", *flags)
                self.assertEqual(report["unity6"]["targetEditor"], EDITOR)
                self.assertEqual(report["projectVersion"]["m_EditorVersion"], "2022.3.22f1")

    def test_explicit_unity6_is_compatible_with_new_default(self):
        self.editor()
        self.lock()
        self.assertEqual(self.audit("PASS", "--unity6"), self.audit("PASS"))

    def test_summary_preserves_version_evidence_without_the_scene_inventory(self):
        self.editor()
        for status, sdk in [("PASS", SDK), ("BLOCKED", "3.11.0-beta.99"), ("FAIL", "3.10.7")]:
            with self.subTest(status=status):
                self.lock(sdk, sdk)
                full = self.audit(status)
                summary = self.audit(status, "--summary")
                for field in ("status", "errors", "unity6", "project", "schemaVersion"):
                    self.assertEqual(summary[field], full[field])
                self.assertEqual(summary["schemaVersion"], 2)
                self.assertEqual(summary["unity6"]["scope"], "SAVED_VERSIONS_ONLY")
                self.assertEqual(summary["projectVersion"]["m_EditorVersion"], EDITOR)
                self.assertEqual(summary["vrchatPackages"][VPM]["lockedPackages"][BASE], sdk)
                for field in ("coreFiles", "git", "buildSettings", "agentsAndScenes"):
                    self.assertNotIn(field, summary)
                self.assertNotIn("file", summary["projectVersion"])
                self.assertNotIn("file", summary["vrchatPackages"][VPM])


if __name__ == "__main__":
    unittest.main()
