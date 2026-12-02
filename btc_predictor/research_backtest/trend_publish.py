"""RBT-102 ``IMPLEMENT_TREND_CORE_V1``: the EPIC Y V2 publisher (owner ruling on RBT-101's review, F3).

RBT-007A's ``diagnosis.publish`` cannot be reused as it is: its public directory
(``research_backtest_v1``) and its index name are fixed. This module is its
parameterized successor, by destination: the public directory (under
``backtest_evidence/``, ``research_backtest_v2`` by default), the private
directory, and each output's name. ``diagnosis.py`` is not edited, and nothing
goes through ``runner._write_fresh``.

It carries over every publication safety rule that RBT-007A's code review
passed, with RBT-006's reviewed freeze-writer primitives (``preregistration``'s
``_status``, ``_link``, ``_is_own``, ``_roll_back`` and ``_identity``), reused
by import:

- **the destination checks (review F2, F7; re-review RR1):** the private
  directory lies outside the public repository, checked on its path and again
  on the very directory opened, as the kernel names it; the public directory is
  opened from the filesystem root one real directory at a time; nothing exists
  at any destination or its ``.partial`` name, a dangling link included;
- **no partial file (RR1):** each file is written unnamed and linked to its
  name; a link never replaces or follows anything;
- **all or nothing, with rollback (RR3):** on any refusal or error, every file
  placed that is still this publication's own is removed, in both directories;
- **both directories still in place (CR1),** checked before the first write
  and after the last file's check;
- **a failed close after a complete publication is raised** with every file in
  place (CR2, RBT-006's N7);
- **emptying on refusal (CR3, CR4, CR7):** every file written is emptied
  through its descriptor, tried up to three times, and a file not verified
  empty is named;
- **registration before writing (CR5):** each file is held and registered
  before its first byte;
- **identity before the first byte (CR6):** its device and inode are read
  before its first byte, or nothing is written.

The residuals the owner accepted for RBT-006 and RBT-007A remain: a writer that
swaps a name between its check and its removal, a change after the last check,
a reader during the publication, and a file the operating system will not
empty.
"""

from __future__ import annotations

import errno
import os
import re
from collections.abc import Mapping, Sequence
from contextlib import ExitStack
from pathlib import Path

from btc_predictor.research_backtest import preregistration as prereg

PUBLIC_ROOT = Path("backtest_evidence")
PUBLIC_DIRECTORY = PUBLIC_ROOT / "research_backtest_v2"  # policy V8 §13
FORBIDDEN_PUBLIC_ROOTS = ("data", "research_artifacts")  # policy V7 §10, kept by V8 §13
EMPTYING_ATTEMPTS = 3  # code re-review CR4: per file, before it is named as still holding its bytes
_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,199}")


class PublicationRefused(ValueError):
    """Publication refuses; nothing of this publication is left at any requested name."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(f"{code}: {message}")
        self.code = code


def _refused(message: str) -> PublicationRefused:
    return PublicationRefused("OUTPUT_REFUSED", message)


def public_directory_path(public_directory: Path) -> Path:
    """The public directory, relative to the repository: below ``backtest_evidence/``, never ``data/`` or
    ``research_artifacts/`` (policy V8 §13), with no ``..`` and no absolute part."""

    relative = Path(public_directory)
    parts = relative.parts
    if relative.is_absolute() or not parts or ".." in parts or "." in parts or parts[0] != PUBLIC_ROOT.name or len(parts) < 2:
        raise _refused("the public directory lies below backtest_evidence/, given relative to the repository")
    if any(part in FORBIDDEN_PUBLIC_ROOTS for part in parts) or any(not _NAME.fullmatch(part) for part in parts):
        raise _refused("the public directory is plain directory names below backtest_evidence/")
    return relative


def output_names(files: Mapping[str, bytes], what: str) -> list[str]:
    """Each output's name: one plain file name, never a path, a hidden name or a partial name."""

    names = sorted(files)
    for name in names:
        if not isinstance(name, str) or not _NAME.fullmatch(name) or name.endswith(".partial"):
            raise _refused(f"{what} names plain files: {name!r} is not one")
        if not isinstance(files[name], bytes):
            raise _refused(f"{what} {name} is not bytes")
    return names


