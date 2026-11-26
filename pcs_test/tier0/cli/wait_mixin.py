from collections.abc import Sequence
from dataclasses import replace

from pcs.common import reports
from pcs.lib.errors import LibraryError

from pcs_test.tools import cli_test_framework as ctf

WAIT_CALL_CMD = "cluster.wait_for_pcmk_idle"
ERRORS_HAVE_OCCURRED = (
    "Error: Errors have occurred, therefore pcs is unable to continue\n"
)
DEPRECATED_WAIT = (
    "Deprecation Warning: Using '--wait' is deprecated. Instead, use the "
    "'pcs status wait' command to wait for the cluster to settle into stable "
    "state. Use the 'pcs status query resource' commands to verify that the "
    "resource is in the expected state after the wait.\n"
)
ERROR_TIMEOUT = """\
Error: waiting timeout

timeout
"""


class WaitMixin:
    """
    Tests for commands which do a change and then, if --wait is specified, wait
    for the cluster to settle

    Expects:
      * cli_cmd - full pcs command without --wait
      * lib_call - expected lib call doing the actual change
    Optionally:
      * lib_calls_before - expected lib calls preceding lib_call, e.g. checking
        types of the resources
      * lib_calls_before_wait_validation - the part of lib_calls_before done
        before the command validates --wait
      * cmd_stderr - output the command prints before processing --wait
      * wait_deprecated - True if the command prints a deprecation warning
        when --wait is used
      * f_supported - False if the command rejects -f regardless of --wait
    """

    cli_cmd: str
    lib_call: ctf.LibCallSpec
    lib_calls_before: Sequence[ctf.LibCallSpec] = ()
    lib_calls_before_wait_validation: Sequence[ctf.LibCallSpec] = ()
    cmd_stderr = ""
    wait_deprecated = True
    f_supported = True

    def _lib_calls(self, raises=None):
        return [*self.lib_calls_before, replace(self.lib_call, raises=raises)]

    def _wait_call(self, timeout=0, **kwargs):
        return ctf.LibCallSpec(WAIT_CALL_CMD, (timeout,), **kwargs)

    @property
    def _stderr_wait(self):
        return self.cmd_stderr + (
            DEPRECATED_WAIT if self.wait_deprecated else ""
        )

    def test_success_no_wait(self):
        ctf.run(self.cli_cmd, self._lib_calls(), stderr=self.cmd_stderr)

    def test_success_with_wait(self):
        ctf.run(
            self.cli_cmd + " --wait",
            self._lib_calls() + [self._wait_call()],
            stderr=self._stderr_wait,
        )

    def test_success_with_wait_timeout(self):
        ctf.run(
            self.cli_cmd + " --wait=10",
            self._lib_calls() + [self._wait_call(10)],
            stderr=self._stderr_wait,
        )

    def test_error_does_not_continue_with_wait(self):
        ctf.run(
            self.cli_cmd + " --wait",
            self._lib_calls(raises=LibraryError()),
            exit_code=1,
            stderr=self._stderr_wait + ERRORS_HAVE_OCCURRED,
        )

    def test_waiting_timeout_in_reports(self):
        ctf.run(
            self.cli_cmd + " --wait",
            self._lib_calls()
            + [
                self._wait_call(
                    raises=LibraryError(),
                    reports=[
                        reports.ReportItem.error(
                            reports.messages.WaitForIdleTimedOut("timeout")
                        )
                    ],
                )
            ],
            exit_code=2,
            stderr=self._stderr_wait + ERROR_TIMEOUT + ERRORS_HAVE_OCCURRED,
        )

    def test_waiting_timeout_in_exception(self):
        ctf.run(
            self.cli_cmd + " --wait",
            self._lib_calls()
            + [
                self._wait_call(
                    raises=LibraryError(
                        reports.ReportItem.error(
                            reports.messages.WaitForIdleTimedOut("timeout")
                        )
                    )
                )
            ],
            exit_code=2,
            stderr=self._stderr_wait + ERROR_TIMEOUT,
        )

    def test_waiting_error(self):
        ctf.run(
            self.cli_cmd + " --wait",
            self._lib_calls() + [self._wait_call(raises=LibraryError())],
            exit_code=1,
            stderr=self._stderr_wait + ERRORS_HAVE_OCCURRED,
        )

    def test_invalid_wait_value(self):
        ctf.run(
            self.cli_cmd + " --wait=abc",
            list(self.lib_calls_before_wait_validation),
            exit_code=1,
            stderr=(
                self.cmd_stderr + "Error: 'abc' is not a valid interval value\n"
            ),
        )

    def test_f_and_wait_mutually_exclusive(self):
        if not self.f_supported:
            ctf.run(
                self.cli_cmd + " --wait -f foo",
                exit_code=1,
                stderr=(
                    "Error: Specified option '-f' is not supported in this "
                    "command\n"
                ),
            )
            return
        ctf.run(
            self.cli_cmd + " --wait -f foo",
            list(self.lib_calls_before_wait_validation),
            exit_code=1,
            stderr=(
                self.cmd_stderr
                + "Error: Only one of '--wait', '-f' can be used\n"
            ),
        )
