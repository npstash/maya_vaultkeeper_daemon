"""Tests of the apt package: packaging/build-deb.sh builds it into a temporary folder in .local_assets/."""
from __future__ import annotations

import io
import re
import subprocess
import tarfile
import textwrap
from pathlib import Path

import pytest

from vaultkeeper_daemon.config import ConfigError, parse_config

PROJECT = Path(__file__).resolve().parent.parent
PACKAGE = "maya-creds-vaultkeeper-daemon"
OPT = f"opt/{PACKAGE}"
ACCOUNT = "- <a GitHub account whose signed images can call the daemon>"
EXECUTABLES = {f"usr/bin/{PACKAGE}"}
FILES = {
    f"{OPT}/requirements.txt",
    f"{OPT}/trusted_root.json",
    f"{OPT}/src/main.py",
    *(f"{OPT}/src/vaultkeeper_daemon/{path.name}" for path in (PROJECT / "src" / "vaultkeeper_daemon").glob("*.py")),
    f"usr/lib/systemd/system/{PACKAGE}.service",
    f"usr/lib/systemd/system/{PACKAGE}.socket",
    f"usr/share/doc/{PACKAGE}/copyright",
    f"usr/share/{PACKAGE}/npstash.sources",
    *EXECUTABLES,
}


def _version() -> str:
    return (PROJECT / "packaging" / "VERSION").read_text(encoding="utf-8").strip()


