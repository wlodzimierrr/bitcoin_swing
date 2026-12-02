"""RBT-102: the EPIC Y V2 publisher (owner ruling on RBT-101's review, F3).

Every publication safety rule RBT-007A's code review passed (RR1, RR3, CR1-CR7)
is carried over with its regression test, ported from
``test_research_backtest_diagnosis.py``; the publisher is parameterized by
destination. Every test uses throwaway directories only.
"""

from __future__ import annotations

import ast
import errno
import hashlib
import os
import re
from pathlib import Path

import pytest

from btc_predictor.research_backtest import preregistration as prereg
from btc_predictor.research_backtest import trend_publish as tp

REPOSITORY = Path(__file__).resolve().parents[2]
FIRST, SECOND, INDEX = "swing_result_a.json", "swing_result_b.json", "swing_plan_index.json"


def publication_world(tmp_path):
    """A synthetic public repository with its V2 directory and a public ``data/``, and what would be published."""

    repository = tmp_path / "public"
    (repository / tp.PUBLIC_DIRECTORY).mkdir(parents=True)
    (repository / "data").mkdir()
    files = {FIRST: b'{"private": 1}\n', SECOND: b"# private\n"}
    return repository, files, b'{"index": 1}\n'


def publish(files, index, *, private, repository):
    tp.publish(files, {INDEX: index}, private=private, repository=repository)


def written(root):
    return sorted(path.relative_to(root).as_posix() for path in root.rglob("*") if path.name.startswith("swing_"))


def public_index(repository):
    return repository / tp.PUBLIC_DIRECTORY / INDEX


# --- the parameterized destination ------------------------------------------------------------------------------


def test_a_publication_writes_the_private_files_and_the_public_index_once(tmp_path):
    repository, files, index = publication_world(tmp_path)
    publish(files, index, private=tmp_path / "private", repository=repository)
    assert {path.name: path.read_bytes() for path in (tmp_path / "private").iterdir()} == files
    assert public_index(repository).read_bytes() == index
    with pytest.raises(tp.PublicationRefused, match="OUTPUT_REFUSED: nothing published: swing_plan_index.json already exists"):
        publish(files, index, private=tmp_path / "other", repository=repository)
    assert not (tmp_path / "other").exists()  # the public check comes before the private directory is made


def test_the_public_directory_is_a_parameter_below_backtest_evidence(tmp_path):
    repository, files, index = publication_world(tmp_path)
    nested = Path("backtest_evidence") / "research_backtest_v2" / "plans"
    (repository / nested).mkdir()
    tp.publish(files, {INDEX: index}, private=tmp_path / "private", repository=repository, public_directory=nested)
    assert (repository / nested / INDEX).read_bytes() == index and not public_index(repository).exists()
    bad = [Path("data/x"), Path("backtest_evidence"), Path("backtest_evidence/data"), Path("backtest_evidence/research_artifacts/x"),
           Path("backtest_evidence/../data"), Path("/tmp/backtest_evidence/x"), Path("research_artifacts/x"), Path("backtest_evidence/x y")]
    for directory in bad:
        with pytest.raises(tp.PublicationRefused, match="OUTPUT_REFUSED: the public directory"):
            tp.publish(files, {INDEX: index}, private=tmp_path / "never", repository=repository, public_directory=directory)
    assert not (tmp_path / "never").exists()


def test_a_missing_or_linked_public_directory_refuses_before_any_private_write(tmp_path):
    repository, files, index = publication_world(tmp_path)
    (repository / tp.PUBLIC_DIRECTORY).rmdir()
    with pytest.raises(tp.PublicationRefused, match="research_backtest_v2 is not a real directory"):
        publish(files, index, private=tmp_path / "private", repository=repository)
    (tmp_path / "elsewhere").mkdir()
    (repository / tp.PUBLIC_DIRECTORY).symlink_to(tmp_path / "elsewhere", target_is_directory=True)
    with pytest.raises(tp.PublicationRefused, match="research_backtest_v2 is not a real directory"):
        publish(files, index, private=tmp_path / "private", repository=repository)
    assert not (tmp_path / "private").exists() and written(tmp_path) == []


