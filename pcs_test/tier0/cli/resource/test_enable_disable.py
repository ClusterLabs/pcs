from dataclasses import replace
from unittest import TestCase

from pcs.common import reports
from pcs.lib.errors import LibraryError

from pcs_test.tier0.cli.wait_mixin import (
    DEPRECATED_WAIT,
    ERROR_TIMEOUT,
    WAIT_CALL_CMD,
    WaitMixin,
)
from pcs_test.tools import cli_test_framework as ctf

SAFE_DISABLE_FORCE_WARNING = (
    "Warning: option '--force' is specified therefore checks for disabling "
    "resource safely will be skipped\n"
)


def _call_is_any_stonith(resource_ids, output=False):
    return ctf.LibCallSpec(
        "resource.is_any_stonith", (resource_ids,), output=output
    )


def _fixture_simulate_output(resources=("Rx", "Ry")):
    return dict(
        plaintext_simulated_status="simulate output",
        other_affected_resource_list=list(resources),
    )


class ResourceEnableWait(WaitMixin, TestCase):
    cli_cmd = "resource enable R1 R2"
    lib_calls_before = [_call_is_any_stonith(["R1", "R2"])]
    lib_call = ctf.LibCallSpec("resource.enable", (["R1", "R2"],))


class ResourceDisableWait(WaitMixin, TestCase):
    cli_cmd = "resource disable R1 R2"
    lib_calls_before = lib_calls_before_wait_validation = [
        _call_is_any_stonith(["R1", "R2"])
    ]
    lib_call = ctf.LibCallSpec("resource.disable", (["R1", "R2"], set()))


class ResourceDisableSafeWait(WaitMixin, TestCase):
    cli_cmd = "resource disable R1 R2 --safe"
    lib_calls_before = lib_calls_before_wait_validation = [
        _call_is_any_stonith(["R1", "R2"])
    ]
    lib_call = ctf.LibCallSpec("resource.disable_safe", (["R1", "R2"], True))


class ResourceDisableNoStrictWait(WaitMixin, TestCase):
    cli_cmd = "resource disable R1 R2 --no-strict"
    lib_calls_before = lib_calls_before_wait_validation = [
        _call_is_any_stonith(["R1", "R2"])
    ]
    lib_call = ctf.LibCallSpec("resource.disable_safe", (["R1", "R2"], False))


class ResourceSafeDisableWait(WaitMixin, TestCase):
    cli_cmd = "resource safe-disable R1 R2"
    lib_calls_before = lib_calls_before_wait_validation = [
        _call_is_any_stonith(["R1", "R2"])
    ]
    lib_call = ctf.LibCallSpec("resource.disable_safe", (["R1", "R2"], True))
    f_supported = False


class ResourceSafeDisableNoStrictWait(WaitMixin, TestCase):
    cli_cmd = "resource safe-disable R1 R2 --no-strict"
    lib_calls_before = lib_calls_before_wait_validation = [
        _call_is_any_stonith(["R1", "R2"])
    ]
    lib_call = ctf.LibCallSpec("resource.disable_safe", (["R1", "R2"], False))
    f_supported = False


class ResourceSafeDisableForceWait(WaitMixin, TestCase):
    cli_cmd = "resource safe-disable R1 R2 --force"
    lib_calls_before = lib_calls_before_wait_validation = [
        _call_is_any_stonith(["R1", "R2"])
    ]
    # --force skips safety checks, it is not passed to the library command
    lib_call = ctf.LibCallSpec("resource.disable", (["R1", "R2"], set()))
    cmd_stderr = SAFE_DISABLE_FORCE_WARNING
    f_supported = False


