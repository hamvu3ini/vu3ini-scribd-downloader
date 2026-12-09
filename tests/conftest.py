import os
import socket
import subprocess
import sys
import tempfile

import pytest

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TESTS = os.path.join(APP, "tests")
sys.path[:0] = [APP, TESTS]
os.environ.setdefault("VU3INI_CHROME_ROOT", "/home/claude/work/linuxchrome")


@pytest.fixture(autouse=True)
def isolated_home(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "cfg"))
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    os.makedirs(tmp_path / "home", exist_ok=True)
    yield


@pytest.fixture(scope="session")
def mock_scribd():
    d = tempfile.mkdtemp()
    cert, key = os.path.join(d, "c.pem"), os.path.join(d, "k.pem")
    subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "2",
                    "-subj", "/CN=www.scribd.com", "-keyout", key, "-out", cert],
                   check=True, capture_output=True)
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    import mock_scribd as m
    srv = m.serve(port, cert, key)
    os.environ["MOCK_SCRIBD_PORT"] = str(port)
    yield port
    srv.shutdown()