def test_each_output_is_a_plain_file_name_with_bytes(tmp_path):
    repository, files, index = publication_world(tmp_path)
    for name in ("a/b.json", ".hidden", "x.partial", "", "..", "-x"):
        with pytest.raises(tp.PublicationRefused, match="names plain files"):
            tp.publish({name: b"x"}, {}, private=tmp_path / "private", repository=repository)
    with pytest.raises(tp.PublicationRefused, match="is not bytes"):
        tp.publish({FIRST: "text"}, {}, private=tmp_path / "private", repository=repository)
    with pytest.raises(tp.PublicationRefused, match="nothing to publish"):
        tp.publish({}, {}, private=tmp_path / "private", repository=repository)
    tp.publish({FIRST: b"planned"}, {}, private=tmp_path / "private", repository=repository)  # a private-only publication
    assert written(tmp_path) == [f"private/{FIRST}"]


# --- review F2 and re-review RR1: the destinations --------------------------------------------------------------


def test_the_private_output_must_lie_outside_the_public_repository(tmp_path, monkeypatch):
    repository, files, index = publication_world(tmp_path)
    link = tmp_path / "link"
    link.symlink_to(repository / "data", target_is_directory=True)
    for private in (repository / "data" / "private", link, link / "x", repository, repository / tp.PUBLIC_DIRECTORY, tmp_path):
        with pytest.raises(tp.PublicationRefused, match="OUTPUT_REFUSED: the private output directory must lie outside"):
            publish(files, index, private=private, repository=repository)
    assert written(tmp_path) == [] and sorted((repository / "data").iterdir()) == []
    # a path swapped once its own check passed: the directory opened is checked again, as the kernel names it
    (tmp_path / "mid").mkdir()
    (repository / "data" / "out").mkdir()
    real_check, checked = tp.private_output_directory, []

    def swapped_after_its_check(out, public):
        checked.append(Path(out))
        result = real_check(out, public)
        if len(checked) == 1:
            (tmp_path / "mid").rmdir()
            (tmp_path / "mid").symlink_to(repository / "data", target_is_directory=True)
        return result

    monkeypatch.setattr(tp, "private_output_directory", swapped_after_its_check)
    with pytest.raises(tp.PublicationRefused, match="OUTPUT_REFUSED: the private output directory must lie outside"):
        publish(files, index, private=tmp_path / "mid" / "out", repository=repository)
    assert checked == [tmp_path / "mid" / "out", (repository / "data" / "out").resolve()]
    assert written(tmp_path) == [] and not public_index(repository).exists()


def test_a_left_partial_file_or_link_refuses_publication(tmp_path):
    repository, files, index = publication_world(tmp_path)
    leaked = repository / "data" / "leaked.json"
    for name in (*sorted(files), INDEX):
        for kind in ("link", "dangling", "file"):
            private = tmp_path / f"private-{kind}-{name}"
            private.mkdir()
            partial = (repository / tp.PUBLIC_DIRECTORY if name == INDEX else private) / f"{name}.partial"
            if kind == "file":
                partial.write_bytes(b"left by an earlier write\n")
            else:
                partial.symlink_to(leaked if kind == "link" else tmp_path / "nowhere" / "x")
            with pytest.raises(tp.PublicationRefused, match=f"OUTPUT_REFUSED: nothing published: {re.escape(name)}.partial already exists"):
                publish(files, index, private=private, repository=repository)
            assert not leaked.exists() and not leaked.is_symlink()
            assert written(tmp_path) == [partial.relative_to(tmp_path).as_posix()], (name, kind)
            partial.unlink()
    assert sorted((repository / "data").iterdir()) == []


