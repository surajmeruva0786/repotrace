import os
import subprocess
import sysconfig
from pathlib import Path


def test_installed_cli_shows_help(tmp_path):
    executable_name = "repotrace.exe" if os.name == "nt" else "repotrace"
    executable = Path(sysconfig.get_path("scripts")) / executable_name

    result = subprocess.run(
        [str(executable), "--help"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=True,
        timeout=10,
    )

    assert "usage: repotrace" in result.stdout
    assert "change impact in Python repositories" in result.stdout
    assert result.stderr == ""
