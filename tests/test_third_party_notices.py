# SPDX-FileCopyrightText: RALFORION d.o.o.
#
# SPDX-License-Identifier: BUSL-1.1

"""The licence gate must read a forked uv.lock for the Pythons we support."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "third_party_notices.py"


@pytest.fixture(scope="module")
def notices():
    spec = importlib.util.spec_from_file_location("third_party_notices", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclasses resolve annotations through it
    spec.loader.exec_module(module)
    yield module
    del sys.modules[spec.name]


def forked_lock(notices, old_marker, new_marker):
    return {
        "package": [
            {"name": notices.ROOT_PACKAGE, "dependencies": [{"name": "forked"}]},
            {"name": "forked", "version": "1.0", "resolution-markers": [old_marker]},
            {"name": "forked", "version": "2.0", "resolution-markers": [new_marker]},
        ]
    }


@pytest.mark.parametrize("reverse", [False, True])
def test_fork_for_unsupported_python_is_not_credited(notices, reverse):
    lock = forked_lock(notices, "python_full_version < '3.15'", "python_full_version >= '3.15'")
    if reverse:
        lock["package"].reverse()
    assert notices.distributed_closure(lock, ()) == {"forked": "1.0"}


def test_fork_inside_the_supported_range_is_refused(notices):
    lock = forked_lock(notices, "python_full_version < '3.13'", "python_full_version >= '3.13'")
    with pytest.raises(SystemExit, match="several versions"):
        notices.distributed_closure(lock, ())