def test_publication_never_writes_through_a_link_placed_after_the_check(tmp_path, monkeypatch):
    repository, files, index = publication_world(tmp_path)
    leaked = repository / "data" / "leaked.json"
    private = tmp_path / "private"
    real_open = tp._open_unnamed

    def link_appears(directory):
        if not (private / FIRST).is_symlink():
            (private / FIRST).symlink_to(leaked)
        return real_open(directory)

    monkeypatch.setattr(tp, "_open_unnamed", link_appears)
    with pytest.raises(tp.PublicationRefused, match=f"OUTPUT_REFUSED: nothing published: .*{re.escape(FIRST)} is a symbolic link"):
        publish(files, index, private=private, repository=repository)
    assert not leaked.exists() and sorted((repository / "data").iterdir()) == []
    assert not public_index(repository).exists()


# --- re-review RR3: all or nothing ------------------------------------------------------------------------------


def test_a_refusal_after_the_check_leaves_nothing_published(tmp_path, monkeypatch):
    repository, files, index = publication_world(tmp_path)
    private = tmp_path / "private"
    real_link = prereg._link

    def index_taken_first(directory, descriptor, name):
        if name == INDEX:  # both private files are linked by now
            assert sorted(path.name for path in private.iterdir()) == sorted(files)
            public_index(repository).write_bytes(b"another writer's index\n")
        return real_link(directory, descriptor, name)

    monkeypatch.setattr(prereg, "_link", index_taken_first)
    with pytest.raises(tp.PublicationRefused, match=f"OUTPUT_REFUSED: nothing published: .*{re.escape(INDEX)} exists"):
        publish(files, index, private=private, repository=repository)
    assert list(private.iterdir()) == [] and public_index(repository).read_bytes() == b"another writer's index\n"


def test_a_file_changed_during_publication_is_kept_and_every_own_file_removed(tmp_path, monkeypatch):
    repository, files, index = publication_world(tmp_path)
    private = tmp_path / "private"
    real_link = prereg._link

    def first_replaced(directory, descriptor, name):
        result = real_link(directory, descriptor, name)
        if name == INDEX:
            (private / FIRST).unlink()
            (private / FIRST).write_bytes(b"another writer's file\n")
        return result

    monkeypatch.setattr(prereg, "_link", first_replaced)
    with pytest.raises(tp.PublicationRefused, match=f"OUTPUT_REFUSED: nothing published: {re.escape(FIRST)} changed during the publication"):
        publish(files, index, private=private, repository=repository)
    assert sorted(path.name for path in private.iterdir()) == [FIRST] and not public_index(repository).exists()
    assert (private / FIRST).read_bytes() == b"another writer's file\n"


def test_an_error_during_publication_removes_every_file_placed(tmp_path, monkeypatch):
    repository, files, index = publication_world(tmp_path)
    private = tmp_path / "private"
    real_write = tp._write_all

    def full_disk_at_the_index(descriptor, data):
        if data == index:
            raise OSError(28, "No space left on device")
        return real_write(descriptor, data)

    monkeypatch.setattr(tp, "_write_all", full_disk_at_the_index)
    with pytest.raises(OSError, match="No space left"):
        publish(files, index, private=private, repository=repository)
    assert list(private.iterdir()) == [] and not public_index(repository).exists()
    monkeypatch.setattr(tp, "_write_all", real_write)
    real_link = prereg._link

    def interrupted_once_linked(directory, descriptor, name):
        real_link(directory, descriptor, name)
        if name == INDEX:
            raise KeyboardInterrupt

    monkeypatch.setattr(prereg, "_link", interrupted_once_linked)
    with pytest.raises(KeyboardInterrupt):
        publish(files, index, private=private, repository=repository)
    assert list(private.iterdir()) == [] and not public_index(repository).exists()
    monkeypatch.setattr(prereg, "_link", real_link)
    publish(files, index, private=private, repository=repository)  # nothing was left to refuse a later publication
    assert {path.name: path.read_bytes() for path in private.iterdir()} == files and public_index(repository).read_bytes() == index


# --- code re-review CR1, CR2 -------------------------------------------------------------------------------------


