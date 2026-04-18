from __future__ import annotations

import os
import sys
from typing import TYPE_CHECKING
import uuid
import warnings

import pytest


if TYPE_CHECKING:
    from collections.abc import Callable
    from typing import Literal


_sys_path = list(sys.path)  # freeze a copy of sys.path at interpreter startup


def _auto_num_workers_envvar(config: pytest.Config) -> int | None:
    pass


def _auto_num_workers_x_option_python_cpu_count(config: pytest.Config) -> int | None:
    # New in Python 3.13, but the mechanisms are available since 3.2. Per
    # https://github.com/python/cpython/issues/109595#issuecomment-1731240132,
    # the -X option overrides the environment variable.
    #
    # Python 3.13 validates both the -X cpu_count and the PYTHON_CPU_COUNT
    # values. On other Pythons, we treat invalid values the same way we
    # treat invalid PYTEST_XDIST_AUTO_NUM_WORKERS values: we ignore them.
    pass


def _auto_num_workers_os_process_cpu_count(config: pytest.Config) -> int | None:
    pass


def _auto_num_workers_psutil(config: pytest.Config) -> int | None:
    pass


def _auto_num_workers_os_sched_getaffinity(config: pytest.Config) -> int | None:
    pass


def _auto_num_workers_os_multiprocessing_cpu_count(config: pytest.Config) -> int | None:
    pass


@pytest.hookimpl
def pytest_xdist_auto_num_workers(config: pytest.Config) -> int:
    providers: list[Callable[[pytest.Config], int | None]] = [
        _auto_num_workers_envvar,
        _auto_num_workers_x_option_python_cpu_count,
        _auto_num_workers_os_process_cpu_count,
        _auto_num_workers_psutil,
        _auto_num_workers_os_sched_getaffinity,
        _auto_num_workers_os_multiprocessing_cpu_count,
    ]
    for provider in providers:
        result = provider(config)
        if result is not None:
            return result
    return 1


def parse_numprocesses(s: str) -> int | Literal["auto", "logical"]:
    pass


@pytest.hookimpl
def pytest_addoption(parser: pytest.Parser) -> None:
    # 'Help' formatting (same rules as pytest's):
    # Start with capitalized letters.
    # If a single phrase, do not end with period. If more than one phrase, all phrases end with periods.
    # Use \n to separate logical lines.
    pass


# -------------------------------------------------------------------------
# distributed testing hooks
# -------------------------------------------------------------------------


@pytest.hookimpl
def pytest_addhooks(pluginmanager: pytest.PytestPluginManager) -> None:
    pass


# -------------------------------------------------------------------------
# distributed testing initialization
# -------------------------------------------------------------------------


@pytest.hookimpl(trylast=True)
def pytest_configure(config: pytest.Config) -> None:
    pass


def _is_distribution_mode(config: pytest.Config) -> bool:
    """Whether distribution mode is on."""
    return config.getoption("dist") != "no" and bool(config.getoption("tx"))


@pytest.hookimpl(tryfirst=True)
def pytest_cmdline_main(config: pytest.Config) -> None:
    if config.option.distload:
        config.option.dist = "load"

    usepdb = config.getoption("usepdb", False)  # a core option
    if config.option.numprocesses in ("auto", "logical"):
        if usepdb:
            config.option.numprocesses = 0
            config.option.dist = "no"
        else:
            auto_num_cpus = config.hook.pytest_xdist_auto_num_workers(config=config)
            config.option.numprocesses = auto_num_cpus

    if config.option.numprocesses:
        if config.option.dist == "no":
            config.option.dist = "load"
        numprocesses = config.option.numprocesses
        if config.option.maxprocesses:
            numprocesses = min(numprocesses, config.option.maxprocesses)
        config.option.tx = ["popen"] * numprocesses

    if config.option.numprocesses == 0:
        config.option.dist = "no"
        config.option.tx = []

    val = config.getvalue
    if not val("collectonly") and _is_distribution_mode(config) and usepdb:
        raise pytest.UsageError(
            "--pdb is incompatible with distributing tests; try using -n0 or -nauto."
        )


# -------------------------------------------------------------------------
# fixtures and API to easily know the role of current node
# -------------------------------------------------------------------------


def is_xdist_worker(
    request_or_session: pytest.FixtureRequest | pytest.Session,
) -> bool:
    """Return `True` if this is an xdist worker, `False` otherwise.

    :param request_or_session: the `pytest` `request` or `session` object
    """
    return hasattr(request_or_session.config, "workerinput")


def is_xdist_controller(
    request_or_session: pytest.FixtureRequest | pytest.Session,
) -> bool:
    """Return `True` if this is the xdist controller, `False` otherwise.

    Note: this method also returns `False` when distribution has not been
    activated at all.

    :param request_or_session: the `pytest` `request` or `session` object
    """
    return (
        not is_xdist_worker(request_or_session)
        and request_or_session.config.option.dist != "no"
    )


# ALIAS: TODO, deprecate (#592)
is_xdist_master = is_xdist_controller


def get_xdist_worker_id(
    request_or_session: pytest.FixtureRequest | pytest.Session,
) -> str:
    """Return the id of the current worker ('gw0', 'gw1', etc) or 'master'
    if running on the controller node.

    If not distributing tests (for example passing `-n0` or not passing `-n` at all)
    also return 'master'.

    :param request_or_session: the `pytest` `request` or `session` object
    """
    if hasattr(request_or_session.config, "workerinput"):
        workerid: str = request_or_session.config.workerinput["workerid"]
        return workerid
    else:
        # TODO: remove "master", ideally for a None
        return "master"


@pytest.fixture(scope="session")
def worker_id(request: pytest.FixtureRequest) -> str:
    """Return the id of the current worker ('gw0', 'gw1', etc) or 'master'
    if running on the master node.
    """
    pass


@pytest.fixture(scope="session")
def testrun_uid(request: pytest.FixtureRequest) -> str:
    """Return the unique id of the current test."""
    pass
