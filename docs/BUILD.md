# Packaging notes

The standard Windows path is in the project README and Build.cmd. This page records how the original 1.1 release was made in a Linux development workspace.

## Explicit Windows package

The shipped executable uses PyInstaller 6.15's archive writers, Python startup modules and original Windows x64 console bootloader. A fixed list of Windows files replaces automatic dependency analysis. Only Windows binaries go into the session. LIEF adds the icon and manifest resources to that bootloader. A small launcher, compiled by Zig, embeds the resulting PyInstaller session as a Windows resource.

Version 1.1 uses the existing preparation console and waits for the local session to exit before cleanup. The dashboard remains a full-screen Qt window. Both executable manifests request Common Controls 6 and the current user's privileges. The new bootloader removes the direct import of ordinal 380 from COMCTL32.dll. The release tests check both executable imports and application manifests.

The developer-side version of Python was 3.12. The embedded Windows runtime is CPython 3.12.10 x64. The generated program does not invoke pip, request network access or install anything.

## Alternative build from a Linux x64 workspace

Run in a clean copy of the project, using CPython 3.12. The following example puts all intermediate inputs in a new local directory. It requires pip, curl and unzip. Downloaded development inputs are not deployed.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt lief==0.17.3
mkdir -p inputs/embed inputs/packages inputs/wheels
curl --fail --location https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip -o inputs/runtime.zip
unzip -q inputs/runtime.zip -d inputs/embed
python -m pip download --no-deps --only-binary :all: --python-version 312 --platform win_amd64 -d inputs/wheels PySide6-Essentials==6.8.3 shiboken6==6.8.3 pyinstaller==6.15.0
for wheel in inputs/wheels/*.whl
do
    unzip -q "$wheel" -d inputs/packages
done
python tools/freeze_explicit.py inputs/embed inputs/packages
python tools/wrap.py
python tools/freeze_copy.py inputs/embed inputs/packages
python -m unittest discover -s tests -v
```

The archive builder checks Python bytecode compatibility, verifies the table of contents and reads the binary, data and PYZ entries back. The wrapper compares the embedded resource against its input, checks the PE architecture, GUI subsystem, manifest, version and icon, and records the resulting SHA-256 digest. Rebuilds can have different hashes due to compiler timestamps and embedded source paths.

The normal Windows build uses PyInstaller's native analysis and the same wrapper. Its file selections can differ from this explicit build. Test a rebuild on the intended Windows machine before deployment.