def test_a_directory_moved_once_opened_leaves_nothing_published(tmp_path, monkeypatch):
    def private_into_the_public_tree(root, repository, private):
        private.rename(repository / "data" / "moved")
        private.mkdir()

    def private_elsewhere(root, repository, private):
        private.rename(root / "elsewhere")
        private.mkdir()

    def private_for_a_link_to_where_it_went(root, repository, private):
        private.rename(root / "elsewhere")
        private.symlink_to(root / "elsewhere", target_is_directory=True)

    def private_parent_for_a_link_into_the_public_tree(root, repository, private):
        (root / "mid").rename(repository / "data" / "mid")
        (root / "mid").symlink_to(repository / "data" / "mid", target_is_directory=True)

    def public_directory_elsewhere(root, repository, private):
        (repository / tp.PUBLIC_DIRECTORY).rename(root / "moved-public")
        (repository / tp.PUBLIC_DIRECTORY).mkdir()

    moved_private = "OUTPUT_REFUSED: nothing published: the private output directory moved during the publication"
    outside = "OUTPUT_REFUSED: the private output directory must lie outside the public repository"
    moved_public = "OUTPUT_REFUSED: nothing published: the public directory moved during the publication"
    cases = [
        (private_into_the_public_tree, "opened", moved_private),
        (private_into_the_public_tree, "first link", moved_private),
        (private_into_the_public_tree, "last link", moved_private),
        (private_elsewhere, "last link", moved_private),
        (private_for_a_link_to_where_it_went, "last link", moved_private),
        (private_parent_for_a_link_into_the_public_tree, "opened", outside),
        (private_parent_for_a_link_into_the_public_tree, "last link", outside),
        (public_directory_elsewhere, "opened", moved_public),
        (public_directory_elsewhere, "last link", moved_public),
    ]
    real_require, real_open, real_link = tp._require_fresh, tp._open_unnamed, prereg._link
    for number, (move, when, message) in enumerate(cases):
        root = tmp_path / f"case-{number}"
        repository, files, index = publication_world(root)
        private, writes = root / "mid" / "out", []

        def require(directory, names, move=move, when=when, root=root, repository=repository, private=private):
            real_require(directory, names)
            if when == "opened" and names != [INDEX]:  # both directories opened and checked
                move(root, repository, private)

        def opened(directory, writes=writes):
            writes.append(directory)
            return real_open(directory)

        def link(directory, descriptor, name, move=move, when=when, root=root, repository=repository, private=private, files=files):
            real_link(directory, descriptor, name)
            if (when, name) in (("first link", sorted(files)[0]), ("last link", INDEX)):
                move(root, repository, private)

        with monkeypatch.context() as patched:
            patched.setattr(tp, "_require_fresh", require)
            patched.setattr(tp, "_open_unnamed", opened)
            patched.setattr(prereg, "_link", link)
            with pytest.raises(tp.PublicationRefused, match=re.escape(message)):
                publish(files, index, private=private, repository=repository)
        assert written(root) == [], (move.__name__, when)
        assert (writes == []) == (when == "opened"), (move.__name__, when)  # refused before the first write


def test_a_failed_close_after_a_complete_publication_is_raised_with_every_file_in_place(tmp_path, monkeypatch):
    repository, files, index = publication_world(tmp_path)
    private = tmp_path / "private"
    real_write, real_close, failing = tp._write_all, os.close, []

    def write(descriptor, data):
        real_write(descriptor, data)
        if data == index:
            failing.append(descriptor)

    def close(descriptor):
        real_close(descriptor)  # the descriptor is released, then its close reports an error, as Linux does
        if failing and descriptor == failing[0]:
            failing.clear()
            raise OSError(errno.EIO, "Input/output error")

    before = set(os.listdir("/proc/self/fd"))
    monkeypatch.setattr(tp, "_write_all", write)
    monkeypatch.setattr(os, "close", close)
    with pytest.raises(OSError, match="Input/output error") as raised:
        publish(files, index, private=private, repository=repository)
    monkeypatch.undo()
    assert not isinstance(raised.value, tp.PublicationRefused) and failing == []
    assert set(os.listdir("/proc/self/fd")) == before
    assert {path.name: path.read_bytes() for path in private.iterdir()} == files and public_index(repository).read_bytes() == index


# --- code re-review CR3-CR7: emptying, registration and identity ------------------------------------------------


