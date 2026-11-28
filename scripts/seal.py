"""Prospective inventory; execution requires committed, unchanged inputs."""

from pathlib import Path
import subprocess

from src.evidence import read, sha, write_new


ROOT = Path(__file__).resolve().parents[1]
NATIVE = [
    "sources/upstream/LICENSE",
    *[
        "sources/upstream/ur_rag/" + name
        for name in (
            "crc_math.py",
            "data.py",
            "offline.py",
            "rag_types.py",
            "online.py",
        )
    ],
]


def inventory(root):
    names = {
        "PROTOCOL.md",
        "SOURCE_COVERAGE.md",
        "requirements.lock",
        "scientific-files.json",
        *NATIVE,
    }
    for folder in ("src", "scripts", "tests"):
        names.update(
            str(path.relative_to(root)) for path in (root / folder).glob("*.py")
        )
    names.update(
        str(path.relative_to(root)) for path in (root / "inputs").glob("*.json")
    )
    return sorted(names)


def git(root, *arguments):
    return subprocess.check_output(
        ["git", *arguments], cwd=root, stderr=subprocess.PIPE
    )


def prepare(root=ROOT):
    root = Path(root)
    write_new(root / "scientific-files.json", inventory(root))


def seal(root=ROOT):
    root = Path(root)
    if (
        Path(git(root, "rev-parse", "--show-toplevel").decode().strip()).resolve()
        != root.resolve()
    ):
        raise ValueError("The scientific Git root differs")
    names = inventory(root)
    if read(root / "scientific-files.json") != names:
        raise ValueError("The scientific inventory changed")
    revision = git(root, "rev-parse", "HEAD").decode().strip()
    for name in names:
        if git(root, "show", revision + ":" + name) != (root / name).read_bytes():
            raise ValueError("An input is not committed: " + name)
    write_new(
        root / "freeze.json",
        {
            "schema": "risk-router/freeze-v1",
            "state": "prospective; zero census or calibration study calls",
            "input_commit": revision,
            "files": {name: sha(root / name) for name in names},
        },
    )


def verify(root):
    root = Path(root)
    frozen = read(root / "freeze.json")
    if (
        set(frozen) != {"schema", "state", "input_commit", "files"}
        or frozen["schema"] != "risk-router/freeze-v1"
        or frozen["state"] != "prospective; zero census or calibration study calls"
    ):
        raise ValueError("Unexpected scientific seal")
    names = inventory(root)
    if (
        read(root / "scientific-files.json") != names
        or sorted(frozen["files"]) != names
    ):
        raise ValueError("The complete inventory changed")
    if (
        Path(git(root, "rev-parse", "--show-toplevel").decode().strip()).resolve()
        != root.resolve()
    ):
        raise ValueError("Wrong scientific Git root")
    if git(root, "show", "HEAD:freeze.json") != (root / "freeze.json").read_bytes():
        raise ValueError("The current seal must be committed")
    for name, expected in frozen["files"].items():
        path = root / name
        if Path(name).is_absolute() or ".." in Path(name).parts or path.is_symlink():
            raise ValueError("Unsafe scientific path")
        if (
            sha(path) != expected
            or git(root, "show", frozen["input_commit"] + ":" + name)
            != path.read_bytes()
        ):
            raise ValueError("Changed frozen file: " + name)
    return sha(root / "freeze.json")


if __name__ == "__main__":
    raise SystemExit(
        "Use prepare/seal only after the parent pre-score review; this module has no automatic seal action."
    )
