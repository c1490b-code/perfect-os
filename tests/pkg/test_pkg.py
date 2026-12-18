import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

MODULE_PATH = Path(__file__).resolve().parents[2] / "PKG" / "pkg.py"
SPEC = importlib.util.spec_from_file_location("perfect_os_pkg", MODULE_PATH)
pkg = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(pkg)


class PackageManagerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.originals = {
            key: getattr(pkg, key)
            for key in ("BASE", "DATA", "DB", "REPO", "LOG")
        }
        pkg.BASE = self.root / "PKG"
        pkg.DATA = pkg.BASE / "DATA"
        pkg.DB = pkg.DATA / "packages.db"
        pkg.REPO = pkg.BASE / "REPOSITORIES" / "official.json"
        pkg.LOG = pkg.BASE / "LOGS" / "pkg.log"

        self.local_path = self.root / "local-module"
        self.local_path.mkdir()

        pkg.CATALOG["test-local"] = {
            "type": "local",
            "version": "1.0",
            "path": str(self.local_path),
            "description": "Test local module",
            "dependencies": []
        }
        pkg.NATIVE_PACKAGES["test-native"] = "test-native-backend"

    def tearDown(self):
        for key, value in self.originals.items():
            setattr(pkg, key, value)
        pkg.CATALOG.pop("test-local", None)
        pkg.NATIVE_PACKAGES.pop("test-native", None)
        self.temp.cleanup()

    def test_local_package_registration(self):
        self.assertTrue(pkg.install(["test-local"]))
        db = pkg.database()
        row = db.execute(
            "SELECT type,source FROM installed WHERE name='test-local'"
        ).fetchone()
        db.close()
        self.assertEqual(row, ("local", str(self.local_path)))

    def test_native_package_registration(self):
        with patch.object(pkg, "native", return_value=True):
            self.assertTrue(pkg.install(["test-native"]))
        db = pkg.database()
        row = db.execute(
            "SELECT type FROM installed WHERE name='test-native'"
        ).fetchone()
        db.close()
        self.assertEqual(row, ("native",))

    def test_mixed_remove_preserves_unrequested_local_package(self):
        keep_path = self.root / "keep-local-module"
        keep_path.mkdir()

        db = pkg.database()
        db.execute(
            "INSERT INTO installed VALUES(?,?,?,?,?)",
            ("test-local", "1.0", "local", str(self.local_path), pkg.now())
        )
        db.execute(
            "INSERT INTO installed VALUES(?,?,?,?,?)",
            ("keep-local", "1.0", "local", str(keep_path), pkg.now())
        )
        db.execute(
            "INSERT INTO installed VALUES(?,?,?,?,?)",
            ("test-native", "native", "native", "test backend", pkg.now())
        )
        db.commit()
        db.close()

        with patch.object(pkg, "native", return_value=True) as native_call:
            self.assertTrue(pkg.remove(["test-local", "test-native"]))

        native_call.assert_called_once_with(
            ["uninstall", "test-native-backend"]
        )

        db = pkg.database()
        removed_local = db.execute(
            "SELECT type FROM installed WHERE name='test-local'"
        ).fetchone()
        kept_local = db.execute(
            "SELECT type,source FROM installed WHERE name='keep-local'"
        ).fetchone()
        removed_native = db.execute(
            "SELECT type FROM installed WHERE name='test-native'"
        ).fetchone()
        db.close()

        self.assertIsNone(removed_local)
        self.assertEqual(kept_local, ("local", str(keep_path)))
        self.assertIsNone(removed_native)

    def test_failed_native_remove_keeps_registry_entry(self):
        db = pkg.database()
        db.execute(
            "INSERT INTO installed VALUES(?,?,?,?,?)",
            ("test-native", "native", "native", "test backend", pkg.now())
        )
        db.commit()
        db.close()

        with patch.object(pkg, "native", return_value=False):
            self.assertFalse(pkg.remove(["test-native"]))

        db = pkg.database()
        row = db.execute(
            "SELECT type FROM installed WHERE name='test-native'"
        ).fetchone()
        db.close()
        self.assertEqual(row, ("native",))

    def test_repository_metadata_generation(self):
        with patch.object(pkg, "native", return_value=True):
            self.assertTrue(pkg.update())

        data = json.loads(pkg.REPO.read_text(encoding="utf-8"))
        self.assertEqual(data["name"], "PERFECT-OS Official Repository")
        self.assertIn("perfect-os", data["packages"])

        db = pkg.database()
        row = db.execute(
            "SELECT package_type FROM package_metadata WHERE name='perfect-os'"
        ).fetchone()
        db.close()
        self.assertEqual(row, ("local",))


if __name__ == "__main__":
    unittest.main()