def test_a_file_moved_or_linked_elsewhere_keeps_no_bytes(tmp_path, monkeypatch):
    real_link = prereg._link
    names = [FIRST, SECOND, INDEX]
    cases = [(name, how, when) for name in names for how in ("renamed", "linked") for when in ("its own link", "the last link")]
    cases.append((FIRST, "renamed then interrupted", "the last link"))
    for number, (target, how, when) in enumerate(cases):
        root = tmp_path / f"case-{number}"
        repository, files, index = publication_world(root)
        private, elsewhere = root / "private", repository / "data" / target
        requested = (repository / tp.PUBLIC_DIRECTORY if target == INDEX else private) / target

        def link(directory, descriptor, name, target=target, how=how, when=when, requested=requested, elsewhere=elsewhere):
            real_link(directory, descriptor, name)
            if name == (target if when == "its own link" else INDEX):
                if how == "linked":
                    os.link(requested, elsewhere)
                else:
                    requested.rename(elsewhere)
                    if how == "renamed then interrupted":
                        raise KeyboardInterrupt

        with monkeypatch.context() as patched:
            patched.setattr(prereg, "_link", link)
            expected = {
                "renamed": (tp.PublicationRefused, f"OUTPUT_REFUSED: nothing published: {re.escape(target)} changed during the publication"),
                "linked": (tp.PublicationRefused, f"OUTPUT_REFUSED: nothing published: {re.escape(target)} was linked elsewhere during the publication"),
                "renamed then interrupted": (KeyboardInterrupt, None),
            }[how]
            with pytest.raises(expected[0], match=expected[1]):
                publish(files, index, private=private, repository=repository)
        assert written(root) == [f"public/data/{target}"], (target, how, when)
        assert elsewhere.read_bytes() == b"", (target, how, when)


def test_emptying_carries_on_past_an_error(tmp_path, monkeypatch):
    repository, files, index = publication_world(tmp_path)
    private, data = tmp_path / "private", repository / "data"
    real_link, real_truncate, emptied = prereg._link, os.ftruncate, []

    def both_moved(directory, descriptor, name):
        real_link(directory, descriptor, name)
        if name == INDEX:
            for name_ in sorted(files):
                (private / name_).rename(data / name_)

    def truncate(descriptor, length):
        emptied.append(descriptor)
        if len(emptied) == 1:
            raise OSError(errno.EIO, "Input/output error")
        real_truncate(descriptor, length)

    monkeypatch.setattr(prereg, "_link", both_moved)
    monkeypatch.setattr(os, "ftruncate", truncate)
    with pytest.raises(OSError, match="Input/output error"):
        publish(files, index, private=private, repository=repository)
    monkeypatch.undo()
    assert len(emptied) == 4 and emptied[0] == emptied[1] and not public_index(repository).exists()
    assert (data / FIRST).read_bytes() == b"" and (data / SECOND).read_bytes() == b""