class SafeBriefMixin:
    # This class is important because it verifies pcs exit code in --brief
    # mode. Exit code is based on reports, brief mode filters reports.
    """
    Expects:
      * cli_cmd - full pcs command without --brief and --wait
      * lib_call - expected lib call doing the actual change
    """

    def _lib_calls(self, wait_raises=None):
        return [
            _call_is_any_stonith(["R1", "R2"]),
            replace(
                self.lib_call,
                reports=[
                    reports.ReportItem.info(
                        reports.messages.PacemakerSimulationResult(
                            "simulate output"
                        )
                    )
                ],
            ),
            ctf.LibCallSpec(
                WAIT_CALL_CMD,
                (0,),
                raises=wait_raises,
                reports=[
                    reports.ReportItem.info(
                        reports.messages.WaitForIdleStarted(0)
                    )
                ],
            ),
        ]

    def test_success_brief_with_wait(self):
        ctf.run(
            self.cli_cmd + " --brief --wait",
            self._lib_calls(),
            # info reports, including the one about waiting, are suppressed in
            # brief mode
            stderr=DEPRECATED_WAIT,
        )

    def test_waiting_timeout_brief(self):
        ctf.run(
            self.cli_cmd + " --brief --wait",
            self._lib_calls(
                wait_raises=LibraryError(
                    reports.ReportItem.error(
                        reports.messages.WaitForIdleTimedOut("timeout")
                    )
                )
            ),
            exit_code=2,
            stderr=DEPRECATED_WAIT + ERROR_TIMEOUT,
        )


class ResourceDisableSafeBrief(SafeBriefMixin, TestCase):
    cli_cmd = "resource disable R1 R2 --safe"
    lib_call = ctf.LibCallSpec("resource.disable_safe", (["R1", "R2"], True))


class ResourceDisableNoStrictBrief(SafeBriefMixin, TestCase):
    cli_cmd = "resource disable R1 R2 --no-strict"
    lib_call = ctf.LibCallSpec("resource.disable_safe", (["R1", "R2"], False))


class ResourceSafeDisableBrief(SafeBriefMixin, TestCase):
    cli_cmd = "resource safe-disable R1 R2"
    lib_call = ctf.LibCallSpec("resource.disable_safe", (["R1", "R2"], True))


class ResourceSafeDisableNoStrictBrief(SafeBriefMixin, TestCase):
    cli_cmd = "resource safe-disable R1 R2 --no-strict"
    lib_call = ctf.LibCallSpec("resource.disable_safe", (["R1", "R2"], False))


class ResourceEnable(TestCase):
    def test_no_args(self):
        ctf.run(
            "resource enable",
            exit_code=1,
            stderr="Error: You must specify resource(s) to enable\n",
        )

    def test_one_resource(self):
        ctf.run(
            "resource enable R1",
            [
                _call_is_any_stonith(["R1"]),
                ctf.LibCallSpec("resource.enable", (["R1"],)),
            ],
            supported_flags=["--wait", "-f"],
        )

    def test_more_resources(self):
        ctf.run(
            "resource enable R1 R2",
            [
                _call_is_any_stonith(["R1", "R2"]),
                ctf.LibCallSpec("resource.enable", (["R1", "R2"],)),
            ],
        )

    def test_stonith_resource(self):
        ctf.run(
            "resource enable R1 S1",
            _call_is_any_stonith(["R1", "S1"], output=True),
            exit_code=1,
            stderr=(
                "Error: This command does not accept stonith resources. "
                "Please use 'pcs stonith enable' instead.\n"
            ),
        )