def private_output_directory(out: Path, repository: Path) -> Path:
    """The private directory, resolved: never the public repository, inside it or holding it (review F2)."""

    directory, public = Path(out).expanduser().resolve(), Path(repository).resolve()
    if directory == public or public in directory.parents or directory in public.parents:
        raise _refused("the private output directory must lie outside the public repository")
    return directory


def _open_public_directory(repository: Path, relative: Path) -> int:
    """The public directory, opened from the filesystem root one real directory at a time, as RBT-006's freeze
    opens its artifact directory (re-review N5): no part, the repository's own included, is followed through a
    link."""

    if not repository.is_absolute() or ".." in repository.parts:
        raise _refused("the public repository's path is not absolute and normal")
    repository_parts = len(repository.parts) - 1
    descriptor = os.open(repository.anchor, os.O_RDONLY | os.O_DIRECTORY)
    try:
        for index, part in enumerate((*repository.parts[1:], *relative.parts)):
            try:
                child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=descriptor)
            except OSError:
                if index < repository_parts:
                    raise _refused("the public repository is not reached through real directories alone") from None
                where = Path(*relative.parts[: index - repository_parts + 1])
                raise _refused(f"{where} is not a real directory") from None
            parent, descriptor = descriptor, child
            os.close(parent)
    except BaseException:
        os.close(descriptor)
        raise
    return descriptor


def _require_fresh(directory: int, names: Sequence[str]) -> None:
    """Nothing at any destination in the open ``directory``: no file, no link (a dangling one included) and no
    left partial file, each looked at without following it (review F7, re-review RR1)."""

    for name in names:
        for entry in (name, f"{name}.partial"):
            if prereg._status(directory, entry) is not None:
                raise _refused(f"nothing published: {entry} already exists, as a file or a link")