def test_a_file_the_system_will_not_empty_is_tried_again_then_named(tmp_path, monkeypatch):
    real_link, real_truncate = prereg._link, os.ftruncate
    cases = ("the first file refuses every attempt", "every file refuses every attempt", "an interrupt at each file's first attempt")
    for number, case in enumerate(cases):
        root = tmp_path / f"case-{number}"
        repository, files, index = publication_world(root)
        private, data = root / "private", repository / "data"
        attempts: dict[int, int] = {}

        def both_moved(directory, descriptor, name, private=private, data=data, files=files):
            real_link(directory, descriptor, name)
            if name == INDEX:
                for name_ in sorted(files):
                    (private / name_).rename(data / name_)

        def truncate(descriptor, length, case=case, data=data, attempts=attempts):
            attempts[descriptor] = attempts.get(descriptor, 0) + 1
            if case == "an interrupt at each file's first attempt":
                if attempts[descriptor] == 1:
                    raise KeyboardInterrupt
            elif case == "every file refuses every attempt" or os.fstat(descriptor).st_ino == os.stat(data / FIRST).st_ino:
                raise OSError(errno.EIO, "Input/output error")
            real_truncate(descriptor, length)

        before = set(os.listdir("/proc/self/fd"))
        with monkeypatch.context() as patched:
            patched.setattr(prereg, "_link", both_moved)
            patched.setattr(os, "ftruncate", truncate)
            expected = (KeyboardInterrupt, None) if case.startswith("an interrupt") else (OSError, "Input/output error")
            with pytest.raises(expected[0], match=expected[1]) as raised:
                publish(files, index, private=private, repository=repository)
        assert set(os.listdir("/proc/self/fd")) == before, case
        assert written(root) == [f"public/data/{FIRST}", f"public/data/{SECOND}"], case
        named = [note for note in getattr(raised.value, "__notes__", []) if "still holds its bytes" in note]

        def holding(name, data=data):
            status = os.stat(data / name)
            return f"{name} still holds its bytes: device {status.st_dev}, inode {status.st_ino}"

        if case == "the first file refuses every attempt":
            assert sorted(attempts.values()) == [1, 1, 3] and named == [holding(FIRST)], case
            assert (data / FIRST).read_bytes() == files[FIRST] and (data / SECOND).read_bytes() == b"", case
        elif case == "every file refuses every attempt":
            assert sorted(attempts.values()) == [3, 3, 3], case
            assert named[:2] == [holding(FIRST), holding(SECOND)] and len(named) == 3, case
            assert named[2].startswith(f"{INDEX} still holds its bytes: device "), case
        else:
            assert sorted(attempts.values()) == [2, 2, 2] and named == [], case
            assert (data / FIRST).read_bytes() == b"" and (data / SECOND).read_bytes() == b"", case


def test_a_file_left_unemptied_is_named_by_the_identity_read_before_its_first_byte(tmp_path, monkeypatch):
    real_link, real_truncate, real_fstat = prereg._link, os.ftruncate, os.fstat
    for number, how_often in enumerate(("once", "every time")):
        root = tmp_path / f"case-{number}"
        repository, files, index = publication_world(root)
        private, data = root / "private", repository / "data"
        state = {"cleaning": False, "unread": 0}

        def both_moved(directory, descriptor, name, private=private, data=data, files=files):
            real_link(directory, descriptor, name)
            if name == INDEX:
                for name_ in sorted(files):
                    (private / name_).rename(data / name_)

        def truncate(descriptor, length, data=data, state=state):
            state["cleaning"] = True
            if real_fstat(descriptor).st_ino == os.stat(data / FIRST).st_ino:
                raise OSError(errno.EIO, "Input/output error")
            real_truncate(descriptor, length)

        def fstat(descriptor, how_often=how_often, state=state):
            if state["cleaning"] and (how_often == "every time" or state["unread"] == 0):
                state["unread"] += 1
                raise OSError(errno.EIO, "Input/output error")
            return real_fstat(descriptor)

        with monkeypatch.context() as patched:
            patched.setattr(prereg, "_link", both_moved)
            patched.setattr(os, "ftruncate", truncate)
            patched.setattr(os, "fstat", fstat)
            with pytest.raises(OSError, match="Input/output error") as raised:
                publish(files, index, private=private, repository=repository)
        status = os.stat(data / FIRST)
        named = [note for note in raised.value.__notes__ if note.startswith(f"{FIRST} ") and "hold" in note]
        assert len(named) == 1 and named[0].endswith(f"its bytes: device {status.st_dev}, inode {status.st_ino}"), (how_often, named)
        assert (data / FIRST).read_bytes() == files[FIRST], how_often