@pytest.fixture(scope="module")
def deb(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Build the package once for the tests of this module."""
    out = tmp_path_factory.mktemp("dist")
    subprocess.run(["bash", str(PROJECT / "packaging" / "build-deb.sh"), str(out)], check=True,
                   capture_output=True, text=True)
    return out / f"{PACKAGE}_{_version()}_all.deb"


def _members(deb: Path) -> dict[str, tarfile.TarInfo]:
    data = subprocess.run(["dpkg-deb", "--fsys-tarfile", str(deb)], check=True, capture_output=True).stdout
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        return {member.name.removeprefix("./").rstrip("/"): member for member in archive.getmembers()}


def _read(deb: Path, name: str) -> str:
    data = subprocess.run(["dpkg-deb", "--fsys-tarfile", str(deb)], check=True, capture_output=True).stdout
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        file = archive.extractfile(f"./{name}")
        if file is None:
            raise FileNotFoundError(name)
        return file.read().decode("utf-8")


def _field(deb: Path, name: str) -> str:
    return subprocess.run(["dpkg-deb", "--field", str(deb), name], check=True, capture_output=True,
                          text=True).stdout.strip()


def test_control_fields(deb: Path) -> None:
    """The name of the file and the fields of DEBIAN/control."""
    assert deb.is_file()
    assert _field(deb, "Package") == PACKAGE
    assert _field(deb, "Version") == _version()
    assert _field(deb, "Architecture") == "all"
    assert _field(deb, "Maintainer") == "npstash <45963326+npstash@users.noreply.github.com>"
    assert [item.strip() for item in _field(deb, "Depends").split(",")] == [
        "python3 (>= 3.12)", "python3 (<< 3.15)", "python3-venv", "maya-creds (>= 0.0.6)", "systemd"]
    assert _field(deb, "Recommends") == "libtss2-rc0t64"
    assert int(_field(deb, "Installed-Size")) > 0


def test_files_modes_and_owners(deb: Path) -> None:
    """Exactly the expected files. Each entry belongs to root, and no group or other user can write it."""
    members = _members(deb)
    files = {name for name, member in members.items() if member.isfile()}
    assert files == FILES
    assert not [name for name, member in members.items() if not (member.isfile() or member.isdir())]
    for name, member in members.items():
        assert (member.uid, member.gid, member.uname, member.gname) == (0, 0, "root", "root"), name
        expected = 0o755 if member.isdir() or name in EXECUTABLES else 0o644
        assert member.mode & 0o7777 == expected, name


def test_shipped_files_are_the_files_of_the_project(deb: Path) -> None:
    """The requirements, the units and the code are the files of the project, unchanged."""
    pairs = {f"{OPT}/requirements.txt": PROJECT / "requirements.txt",
             f"{OPT}/src/main.py": PROJECT / "src" / "main.py",
             f"usr/lib/systemd/system/{PACKAGE}.service": PROJECT / "systemd" / f"{PACKAGE}.service",
             f"usr/lib/systemd/system/{PACKAGE}.socket": PROJECT / "systemd" / f"{PACKAGE}.socket"}
    for name, source in pairs.items():
        assert _read(deb, name) == source.read_text(encoding="utf-8"), name


def test_wrapper_starts_the_admin_command_with_the_python_of_the_package(deb: Path) -> None:
    """The admin command runs src/main.py admin with the Python of the virtual environment and each argument."""
    text = _read(deb, f"usr/bin/{PACKAGE}")
    lines = [line for line in text.splitlines() if line and not line.startswith("#")]
    assert text.startswith("#!/bin/sh\n")
    assert lines == [f'exec /opt/{PACKAGE}/.venv/bin/python -B /opt/{PACKAGE}/src/main.py admin "$@"']


def test_maintainer_scripts(deb: Path, tmp_path: Path) -> None:
    """The control archive has the three maintainer scripts, mode 0755, with a valid sh syntax."""
    subprocess.run(["dpkg-deb", "--control", str(deb), str(tmp_path)], check=True)
    for name in ("postinst", "prerm", "postrm"):
        script = tmp_path / name
        assert script.stat().st_mode & 0o7777 == 0o755, name
        assert script.read_text(encoding="utf-8").startswith("#!/bin/sh\n"), name
        subprocess.run(["sh", "-n", str(script)], check=True)
    postinst = (tmp_path / "postinst").read_text(encoding="utf-8")
    assert "pip install --no-input --disable-pip-version-check" in postinst
    assert "[ -d /run/systemd/system ]" in postinst
    install = 'install -D -m 0644 "/usr/share/$package/npstash.sources" /etc/apt/sources.list.d/npstash.sources'
    assert postinst.index("pip install") < postinst.index(install) < postinst.index('if [ ! -f "$config" ]')
    purge = (tmp_path / "postrm").read_text(encoding="utf-8").split("\npurge)\n")[1]
    assert "if ! ls /usr/share/*/npstash.sources >/dev/null 2>&1; then" in purge
    assert "rm -f /etc/apt/sources.list.d/npstash.sources" in purge


def test_postinst_shows_the_required_keys(deb: Path, tmp_path: Path) -> None:
    """Without a configuration, the postinst shows a configuration with each required key and no other document."""
    subprocess.run(args=["dpkg-deb", "--control", str(deb), str(tmp_path)], check=True)
    postinst = (tmp_path / "postinst").read_text(encoding="utf-8")
    steps = postinst[postinst.index("Do these steps:"):postinst.index("2. Run:")]
    assert "1. Write $config with these required keys:" in steps
    assert "http" not in steps and "section" not in steps
    values = {"recipient": "daemon", "path": "/run/keeper/daemon.sock", "deploy_root": "/srv/deploy", "name": "vault-a"}
    shown = textwrap.dedent(text="\n".join(steps.splitlines()[2:])).splitlines()

    def with_a_value(match: re.Match[str]) -> str:
        return f"{match[1]}: {values[match[1]]}"

    lines = [re.sub(pattern=r"(\w+): <.+>$", repl=with_a_value, string=line).replace(ACCOUNT, "- example")
             for line in shown]
    with_value = [number for number, line in enumerate(shown) if line != lines[number]]
    assert len(with_value) == 6
    parse_config(text="\n".join(lines))                     # the shown keys are a complete configuration
    for number in with_value:                           # and the configuration needs each of them
        with pytest.raises(ConfigError):
            parse_config(text="\n".join(lines[:number] + lines[number + 1:]))