class ResourceDisable(TestCase):
    def test_no_args(self):
        ctf.run(
            "resource disable",
            exit_code=1,
            stderr="Error: You must specify resource(s) to disable\n",
        )

    def test_one_resource(self):
        ctf.run(
            "resource disable R1",
            [
                _call_is_any_stonith(["R1"]),
                ctf.LibCallSpec("resource.disable", (["R1"], set())),
            ],
            supported_flags=[
                "-f",
                "--force",
                "--brief",
                "--safe",
                "--simulate",
                "--no-strict",
                "--wait",
            ],
        )

    def test_more_resources(self):
        ctf.run(
            "resource disable R1 R2",
            [
                _call_is_any_stonith(["R1", "R2"]),
                ctf.LibCallSpec("resource.disable", (["R1", "R2"], set())),
            ],
        )

    def test_force(self):
        ctf.run(
            "resource disable R1 --force",
            [
                _call_is_any_stonith(["R1"]),
                ctf.LibCallSpec(
                    "resource.disable", (["R1"], {reports.codes.FORCE})
                ),
            ],
        )

    def test_stonith_resource(self):
        ctf.run(
            "resource disable R1 S1",
            _call_is_any_stonith(["R1", "S1"], output=True),
            exit_code=1,
            stderr=(
                "Error: This command does not accept stonith resources. "
                "Please use 'pcs stonith disable' instead.\n"
            ),
        )

    def test_brief(self):
        ctf.run(
            "resource disable R1 R2 --brief",
            _call_is_any_stonith(["R1", "R2"]),
            exit_code=1,
            stderr=(
                "Error: '--brief' cannot be used without '--simulate' or "
                "'--safe'\n"
            ),
        )

    def test_safe(self):
        ctf.run(
            "resource disable R1 R2 --safe",
            [
                _call_is_any_stonith(["R1", "R2"]),
                ctf.LibCallSpec("resource.disable_safe", (["R1", "R2"], True)),
            ],
        )

    def test_safe_affects_other_resources(self):
        lib_reports = [
            reports.ReportItem.error(
                reports.messages.ResourceDisableAffectsOtherResources(
                    ["R1", "R2"], ["Rx"]
                )
            ),
            reports.ReportItem.info(
                reports.messages.PacemakerSimulationResult("simulate output")
            ),
        ]
        ctf.run(
            "resource disable R1 R2 --safe",
            [
                _call_is_any_stonith(["R1", "R2"]),
                ctf.LibCallSpec(
                    "resource.disable_safe",
                    (["R1", "R2"], True),
                    raises=LibraryError(),
                    reports=lib_reports,
                ),
            ],
            exit_code=1,
            stderr=ctf.prepare_stderr_reports(
                lib_reports, additional_error=True
            ),
        )

    def test_safe_brief_affects_other_resources(self):
        error_report = reports.ReportItem.error(
            reports.messages.ResourceDisableAffectsOtherResources(
                ["R1", "R2"], ["Rx"]
            )
        )
        ctf.run(
            "resource disable R1 R2 --safe --brief",
            [
                _call_is_any_stonith(["R1", "R2"]),
                ctf.LibCallSpec(
                    "resource.disable_safe",
                    (["R1", "R2"], True),
                    raises=LibraryError(),
                    reports=[
                        error_report,
                        reports.ReportItem.info(
                            reports.messages.PacemakerSimulationResult(
                                "simulate output"
                            )
                        ),
                    ],
                ),
            ],
            exit_code=1,
            # info reports are suppressed in brief mode
            stderr=ctf.prepare_stderr_reports(
                [error_report], additional_error=True
            ),
        )

    def test_safe_no_strict(self):
        ctf.run(
            "resource disable R1 R2 --safe --no-strict",
            [
                _call_is_any_stonith(["R1", "R2"]),
                ctf.LibCallSpec("resource.disable_safe", (["R1", "R2"], False)),
            ],
        )

    def test_no_strict(self):
        ctf.run(
            "resource disable R1 R2 --no-strict",
            [
                _call_is_any_stonith(["R1", "R2"]),
                ctf.LibCallSpec("resource.disable_safe", (["R1", "R2"], False)),
            ],
        )

    def test_simulate(self):
        ctf.run(
            "resource disable R1 R2 --simulate",
            [
                _call_is_any_stonith(["R1", "R2"]),
                ctf.LibCallSpec(
                    "resource.disable_simulate",
                    (["R1", "R2"], True),
                    output=_fixture_simulate_output(),
                ),
            ],
            stdout="simulate output\n",
        )

    def test_simulate_no_strict(self):
        ctf.run(
            "resource disable R1 R2 --simulate --no-strict",
            [
                _call_is_any_stonith(["R1", "R2"]),
                ctf.LibCallSpec(
                    "resource.disable_simulate",
                    (["R1", "R2"], False),
                    output=_fixture_simulate_output(),
                ),
            ],
            stdout="simulate output\n",
        )

    def test_simulate_brief(self):
        ctf.run(
            "resource disable R1 R2 --simulate --brief",
            [
                _call_is_any_stonith(["R1", "R2"]),
                ctf.LibCallSpec(
                    "resource.disable_simulate",
                    (["R1", "R2"], True),
                    output=_fixture_simulate_output(),
                ),
            ],
            stdout="Rx\nRy\n",
        )

    def test_simulate_brief_no_strict(self):
        ctf.run(
            "resource disable R1 R2 --simulate --brief --no-strict",
            [
                _call_is_any_stonith(["R1", "R2"]),
                ctf.LibCallSpec(
                    "resource.disable_simulate",
                    (["R1", "R2"], False),
                    output=_fixture_simulate_output(),
                ),
            ],
            stdout="Rx\nRy\n",
        )

    def test_simulate_brief_nothing_affected(self):
        ctf.run(
            "resource disable R1 R2 --simulate --brief",
            [
                _call_is_any_stonith(["R1", "R2"]),
                ctf.LibCallSpec(
                    "resource.disable_simulate",
                    (["R1", "R2"], True),
                    output=_fixture_simulate_output(resources=[]),
                ),
            ],
        )

    def test_simulate_wait(self):
        ctf.run(
            "resource disable R1 --simulate --wait",
            _call_is_any_stonith(["R1"]),
            exit_code=1,
            stderr="Error: Only one of '--simulate', '--wait' can be used\n",
        )

    def test_simulate_safe(self):
        ctf.run(
            "resource disable R1 --simulate --safe --no-strict",
            _call_is_any_stonith(["R1"]),
            exit_code=1,
            stderr="Error: '--simulate' cannot be used with '--safe'\n",
        )


