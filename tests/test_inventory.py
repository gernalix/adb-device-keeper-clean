"""No host paths, ADB commands or physical devices in this suite."""
from contextlib import closing
from pathlib import Path
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest

TOOL = Path(__file__).resolve().parents[1] / "bin/adb-device-keeper-inventory"
SYNTHETIC = (
    "Example_A|Fixture|Model A|fixture_a|SAMPLE1|adb-SAMPLE1-\n"
    "Example_B|Fixture|Model B|fixture_b|SAMPLE2|adb-SAMPLE2-\n"
)


class InventoryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.database = self.home / ".local/share/adb-device-keeper/devices.sqlite"
        self.config = self.home / ".config/codex/secrets/adb-device-keeper/config"
        self.config.parent.mkdir(mode=0o700, parents=True)
        self.config.touch(mode=0o600)
        self.config.write_text(SYNTHETIC)

    def invoke(self, *args, ok=True, **extra):
        result = subprocess.run([sys.executable, "-IB", str(TOOL), *map(str, args)],
                                capture_output=True, text=True,
                                env={"HOME": str(self.home), "PATH": os.defpath, **extra})
        self.assertEqual(result.returncode, 0 if ok else 2)
        self.assertEqual(result.stdout, "INVENTORY=PASS\n" if ok else "")
        self.assertEqual(result.stderr, "" if ok else "INVENTORY=FAIL\n")

    def test_legacy_and_import_round_trip_no_overwrite(self):
        self.invoke("--check")
        self.assertFalse(self.database.exists())
        self.invoke("--import-config", self.config)
        self.assertEqual(self.database.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.database.parent.stat().st_mode & 0o777, 0o700)
        self.assertEqual(self.config.read_text(), SYNTHETIC)
        self.invoke("--import-config", self.config, ok=False)
        self.config.write_text("invalid")
        self.invoke("--check")
        with closing(sqlite3.connect(self.database)) as db:
            rows = db.execute("SELECT name, manufacturer, model, product_device, "
                              "hardware_serial, mdns_prefix FROM devices ORDER BY slot")
            self.assertEqual(["|".join(r) for r in rows], SYNTHETIC.splitlines())

    def test_no_fallback_on_disabled_device_or_damaged_database(self):
        self.invoke("--import-config", self.config)
        with closing(sqlite3.connect(self.database)) as db:
            db.execute("UPDATE devices SET authorized = 0 WHERE slot = 1")
            db.commit()
        self.invoke("--check", ok=False)
        self.database.write_text("damaged")
        self.invoke("--check", ok=False)

    def test_fail_closed_on_permissions_symlinks_worktrees_and_orphans(self):
        self.config.chmod(0o640)
        self.invoke("--import-config", self.config, ok=False)
        self.config.chmod(0o600)
        link = self.home / "link"
        link.symlink_to(self.config)
        self.invoke("--import-config", link, ok=False)
        self.database.parent.mkdir(parents=True, mode=0o700)
        Path(str(self.database) + "-wal").touch(mode=0o600)
        self.invoke("--import-config", self.config, ok=False)
        self.invoke("--check", ok=False)
        (self.home / ".git").touch()
        self.invoke("--import-config", self.config, ok=False,
                    ADB_DEVICE_KEEPER_DATABASE=str(self.home / "private.sqlite"))
        self.assertFalse(self.database.exists())

    def test_invalid_duplicate_or_ambiguous_identities(self):
        for config in (SYNTHETIC.splitlines()[0], SYNTHETIC.replace("SAMPLE2", "SAMPLE1"),
                       SYNTHETIC.replace("Example_B", "example_a"),
                       SYNTHETIC.replace("adb-SAMPLE1-", "adb-other-"),
                       SYNTHETIC.replace("Model A", "extra|field")):
            self.config.write_text(config)
            self.invoke("--import-config", self.config, ok=False)
        self.assertFalse(self.database.exists())

    def test_no_console_dump_or_ambiguous_source(self):
        self.invoke("--keeper", ok=False)
        self.invoke("--check", ok=False, ADB_DEVICE_KEEPER_DATABASE=str(self.database))
        self.invoke("--check", ok=False, ADB_DEVICE_KEEPER_DATABASE=str(self.database),
                    ADB_DEVICE_KEEPER_CONFIG=str(self.config))
        self.invoke("--check", ok=False, ADB_DEVICE_KEEPER_CONFIG="relative")


if __name__ == "__main__":
    unittest.main()
