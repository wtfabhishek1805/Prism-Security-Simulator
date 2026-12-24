from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import deploy_usb as usb


class DeploymentTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.source = self.base / "Prism-1.1.exe"
        self.source.write_bytes(b"test pattern"*200000)
        self.checksum = usb.digest(self.source)
        self.vol = usb.Volume(self.base / "test-drive", "1", "Test")
        self.vol.root.mkdir()
        self.dest = self.vol.root / usb.FOLDER / usb.EXE

    def copy(self):
        return usb.copy_verified(self.source, self.checksum, self.vol, lambda:self.vol)

    def test_validate_letter(self):
        for value in ("e", "E:", " e:\\ "):
            self.assertEqual(usb.drive_letter(value), "E:")
        for value in ("", "E:folder", "\\\\network", "C:/", "E:&", "E:\\..", "a:b", "1:"):
            with self.assertRaises(ValueError):
                usb.drive_letter(value)

    def test_verified_only_file(self):
        self.assertEqual(self.copy(), self.dest)
        self.assertEqual(list(self.dest.parent.iterdir()), [self.dest])
        self.assertEqual(usb.digest(self.dest), self.checksum)

    def test_preserves_existing_file(self):
        self.dest.parent.mkdir()
        self.dest.write_bytes(b"existing")
        with self.assertRaises(FileExistsError):
            self.copy()
        self.assertEqual(self.dest.read_bytes(), b"existing")

    def test_changed_volume_and_bad_build_refused(self):
        other = usb.Volume(self.vol.root, "2", "Test")
        with self.assertRaises(ValueError):
            usb.copy_verified(self.source, self.checksum, self.vol, lambda: other)
        with self.assertRaises(ValueError):
            usb.copy_verified(self.source, "bad", self.vol, lambda: self.vol)
        self.assertEqual(list(self.vol.root.iterdir()), [])

    def test_declines_symbolic_link(self):
        try:
            self.dest.parent.symlink_to(self.base, target_is_directory=True)
        except OSError:
            self.skipTest("This system does not permit the test symlink.")
        with self.assertRaises(ValueError):
            self.copy()

    def test_corrupt_readback_fails(self):
        with patch.object(usb, "digest", side_effect=[self.checksum, "different"]):
            with self.assertRaises(OSError):
                self.copy()

    def test_rejects_fixed_drive_before_inspection(self):
        with patch.object(usb.sys, "platform", "win32"), patch.object(
                usb.ctypes, "WinDLL", create=True) as dll:
            dll.return_value.GetDriveTypeW.return_value = 3
            with self.assertRaises(ValueError):
                usb.inspect("C:")
            dll.return_value.GetVolumeInformationW.assert_not_called()

    def test_preconfirmed_e_only(self):
        import io
        from contextlib import redirect_stdout
        (self.base / "Prism-1.1.sha256").write_text(self.checksum + "  Prism-1.1.exe\n", encoding="ascii")
        def selected(letter):
            self.assertEqual(letter, "E:")
            return self.vol
        out = io.StringIO()
        with patch.object(usb.sys, "platform", "win32"), patch.object(usb, "DIST", self.base), \
                patch.object(usb, "inspect", side_effect=selected), redirect_stdout(out):
            self.assertEqual(usb.main(), 0)
            self.assertIn("Verified", out.getvalue())
            self.assertEqual(usb.main(), 1)
            self.assertIn("already exists", out.getvalue())
        self.assertEqual(usb.digest(self.dest), self.checksum)

    def test_old_usb_exe_is_untouched(self):
        self.dest.parent.mkdir()
        previous = self.dest.parent / "Prism.exe"
        previous.write_bytes(b"previous version")
        self.copy()
        self.assertEqual(previous.read_bytes(), b"previous version")
        self.assertEqual(self.dest.name, "Prism-1.1.exe")
        self.assertEqual(usb.digest(self.dest), self.checksum)
