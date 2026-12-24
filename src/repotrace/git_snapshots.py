"""Read immutable Git commit trees and raw blobs with bounded subprocesses."""

import os
import re
import subprocess
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryFile
from threading import Thread
from time import monotonic

METADATA_LIMIT = 24 * 1024 * 1024
COMMAND_TIMEOUT = 30
OBJECT_ID = re.compile(rb"(?:[0-9a-f]{40}|[0-9a-f]{64})")


class GitSnapshotError(ValueError):
    """Git could not read the requested commit snapshot."""


@dataclass(frozen=True)
class TreeBlob:
    mode: bytes
    oid: bytes
    size: int

    @property
    def regular(self) -> bool:
        return self.mode in {b"100644", b"100755"}


@dataclass(frozen=True)
class ChangedPath:
    path: str
    status: str


class GitSnapshots:
    def __init__(self, repository: str | Path) -> None:
        self.repository = Path(repository).absolute()
        self.environment = {key: value for key, value in os.environ.items()
                            if not key.upper().startswith("GIT_")}
        self.environment.update({
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_OPTIONAL_LOCKS": "0",
            "GIT_NO_REPLACE_OBJECTS": "1",
            "GIT_NO_LAZY_FETCH": "1",
            "GIT_TERMINAL_PROMPT": "0",
        })

    def _run(self, *args: str, limit: int = METADATA_LIMIT, request: bytes = b"") -> bytes:
        command = ["git", "--no-pager", "-c", "core.fsmonitor=false",
                   "-C", str(self.repository), *args]
        blocks: list[bytes] = []
        errors: list[OSError] = []

        with TemporaryFile() as input_file:
            input_file.write(request)
            input_file.seek(0)
            try:
                process = subprocess.Popen(
                    command, stdin=input_file, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                    env=self.environment,
                )
            except OSError as error:
                raise GitSnapshotError("Could not start Git") from error

            with process:
                pipe = process.stdout
                assert pipe is not None

                def read_output() -> None:
                    try:
                        blocks.append(pipe.read(limit + 1))
                    except OSError as error:
                        errors.append(error)

                deadline = monotonic() + COMMAND_TIMEOUT
                reader = Thread(target=read_output, daemon=True)
                reader.start()
                try:
                    reader.join(COMMAND_TIMEOUT)
                    if reader.is_alive():
                        raise GitSnapshotError(f"Git {args[0]} timed out")
                    if errors:
                        raise GitSnapshotError(f"Could not read Git {args[0]} output") from errors[0]
                    (output,) = blocks
                    if len(output) > limit:
                        raise GitSnapshotError(f"Git {args[0]} exceeded the output limit")
                    if process.wait(timeout=max(0, deadline - monotonic())):
                        raise GitSnapshotError(f"Git {args[0]} failed")
                except subprocess.TimeoutExpired as error:
                    raise GitSnapshotError(f"Git {args[0]} timed out") from error
                finally:
                    if process.poll() is None:
                        process.kill()
                    reader.join()
        return output

    def commit(self, revision: str) -> str:
        output = self._run("rev-parse", "--verify", "--end-of-options", f"{revision}^{{commit}}", limit=128)
        oid = output.strip()
        if not OBJECT_ID.fullmatch(oid):
            raise GitSnapshotError("Git returned an invalid commit ID")
        return oid.decode("ascii")

    def tree(self, commit: str) -> dict[str, TreeBlob]:
        entries = self._run("ls-tree", "-r", "-l", "-z", "--full-tree", commit, "--")
        result = {}
        for entry in entries.split(b"\0")[:-1]:
            metadata, path = entry.split(b"\t", 1)
            mode, _kind, oid, size = metadata.split()
            result[path.decode("utf-8", "surrogateescape")] = TreeBlob(
                mode, oid, int(size) if size != b"-" else 0,
            )
        return result

    def changes(self, base: str, head: str) -> tuple[ChangedPath, ...]:
        output = self._run(
            "diff-tree", "-r", "--no-commit-id", "--name-status", "-z", "--no-renames",
            "--no-ext-diff", "--no-textconv", "--ignore-submodules=all", "--no-relative",
            base, head, "--",
        )
        fields = iter(output.split(b"\0")[:-1])
        return tuple(sorted((
            ChangedPath(path.decode("utf-8", "surrogateescape"), status.decode("ascii"))
            for status, path in zip(fields, fields, strict=True)
        ), key=lambda change: change.path))

    def blobs(self, entries: list[TreeBlob]) -> dict[bytes, bytes]:
        sizes = {entry.oid: entry.size for entry in entries}
        if not sizes:
            return {}
        output = self._run("cat-file", "--batch", request=b"\n".join(sizes) + b"\n",
                           limit=sum(sizes.values()) + 128 * len(sizes))
        stream = BytesIO(output)
        result = {}
        for oid, size in sizes.items():
            if stream.readline().split() != [oid, b"blob", str(size).encode("ascii")]:
                raise GitSnapshotError("Git returned unexpected blob metadata")
            data = stream.read(size)
            if len(data) != size or stream.read(1) != b"\n":
                raise GitSnapshotError("Git returned an incomplete blob")
            result[oid] = data
        if stream.read(1):
            raise GitSnapshotError("Git returned unexpected blob data")
        return result
