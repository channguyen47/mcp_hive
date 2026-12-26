# SPDX-License-Identifier: GPL-3.0-or-later
"""Serena 2.1.0's serena/util/shell.py with two changes for unattended agents: a command has a time
limit, after which everything it started is killed, and a long output is cut in the middle instead
of being refused. The Dockerfile checks that the file it replaces is the one this was made from."""

import os
import signal
import subprocess

from pydantic import BaseModel

from solidlsp.util.subprocess_util import subprocess_kwargs

TIMEOUT_S = float(os.environ.get("COMMAND_TIMEOUT_S", "200"))
OUTPUT_CHARS = int(os.environ.get("COMMAND_OUTPUT_CHARS", "12000"))


class ShellCommandResult(BaseModel):
    stdout: str
    return_code: int
    cwd: str
    stderr: str | None = None


def _shorten(text: str | None) -> str | None:
    """The start and, mostly, the end: where builds and tests say what went wrong."""
    if text is None or len(text) <= OUTPUT_CHARS:
        return text
    head = OUTPUT_CHARS // 4
    tail = OUTPUT_CHARS - head
    return f"{text[:head]}\n... {len(text) - OUTPUT_CHARS} characters left out ...\n{text[-tail:]}"


def execute_shell_command(command: str, cwd: str | None = None, capture_stderr: bool = False) -> ShellCommandResult:
    """
    Execute a shell command and return the output.

    :param command: The command to execute.
    :param cwd: The working directory to execute the command in. If None, the current working directory will be used.
    :param capture_stderr: Whether to capture the stderr output.
    :return: The output of the command.
    """
    if cwd is None:
        cwd = os.getcwd()

    process = subprocess.Popen(
        command,
        shell=True,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE if capture_stderr else None,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=cwd,
        start_new_session=True,
        **subprocess_kwargs(),
    )

    code, note = None, ""
    try:
        stdout, stderr = process.communicate(timeout=TIMEOUT_S)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        code = 124
        note = (f"\nStopped after {TIMEOUT_S:g} s, with everything it started. Run less at once. "
                "For a program that keeps running, such as a web server, use: serve start <name> -- <command>")
        try:
            stdout, stderr = process.communicate(timeout=5)
        except subprocess.TimeoutExpired:  # something left the process group and holds the output
            stdout, stderr = "", "" if capture_stderr else None
    stdout, stderr = _shorten(stdout), _shorten(stderr)
    if note:
        stdout, stderr = (stdout, (stderr or "") + note) if capture_stderr else (stdout + note, stderr)
    return ShellCommandResult(stdout=stdout, stderr=stderr, return_code=process.returncode if code is None else code, cwd=cwd)


def subprocess_check_output(
    args: list[str], encoding: str = "utf-8", strip: bool = True, timeout: float | None = None, cwd: str | None = None
) -> str:
    output = subprocess.check_output(
        args, stdin=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=timeout, env=os.environ.copy(), cwd=cwd, **subprocess_kwargs()
    ).decode(encoding)
    if strip:
        output = output.strip()
    return output
