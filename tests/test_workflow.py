from __future__ import annotations

import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from workflow.artifacts import check_all, fingerprint  # noqa: E402
from workflow.executor import run_stages  # noqa: E402
from workflow.model import (  # noqa: E402
    Artifact,
    Stage,
    expand_variables,
    load_project,
    load_release,
    topo_order,
)


class ConfigTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.project = load_project(ROOT / "workflow.yaml")
        cls.release = load_release(cls.project)

    def test_active_release_and_stage_graph(self) -> None:
        self.assertEqual(self.project.active_release, "v06")
        self.assertEqual(self.release.id, "v06")
        self.assertEqual(self.release.verify_stage, "verify_release")
        ids = [stage.id for stage in self.release.stages]
        self.assertEqual(ids[-1], "verify_release")
        self.assertIn("render_4k", ids)
        self.assertIn("verify_release", ids)

    def test_every_dependency_precedes_its_stage(self) -> None:
        order = topo_order(self.release)
        position = {stage_id: index for index, stage_id in enumerate(order)}
        self.assertEqual(order[-1], "verify_release")
        for stage in self.release.stages:
            for need in stage.needs:
                self.assertLess(position[need], position[stage.id], (need, stage.id))

    def test_verify_dependency_closure(self) -> None:
        order = topo_order(self.release, ["verify_release"])
        self.assertEqual(order[-1], "verify_release")
        self.assertIn("render_1080_forest", order)
        self.assertIn("package_web", order)
        self.assertEqual(len(order), len(set(order)))

    def test_unknown_target_is_rejected(self) -> None:
        with self.assertRaises(Exception):
            topo_order(self.release, ["no-such-stage"])


class ArtifactTests(unittest.TestCase):
    def test_template_range_and_min_bytes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            frames = root / "frames"
            frames.mkdir()
            (frames / "f0001.png").write_bytes(b"a" * 20)
            (frames / "f0002.png").write_bytes(b"a" * 20)
            spec = Artifact(template="frames/f%04d.png", start=1, end=2, min_bytes=10)
            ok, message, _ = check_all((spec,), root, {})
            self.assertTrue(ok, message)
            (frames / "f0002.png").unlink()
            ok, message, results = check_all((spec,), root, {})
            self.assertFalse(ok)
            self.assertIn("missing", message)
            self.assertEqual(results[0]["expected"], 2)

    def test_glob_count(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            parts = root / "segments"
            parts.mkdir()
            for i in range(2):
                (parts / f"p{i}.mp4").write_bytes(b"x")
            spec = Artifact(glob="segments/p*.mp4", count=2)
            self.assertTrue(check_all((spec,), root, {})[0])
            spec = Artifact(glob="segments/p*.mp4", count=3)
            self.assertFalse(check_all((spec,), root, {})[0])

    def test_optional_missing_and_variable_expansion(self) -> None:
        spec = Artifact(path="{out}/missing.png", optional=True)
        ok, _, _ = check_all((spec,), Path("."), {"out": "05_render"})
        self.assertTrue(ok)
        with self.assertRaises(Exception):
            expand_variables("{unknown}", {})

    def test_fingerprint_changes_with_input_content(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "input.bin"
            source.write_bytes(b"one")
            stage = Stage(
                id="demo",
                title="demo",
                needs=(),
                commands=(("tool", "--in", "input.bin"),),
                inputs=(Artifact(path="input.bin"),),
                outputs=(),
            )
            first = fingerprint(stage, root, {})
            source.write_bytes(b"two-two")
            second = fingerprint(stage, root, {})
            self.assertNotEqual(first, second)
            source.write_bytes(b"one")
            os.utime(source, ns=(1_000_000_000, 1_000_000_000))
            third = fingerprint(stage, root, {})
            self.assertNotEqual(first, third)


class ExecutionTests(unittest.TestCase):
    def test_run_then_skip_using_state(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "workflow" / "releases").mkdir(parents=True)
            script = root / "make.py"
            script.write_text(
                "from pathlib import Path\n"
                "Path('out.txt').write_text('ok', encoding='utf-8')\n"
                "with Path('executions.txt').open('a', encoding='utf-8') as f: f.write('x')\n",
                encoding="utf-8",
            )
            project_yaml = root / "workflow.yaml"
            project_yaml.write_text(
                "schema: 1\n"
                "project:\n"
                "  name: test\n"
                "  active_release: demo\n",
                encoding="utf-8",
            )
            (root / "workflow" / "releases" / "demo.yaml").write_text(
                "schema: 1\n"
                "id: demo\n"
                "title: Demo\n"
                "output_root: out\n"
                "stages:\n"
                "  - id: make\n"
                "    title: Make output\n"
                "    needs: []\n"
                "    commands:\n"
                f"      - [{sys.executable!r}, 'make.py']\n"
                "    inputs:\n"
                "      - path: make.py\n"
                "    outputs:\n"
                "      - path: out.txt\n",
                encoding="utf-8",
            )
            project = load_project(project_yaml)
            release = load_release(project, "demo")
            with redirect_stdout(StringIO()):
                first = run_stages(project, release, ["make"], quiet=True)
                self.assertEqual(first, 0)
                self.assertFalse((root / "out.txt").read_text() == "")
                self.assertEqual((root / "executions.txt").read_text(), "x")
                second = run_stages(project, release, ["make"], quiet=True)
                self.assertEqual(second, 0)
            self.assertEqual((root / "executions.txt").read_text(), "x")
            self.assertTrue((root / "logs" / "workflow" / "demo" / "state.json").is_file())


if __name__ == "__main__":
    unittest.main()
