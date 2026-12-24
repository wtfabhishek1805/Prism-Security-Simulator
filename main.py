"""Entry point. Reject unsupported hosts before loading Qt or the simulation."""
import sys


def main() -> int:
    if sys.platform != "win32":
        print("Prism is a Windows 10 / 11 security simulation. This platform is unsupported.")
        return 1
    version = sys.getwindowsversion()
    if version.major != 10 or version.product_type != 1 or version.build < 17763:
        import ctypes
        ctypes.windll.user32.MessageBoxW(
            None, "Prism requires Windows 10 (1809 or newer) or Windows 11.",
            "Unsupported platform", 0x40)
        return 1
    from prism.app import run
    return run()


if __name__ == "__main__":
    raise SystemExit(main())
