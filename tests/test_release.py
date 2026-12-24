"""Check the actual downloadable binary if this checkout includes one."""
import hashlib
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "dist" / "Prism-1.1.exe"


@unittest.skipUnless(APP.exists(), "No prebuilt release in this checkout")
class ReleaseTests(unittest.TestCase):
    def check_controls_imports(self, pe, label):
        """Check both ordinary and deferred imports in each shipped image."""
        for table in ("DIRECTORY_ENTRY_IMPORT", "DIRECTORY_ENTRY_DELAY_IMPORT"):
            for lib in getattr(pe, table, []):
                if lib.dll.lower() == b"comctl32.dll":
                    self.assertNotIn(380, [sym.ordinal for sym in lib.imports], label)

    def test_checksum(self):
        token, name = APP.with_suffix(".sha256").read_text("ascii").split()
        self.assertEqual(name, APP.name)
        self.assertEqual(token, hashlib.sha256(APP.read_bytes()).hexdigest())

    def test_resources_and_archive(self):
        import pefile
        from PyInstaller.archive.readers import CArchiveReader
        with pefile.PE(str(APP), fast_load=True) as pe:
            pe.parse_data_directories(directories=[2])
            self.assertEqual(pe.FILE_HEADER.Machine, 0x8664)
            self.assertEqual(pe.OPTIONAL_HEADER.Subsystem, 2)
            def resource(rid):
                e = next(e for e in pe.DIRECTORY_ENTRY_RESOURCE.entries if e.id == rid)
                d = e.directory.entries[0].directory.entries[0].data.struct
                return pe.get_data(d.OffsetToData, d.Size)
            self.assertIn(b'asInvoker', resource(24))
            payload = resource(10)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "PrismSession.exe"
            path.write_bytes(payload)
            frozen = CArchiveReader(str(path))
            entries = {key.replace(chr(92), "/"): key for key in frozen.toc}
            for file in (ROOT / "assets").iterdir():
                if file.is_file():
                    self.assertEqual(frozen.extract(entries["assets/"+file.name]), file.read_bytes())
            for name in ("python312.dll", "PySide6/QtWidgets.pyd",
                         "PySide6/plugins/platforms/qwindows.dll"):
                self.assertIn(name, entries)
            for name, path_in_archive in entries.items():
                if name.lower().endswith((".dll", ".pyd")):
                    with pefile.PE(data=frozen.extract(path_in_archive), fast_load=True) as dll:
                        dll.parse_data_directories(directories=[1, 13])
                        self.check_controls_imports(dll, name)
            pyz = next(key for key in frozen.toc if key.endswith(".pyz"))
            modules = frozen.open_embedded_archive(pyz).toc
            for module in ("prism.app", "prism.engine", "prism.dashboard", "prism.ui", "prism.orb"):
                self.assertIn(module, modules)
            self.assertNotIn("deploy_usb", modules)

    @unittest.skipUnless((ROOT / "Deploy_to_E.exe").is_file(), "No developer helper included")
    def test_deployer_separate_from_simulator(self):
        from PyInstaller.archive.readers import CArchiveReader
        import marshal
        path = ROOT / "Deploy_to_E.exe"
        archive = CArchiveReader(str(path))
        self.assertIn("deploy_usb", archive.toc)
        self.assertNotIn("main", archive.toc)
        code = marshal.loads(archive.extract("deploy_usb"))
        expected = compile((ROOT / "deploy_usb.py").read_bytes(), "deploy_usb.py", "exec")
        self.assertEqual(code, expected)

    def test_windows_startup_dependencies(self):
        """Regression for the Windows 'ordinal 380' failure before Python startup."""
        from xml.etree import ElementTree
        import pefile

        def verify(pe, subsystem):
            pe.parse_data_directories(directories=[1, 2, 13])
            self.assertEqual(pe.OPTIONAL_HEADER.Subsystem, subsystem)
            self.check_controls_imports(pe, "launcher" if subsystem == 2 else "session")
            tree = {e.id:e for e in pe.DIRECTORY_ENTRY_RESOURCE.entries}
            names = {e.id:e for e in tree[24].directory.entries}
            self.assertIn(1, names)
            langs = names[1].directory.entries
            if subsystem == 3:
                self.assertIn(0, [lang.id for lang in langs])
            for lang in langs:
                segment = lang.data.struct
                doc = ElementTree.fromstring(pe.get_data(segment.OffsetToData, segment.Size))
                controls = doc.find("./{*}dependency/{*}dependentAssembly/"
                                    "{*}assemblyIdentity[@name='Microsoft.Windows.Common-Controls']")
                self.assertIsNotNone(controls)
                self.assertEqual(controls.get('version'), '6.0.0.0')
                self.assertEqual(controls.get('publicKeyToken'), '6595b64144ccf1df')
                self.assertEqual(doc.find('.//{*}requestedExecutionLevel').get('level'), 'asInvoker')
            return tree

        with pefile.PE(str(APP), fast_load=True) as app:
            tree = verify(app, 2)
            entry = next(e for e in tree[10].directory.entries if e.id == 101)
            payload = entry.directory.entries[0].data.struct
            session = app.get_data(payload.OffsetToData, payload.Size)
        with pefile.PE(data=session, fast_load=True) as inner:
            verify(inner, 3)