class ResourceSafeDisable(TestCase):
    def test_no_args(self):
        ctf.run(
            "resource safe-disable",
            exit_code=1,
            stderr="Error: You must specify resource(s) to disable\n",
        )

    def test_one_resource(self):
        ctf.run(
            "resource safe-disable R1",
            [
                _call_is_any_stonith(["R1"]),
                ctf.LibCallSpec("resource.disable_safe", (["R1"], True)),
            ],
        )

    def test_more_resources(self):
        ctf.run(
            "resource safe-disable R1 R2",
            [
                _call_is_any_stonith(["R1", "R2"]),
                ctf.LibCallSpec("resource.disable_safe", (["R1", "R2"], True)),
            ],
        )

    def test_stonith_resource(self):
        ctf.run(
            "resource safe-disable R1 S1",
            _call_is_any_stonith(["R1", "S1"], output=True),
            exit_code=1,
            stderr=(
                "Error: This command does not accept stonith resources. "
                "Please use 'pcs stonith disable' instead.\n"
            ),
        )

    def test_no_strict(self):
        ctf.run(
            "resource safe-disable R1 R2 --no-strict",
            [
                _call_is_any_stonith(["R1", "R2"]),
                ctf.LibCallSpec("resource.disable_safe", (["R1", "R2"], False)),
            ],
        )

    def test_safe_affects_other_resources(self):
        lib_reports = [
            reports.ReportItem.error(
                reports.messages.ResourceDisableAffectsOtherResources(
                    ["R1", "R2"], ["Rx"]
                )
            ),
            reports.ReportItem.info(
                reports.messages.PacemakerSimulationResult("simulate output")
            ),
        ]
        ctf.run(
            "resource safe-disable R1 R2",
            [
                _call_is_any_stonith(["R1", "R2"]),
                ctf.LibCallSpec(
                    "resource.disable_safe",
                    (["R1", "R2"], True),
                    raises=LibraryError(),
                    reports=lib_reports,
                ),
            ],
            exit_code=1,
            stderr=ctf.prepare_stderr_reports(
                lib_reports, additional_error=True
            ),
        )

    def test_brief_affects_other_resources(self):
        error_report = reports.ReportItem.error(
            reports.messages.ResourceDisableAffectsOtherResources(
                ["R1", "R2"], ["Rx"]
            )
        )
        ctf.run(
            "resource safe-disable R1 R2 --brief",
            [
                _call_is_any_stonith(["R1", "R2"]),
                ctf.LibCallSpec(
                    "resource.disable_safe",
                    (["R1", "R2"], True),
                    raises=LibraryError(),
                    reports=[
                        error_report,
                        reports.ReportItem.info(
                            reports.messages.PacemakerSimulationResult(
                                "simulate output"
                            )
                        ),
                    ],
                ),
            ],
            exit_code=1,
            # info reports are suppressed in brief mode
            stderr=ctf.prepare_stderr_reports(
                [error_report], additional_error=True
            ),
        )

    def test_force(self):
        ctf.run(
            "resource safe-disable R1 R2 --force",
            [
                _call_is_any_stonith(["R1", "R2"]),
                # --force skips safety checks, it is not passed to the library
                ctf.LibCallSpec("resource.disable", (["R1", "R2"], set())),
            ],
            stderr=SAFE_DISABLE_FORCE_WARNING,
        )

    def test_simulate(self):
        ctf.run(
            "resource safe-disable R1 R2 --simulate",
            [
                _call_is_any_stonith(["R1", "R2"]),
                ctf.LibCallSpec(
                    "resource.disable_simulate",
                    (["R1", "R2"], True),
                    output=_fixture_simulate_output(),
                ),
            ],
            stdout="simulate output\n",
        )

    def test_simulate_no_strict(self):
        ctf.run(
            "resource safe-disable R1 --simulate --no-strict",
            [
                _call_is_any_stonith(["R1"]),
                ctf.LibCallSpec(
                    "resource.disable_simulate",
                    (["R1"], False),
                    output=_fixture_simulate_output(),
                ),
            ],
            stdout="simulate output\n",
        )

    def test_simulate_brief(self):
        ctf.run(
            "resource safe-disable R1 R2 --simulate --brief",
            [
                _call_is_any_stonith(["R1", "R2"]),
                ctf.LibCallSpec(
                    "resource.disable_simulate",
                    (["R1", "R2"], True),
                    output=_fixture_simulate_output(),
                ),
            ],
            stdout="Rx\nRy\n",
        )

    def test_simulate_brief_no_strict(self):
        ctf.run(
            "resource safe-disable R1 R2 --simulate --brief --no-strict",
            [
                _call_is_any_stonith(["R1", "R2"]),
                ctf.LibCallSpec(
                    "resource.disable_simulate",
                    (["R1", "R2"], False),
                    output=_fixture_simulate_output(),
                ),
            ],
            stdout="Rx\nRy\n",
        )

    def test_simulate_brief_nothing_affected(self):
        ctf.run(
            "resource safe-disable R1 R2 --simulate --brief --no-strict",
            [
                _call_is_any_stonith(["R1", "R2"]),
                ctf.LibCallSpec(
                    "resource.disable_simulate",
                    (["R1", "R2"], False),
                    output=_fixture_simulate_output(resources=[]),
                ),
            ],
        )

    def test_simulate_wait(self):
        ctf.run(
            "resource safe-disable R1 --simulate --wait",
            _call_is_any_stonith(["R1"]),
            exit_code=1,
            stderr="Error: Only one of '--simulate', '--wait' can be used\n",
        )

    def test_simulate_force(self):
        ctf.run(
            "resource safe-disable R1 --simulate --force",
            exit_code=1,
            stderr="Error: '--force' cannot be used with '--simulate'\n",
        )

    def test_simulate_no_strict_force(self):
        ctf.run(
            "resource safe-disable R1 --simulate --no-strict --force",
            exit_code=1,
            stderr=(
                "Error: '--force' cannot be used with '--no-strict', "
                "'--simulate'\n"
            ),
        )

    def test_force_no_strict(self):
        ctf.run(
            "resource safe-disable R1 --force --no-strict",
            exit_code=1,
            stderr="Error: '--force' cannot be used with '--no-strict'\n",
        )

    def test_f_not_supported(self):
        ctf.run(
            "resource safe-disable R1 -f foo",
            exit_code=1,
            stderr=(
                "Error: Specified option '-f' is not supported in this "
                "command\n"
            ),
        )