def _open_private_directory(private: Path, repository: Path) -> int:
    """The private directory, made if absent and opened without following a link at its name (re-review RR1);
    the repository check is made again on the very directory opened, as the kernel names it."""

    private_output_directory(private, repository)
    private.mkdir(parents=True, exist_ok=True)
    try:
        descriptor = os.open(private, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    except OSError:
        raise _refused(f"{private} is not a real directory") from None
    try:
        private_output_directory(Path(os.readlink(f"/proc/self/fd/{descriptor}")), repository)
    except BaseException:
        os.close(descriptor)
        raise
    return descriptor


def _require_in_place(public: int, directory: int, *, private: Path, repository: Path, relative: Path) -> None:
    """Both directories held are still where publication was asked to write (code re-review CR1)."""

    again = _open_public_directory(repository, relative)
    try:
        moved = prereg._identity(os.fstat(again)) != prereg._identity(os.fstat(public))
    finally:
        os.close(again)
    if moved:
        raise _refused("nothing published: the public directory moved during the publication")
    try:
        requested = prereg._identity(os.stat(private, follow_symlinks=False))
    except OSError:
        requested = None
    if requested != prereg._identity(os.fstat(directory)):
        raise _refused("nothing published: the private output directory moved during the publication")
    private_output_directory(Path(os.readlink(f"/proc/self/fd/{directory}")), repository)


def _open_unnamed(directory: int) -> int:
    """A new unnamed file in the open ``directory``, opened as RBT-006's freeze writer opens it (code re-review CR5)."""

    try:
        return os.open(".", os.O_TMPFILE | os.O_RDWR, 0o644, dir_fd=directory)
    except OSError as error:
        if error.errno in (errno.EOPNOTSUPP, errno.EISDIR):
            raise _refused("nothing published: the filesystem has no unnamed temporary files") from None
        raise


def _write_all(descriptor: int, data: bytes) -> None:
    view = memoryview(data)
    while view:
        view = view[os.write(descriptor, view) :]


def _identity_before_writing(descriptor: int, name: str) -> tuple[int, int]:
    """The device and inode of a file just opened, read before its first byte (code re-review CR6)."""

    try:
        return prereg._identity(os.fstat(descriptor))
    except OSError as error:
        raise _refused(f"nothing published: the device and inode of {name} could not be read: {error}") from None


def _empty(files: Sequence[tuple[str, int, tuple[int, int]]]) -> None:
    """Empty every file this publication wrote, through its descriptor (code re-review CR3, CR4, CR6, CR7)."""

    errors: list[BaseException] = []
    kept: list[str] = []
    for name, descriptor, (device, inode) in files:
        for _attempt in range(EMPTYING_ATTEMPTS):
            try:
                os.ftruncate(descriptor, 0)
                break
            except BaseException as error:  # tried again, and the rest still emptied; the error is raised after
                errors.append(error)
        else:
            try:
                holding = os.fstat(descriptor).st_size != 0
            except BaseException as error:
                errors.append(error)
                kept.append(f"{name} may still hold its bytes: device {device}, inode {inode}")
            else:
                if holding:
                    kept.append(f"{name} still holds its bytes: device {device}, inode {inode}")
    if errors:
        for note in kept:
            errors[0].add_note(note)
        for other in errors[1:]:
            errors[0].add_note(f"emptying also failed: {other!r}")
        raise errors[0]


def publish(
    private_files: Mapping[str, bytes],
    public_files: Mapping[str, bytes],
    *,
    private: Path,
    repository: Path,
    public_directory: Path = PUBLIC_DIRECTORY,
) -> None:
    """Write the private files, then the public files, all or nothing (see the module docstring).

    The private files go to ``private``, outside the public repository; the public files, value-free indexes
    only, go to ``public_directory`` in ``repository``, which must already exist as real directories. Either
    mapping may be empty. Every destination is checked through the very directory written into before anything is
    written; each file is held, registered and identified before its first byte, written unnamed and linked to
    its name. Success needs every name to be still this publication's file with its bytes and no other link, and
    both directories to be still where they were asked for; on any refusal or error until then every file placed
    that is still its own is removed, and every file written is emptied. A failed close after a complete
    publication is raised with every file at its requested name.
    """

    relative = public_directory_path(public_directory)
    private_names = output_names(private_files, "a private file")
    public_names = output_names(public_files, "a public file")
    if not private_names and not public_names:
        raise _refused("nothing to publish")
    try:
        with ExitStack() as held:  # every descriptor is closed, after any rollback; a failed close is raised after
            public = _open_public_directory(repository, relative)
            held.callback(os.close, public)
            _require_fresh(public, public_names)
            directory = _open_private_directory(private, repository)
            held.callback(os.close, directory)
            _require_fresh(directory, private_names)
            contents = {directory: dict(private_files), public: dict(public_files)}
            placed: list[tuple[int, str, int, tuple[int, int]]] = []
            try:
                _require_in_place(public, directory, private=private, repository=repository, relative=relative)
                order = [(directory, name) for name in private_names] + [(public, name) for name in public_names]
                for where, name in order:
                    descriptor = _open_unnamed(where)
                    held.callback(os.close, descriptor)
                    identity = _identity_before_writing(descriptor, name)  # CR6: unreadable, nothing is written
                    placed.append((where, name, descriptor, identity))  # CR5: before its first byte
                    _write_all(descriptor, contents[where][name])
                    prereg._link(where, descriptor, name)
                for where, name, descriptor, _ in placed:
                    if not prereg._is_own(where, name, descriptor, contents[where][name]):
                        raise _refused(f"nothing published: {name} changed during the publication")
                    if os.fstat(descriptor).st_nlink != 1:
                        raise _refused(f"nothing published: {name} was linked elsewhere during the publication")
                _require_in_place(public, directory, private=private, repository=repository, relative=relative)
            except BaseException:
                try:
                    try:
                        prereg._roll_back(
                            public, [(name, descriptor) for where, name, descriptor, _ in placed if where == public], contents[public]
                        )
                    finally:  # the private files are removed even past a failed public rollback
                        prereg._roll_back(
                            directory,
                            [(name, descriptor) for where, name, descriptor, _ in placed if where == directory],
                            contents[directory],
                        )
                finally:  # after the rollback, which tells its own files by their bytes; even past a failed one
                    _empty([(name, descriptor, identity) for _, name, descriptor, identity in placed])
                raise
    except prereg.PreregistrationRefused as refusal:
        raise _refused(f"nothing published: {refusal}") from None