def test_only_a_file_not_verified_empty_is_named(tmp_path, monkeypatch):
    real_open, real_write, real_link = tp._open_unnamed, tp._write_all, prereg._link
    real_truncate, real_fstat = os.ftruncate, os.fstat
    cases = ("the index's write fails before its first byte", "each emptying done, then interrupted", "a moved file's size unread")
    for number, case in enumerate(cases):
        root = tmp_path / f"case-{number}"
        repository, files, index = publication_world(root)
        private, data = root / "private", repository / "data"
        opened, state = [], {"cleaning": False}

        def track(directory, opened=opened):
            opened.append(real_open(directory))
            return opened[-1]

        def write(descriptor, payload, case=case, index=index):
            if case == "the index's write fails before its first byte" and payload == index:
                raise OSError(errno.ENOSPC, "No space left on device")
            real_write(descriptor, payload)

        def both_moved(directory, descriptor, name, private=private, data=data, files=files):
            real_link(directory, descriptor, name)
            if name == INDEX:
                for name_ in sorted(files):
                    (private / name_).rename(data / name_)

        def truncate(descriptor, length, case=case, opened=opened, state=state, data=data):
            state["cleaning"] = True
            if case == "the index's write fails before its first byte":
                if descriptor == opened[-1]:
                    raise OSError(errno.EIO, "Input/output error")
            elif case == "each emptying done, then interrupted":
                real_truncate(descriptor, length)
                raise KeyboardInterrupt
            elif real_fstat(descriptor).st_ino == os.stat(data / FIRST).st_ino:
                raise OSError(errno.EIO, "Input/output error")
            real_truncate(descriptor, length)

        def fstat(descriptor, case=case, state=state):
            if state["cleaning"] and case == "a moved file's size unread":
                raise OSError(errno.EIO, "Input/output error")
            return real_fstat(descriptor)

        with monkeypatch.context() as patched:
            patched.setattr(tp, "_open_unnamed", track)
            patched.setattr(tp, "_write_all", write)
            if case != "the index's write fails before its first byte":
                patched.setattr(prereg, "_link", both_moved)
            patched.setattr(os, "ftruncate", truncate)
            patched.setattr(os, "fstat", fstat)
            expected = (KeyboardInterrupt, None) if case == "each emptying done, then interrupted" else (OSError, "Input/output error")
            with pytest.raises(expected[0], match=expected[1]) as raised:
                publish(files, index, private=private, repository=repository)
        named = [note for note in getattr(raised.value, "__notes__", []) if "hold" in note]
        if case == "the index's write fails before its first byte":
            assert named == [] and written(root) == [], case
        elif case == "each emptying done, then interrupted":
            assert named == [] and (data / FIRST).read_bytes() == b"" and (data / SECOND).read_bytes() == b"", case
        else:
            status = os.stat(data / FIRST)
            assert named == [f"{FIRST} may still hold its bytes: device {status.st_dev}, inode {status.st_ino}"], case
            assert (data / SECOND).read_bytes() == b"", case


def test_publication_refuses_before_any_byte_when_a_files_identity_cannot_be_read(tmp_path, monkeypatch):
    real_open, real_write, real_fstat = tp._open_unnamed, tp._write_all, os.fstat
    for number, target in enumerate((FIRST, INDEX)):
        root = tmp_path / f"case-{number}"
        repository, files, index = publication_world(root)
        private, failing, writes = root / "private", [], []
        data = {**files, INDEX: index}[target]
        order = [*sorted(files), INDEX]

        def opened(directory, order=order, target=target, failing=failing, writes=writes):
            descriptor = real_open(directory)
            if order[len(writes)] == target:
                failing.append(descriptor)
            return descriptor

        def write(descriptor, payload, writes=writes):
            writes.append(payload)
            real_write(descriptor, payload)

        def fstat(descriptor, failing=failing):
            if failing and descriptor == failing[0]:
                failing.clear()
                raise OSError(errno.EIO, "Input/output error")
            return real_fstat(descriptor)

        before = set(os.listdir("/proc/self/fd"))
        with monkeypatch.context() as patched:
            patched.setattr(tp, "_open_unnamed", opened)
            patched.setattr(tp, "_write_all", write)
            patched.setattr(os, "fstat", fstat)
            message = f"OUTPUT_REFUSED: nothing published: the device and inode of {target} could not be read"
            with pytest.raises(tp.PublicationRefused, match=re.escape(message)):
                publish(files, index, private=private, repository=repository)
        assert set(os.listdir("/proc/self/fd")) == before, target
        assert data not in writes and len(writes) == order.index(target), target
        assert written(root) == [], target


