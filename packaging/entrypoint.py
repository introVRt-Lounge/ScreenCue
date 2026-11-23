"""PyInstaller entrypoint - keeps relative imports inside the screencue package working."""
from screencue.app import main

if __name__ == "__main__":
    raise SystemExit(main())
