# Prism 1.1 test record

This build targets Windows 10 (1809+) and Windows 11, both x64. The original portable executable had SHA-256 `4ea43df0a5ed66a01aa22626d78a2cd4ece8319e20fb8a65431323a8df576ea3`. Rebuilds can produce different hashes.

## Windows startup fix

Version 1.0 produced “Ordinal 380 Not Found” for `PrismSession.exe`. Inspecting the actual 1.0 release showed a direct COMCTL32.dll ordinal 380 import and a missing Common Controls v6 declaration in the embedded session. The failure happened before the Python program could start.

Version 1.1 uses the PyInstaller console loader with the existing preparation console. It retains the full-screen Qt window. The release tests inspect the launcher, the embedded session and all 30 bundled DLL and PYD files, including delay imports. None imports that ordinal from COMCTL32.dll. Both executables request Common Controls v6 and run with the user's existing privileges. Only a run on the affected Windows computer can confirm the result there.

## Checks completed

| Check | Result |
| --- | --- |
| Automated tests | 21 passed with Python 3.12 and PySide6 6.8.3 on Linux. See [test output](docs/Automated-tests.txt). |
| Repeated operation | An accelerated engine test crossed 1,000 automatic scan boundaries. Counters reset and earlier scan plans were released. |
| Keyboard controls | Qt key events for Ctrl + Shift + Q closed the dashboard and stopped the timer in each phase and at completion. Q, Ctrl + Q and Escape alone left the session running. Ordinary window closure stopped the timer. |
| Layout | Checked the Qt renderer with different window sizes. [Design preview](docs/Preview.png) |
| Packaging | Checked both PE architectures, the icon and version resources, the embedded session bytes, the included assets and Windows Qt plugin, the application manifests and the release SHA-256. |
| Copy verification | A temporary directory test copied the actual 1.1 build and verified its SHA-256, preserved the old executable byte for byte and refused to overwrite the new file on a second run. Mocked drive checks exercised fixed drives, changed volumes, redirected paths and read-back mismatches. |
| Other platforms | Running main.py on Linux printed the unsupported-platform message and returned status 1. The tests also exercised mocked platform identifiers. |

## Packaged session

In an isolated, offline emulator running Wine 10, the final Windows executable started from a mapped test drive. The launcher exited with status 0 after staging its local session. The Qt dashboard filled the 1366 × 768 desktop. The [first capture](docs/Packaged-start.png) shows the first cycle at 26% after ten seconds.

With the dashboard active, the test moved the simulated drive directory and verified that the original executable path no longer existed. The [second capture](docs/Packaged-session.png) shows cycle 2 at 47% after 63 seconds of session time. The window remained full screen. Sending Ctrl + Shift + Q to that window closed Prism. At the check ten seconds later, the temporary directory was empty and no Prism process remained.

![Prism 1.1 running a second scan after the original path became unavailable](docs/Packaged-session.png)

The separate copy helper ran without a mapped E: drive. It declined deployment and returned status 1 as expected.

## Remaining hardware checks

No native Windows desktop or physical pendrive was attached to this workspace. Real USB ejection, the Windows build script, the local device policy for unsigned applications and a successful transfer to a real removable volume still need testing on Windows. Use the [local and physical removal checklist](README.md) on a computer you have permission to use. Wait for visible scan progress before asking Windows to eject the drive.

## Build method

This release uses Windows CPython 3.12.10, Qt for Python 6.8.3 and the Windows PyInstaller 6.15.0 bootloader. The small Windows launcher was cross-compiled with Zig 0.13.0. The copy helper is separate from the simulation. Both executables are unsigned.

The [packaging notes](docs/BUILD.md) cover the explicit build used here. Build.cmd and Prism.spec provide the usual native Windows build.
