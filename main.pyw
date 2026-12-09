"""Start VU3INI Scribd Downloader."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

# Point Tcl/Tk at the bundled library folders (the runtime is not "activated").
_lib = os.path.join(os.path.dirname(sys.executable), "Library", "lib")
for var, sub in (("TCL_LIBRARY", "tcl8.6"), ("TK_LIBRARY", "tk8.6")):
    p = os.path.join(_lib, sub)
    if os.path.isdir(p):
        os.environ[var] = p

from vu3ini_scribd import gui  # noqa: E402

if __name__ == "__main__":
    sys.excepthook = gui.report_crash
    sys.exit(gui.run())