def test_a_file_linked_elsewhere_while_written_keeps_no_bytes_when_its_write_fails(tmp_path, monkeypatch):
    real_write = os.write
    cases = [(name, fault) for name in (FIRST, SECOND, INDEX) for fault in ("failed partway", "interrupted once written")]
    for number, (target, fault) in enumerate(cases):
        root = tmp_path / f"case-{number}"
        repository, files, index = publication_world(root)
        private, alias = root / "private", repository / "data" / target
        data = {**files, INDEX: index}[target]

        def write(descriptor, view, data=data, fault=fault, alias=alias):
            if bytes(view) != data:
                return real_write(descriptor, view)
            real_write(descriptor, view[:4] if fault == "failed partway" else view)
            elsewhere = os.open(alias.parent, os.O_RDONLY | os.O_DIRECTORY)
            try:  # another writer links the unnamed file into the public tree, through /proc
                os.link(f"/proc/self/fd/{descriptor}", alias.name, dst_dir_fd=elsewhere, follow_symlinks=True)
            finally:
                os.close(elsewhere)
            if fault == "failed partway":
                raise OSError(errno.EIO, "Input/output error")
            raise KeyboardInterrupt

        before = set(os.listdir("/proc/self/fd"))
        with monkeypatch.context() as patched:
            patched.setattr(os, "write", write)
            expected = (OSError, "Input/output error") if fault == "failed partway" else (KeyboardInterrupt, None)
            with pytest.raises(expected[0], match=expected[1]):
                publish(files, index, private=private, repository=repository)
        assert set(os.listdir("/proc/self/fd")) == before, (target, fault)
        assert written(root) == [f"public/data/{target}"], (target, fault)
        assert alias.read_bytes() == b"", (target, fault)


def test_a_filesystem_without_unnamed_files_refuses_before_any_write(tmp_path, monkeypatch):
    repository, files, index = publication_world(tmp_path)
    real_open = os.open

    def no_unnamed_files(path, flags, *args, **kwargs):
        if flags & os.O_TMPFILE == os.O_TMPFILE:
            raise OSError(errno.EOPNOTSUPP, "Operation not supported")
        return real_open(path, flags, *args, **kwargs)

    monkeypatch.setattr(os, "open", no_unnamed_files)
    with pytest.raises(tp.PublicationRefused, match=re.escape("OUTPUT_REFUSED: nothing published: the filesystem has no unnamed temporary files")):
        publish(files, index, private=tmp_path / "private", repository=repository)
    monkeypatch.undo()
    assert written(tmp_path) == [] and list((tmp_path / "private").iterdir()) == []


# --- the V1 publisher and the runner's writer stay untouched -----------------------------------------------------


def test_diagnosis_and_the_runner_are_not_edited_and_the_v2_modules_never_use_the_runners_writer():
    pinned = {
        "diagnosis.py": "95ff271b37a5f1e226774da57f2ea0f552a216fd0d1bc982145a91ebe71883ac",
        "runner.py": "ae97a46274b7253a577a6823711d328814ac8c69209db73194f1e46bb6fd5ea2",
        "preregistration.py": "07ae8ed4d3b4a291ac93795f3addfc3a40299c11671e8301e6fdfb985af0ba32",
    }
    directory = REPOSITORY / "btc_predictor" / "research_backtest"
    assert {name: hashlib.sha256((directory / name).read_bytes()).hexdigest() for name in pinned} == pinned
    for module in ("trend_core", "trend_engine", "trend_metrics", "trend_publish", "trend_runner"):
        tree = ast.parse((directory / f"{module}.py").read_text())
        names = {node.attr for node in ast.walk(tree) if isinstance(node, ast.Attribute)} | {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
        imports = {node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)} | {
            alias.name for node in ast.walk(tree) if isinstance(node, ast.ImportFrom) for alias in node.names
        }
        assert "_write_fresh" not in names and "runner" not in imports and "diagnosis" not in imports, module
        assert "btc_predictor.research_backtest.runner" not in imports and "btc_predictor.research_backtest.diagnosis" not in imports, module
