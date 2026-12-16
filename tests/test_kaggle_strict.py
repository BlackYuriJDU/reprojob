"""``--strict`` for Kaggle collect/verify, and lock package checks."""

from __future__ import annotations

import contextlib
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from reprojob import kaggle as kaggle_mod
from reprojob import run as run_mod
from reprojob.config import DEFAULT_RESULT_DIR, ConfigError, lock_config_from_dict
from tests._helpers import FakeKaggle, make_repo, toy_job


class StrictVerifyTest(unittest.TestCase):
    def setUp(self) -> None:
        self._td = tempfile.TemporaryDirectory()
        self.tmp = Path(self._td.name)
        self.root = make_repo(self.tmp, {"toy": toy_job(kaggle={"timeout_minutes": 5})})
        fake = FakeKaggle(self.tmp)
        kaggle_mod.submit("toy", fake, self.root)
        self.good = self.tmp / "good"
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(kaggle_mod.collect("toy", fake, self.good, None, root=self.root), 0)

    def tearDown(self) -> None:
        self._td.cleanup()

    def _variant(self, name: str, **changes: object) -> Path:
        out = self.tmp / name
        shutil.copytree(self.good, out)
        path = out / DEFAULT_RESULT_DIR / "manifest.json"
        manifest = json.loads(path.read_text(encoding="utf-8"))
        for key, value in changes.items():
            if key == "matches_lock":
                manifest["environment"]["matches_lock"] = value
            else:
                manifest[key] = value
        path.write_text(json.dumps(manifest), encoding="utf-8")
        return out

    def _verify(self, out: Path, *, strict: bool) -> tuple[int, str]:
        err = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            rc = kaggle_mod.verify(out, strict=strict)
        return rc, err.getvalue()

    def test_clean_output_passes_strict(self) -> None:
        self.assertEqual(self._verify(self.good, strict=True)[0], 0)

    def test_lock_mismatch_warns_and_fails_under_strict(self) -> None:
        out = self._variant("nolock", matches_lock=False)
        rc, err = self._verify(out, strict=False)
        self.assertEqual(rc, 0)
        self.assertIn("does not match the configured lock", err)
        self.assertEqual(self._verify(out, strict=True)[0], run_mod.MISMATCH_EXIT)

    def test_unenforced_exact_check_warns_and_fails_under_strict(self) -> None:
        out = self._variant(
            "unenforced", exact_checks_enforced=False, stdout_matches_expected=False
        )
        rc, err = self._verify(out, strict=False)
        self.assertEqual(rc, 0)
        self.assertIn("not enforced", err)
        self.assertEqual(self._verify(out, strict=True)[0], run_mod.MISMATCH_EXIT)

    def test_strict_cli_flag(self) -> None:
        out = self._variant("cli", matches_lock=False)
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(kaggle_mod.main(["verify", str(out)]), 0)
            self.assertEqual(kaggle_mod.main(["verify", str(out), "--strict"]), 3)


class LockPackagesTest(unittest.TestCase):
    def test_packages_without_lockfile_is_an_error(self) -> None:
        with self.assertRaises(ConfigError):
            lock_config_from_dict({"packages": ["numpy"]})

    def test_lockfile_without_package_list_checks_every_pin(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "requirements.lock").write_text(
                "reprojob-surely-not-installed==1.0\n", encoding="utf-8"
            )
            cfg = lock_config_from_dict({"file": "requirements.lock"})
            env = run_mod.environment(root, "python3", cfg)
            self.assertIn("reprojob-surely-not-installed", env["packages"])
            self.assertFalse(env["matches_lock"])


if __name__ == "__main__":
    unittest.main()
