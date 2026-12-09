"""Test-only runner: same as vu3ini_scribd.runner, but Chrome resolves www.scribd.com
to the local mock server and trusts its self-signed certificate. Never shipped."""

import os
import sys

from vu3ini_scribd import runner

_orig_patch = runner.patch_engine


def patch_engine(mod, device, chrome, driver):
    _orig_patch(mod, device, chrome, driver)
    inner = mod.build_chrome_options
    port = os.environ["MOCK_SCRIBD_PORT"]

    def opts(profile):
        o = inner(profile)
        o.add_argument(f"--host-resolver-rules=MAP www.scribd.com 127.0.0.1:{port}")
        o.add_argument("--ignore-certificate-errors")
        o.add_argument("--no-proxy-server")
        return o
    mod.build_chrome_options = opts


runner.patch_engine = patch_engine

if __name__ == "__main__":
    if os.environ.get("MOCK_FAIL_GPU") == "1" and os.environ.get("VU3INI_DEVICE") == "gpu":
        print("Export failed: WebDriverException: GPU process crashed: out of memory")
        sys.exit(1)
    sys.exit(runner.main())
