from unittest import TestCase

from pcs.common import reports

from pcs_test.tier0.cli.wait_mixin import WaitMixin
from pcs_test.tools import cli_test_framework as ctf


def _call_is_any_resource_except_stonith(resource_ids, output=False):
    return ctf.LibCallSpec(
        "resource.is_any_resource_except_stonith",
        (resource_ids,),
        output=output,
    )


class StonithEnableWait(WaitMixin, TestCase):
    cli_cmd = "stonith enable S1 S2"
    lib_calls_before = [_call_is_any_resource_except_stonith(["S1", "S2"])]
    lib_call = ctf.LibCallSpec("resource.enable", (["S1", "S2"],))


class StonithDisableWait(WaitMixin, TestCase):
    cli_cmd = "stonith disable S1 S2"
    lib_calls_before = lib_calls_before_wait_validation = [
        _call_is_any_resource_except_stonith(["S1", "S2"])
    ]
    lib_call = ctf.LibCallSpec("resource.disable", (["S1", "S2"], set()))


class StonithEnable(TestCase):
    def test_no_args(self):
        ctf.run(
            "stonith enable",
            exit_code=1,
            stderr="Error: You must specify stonith resource(s) to enable\n",
        )

    def test_one_resource(self):
        ctf.run(
            "stonith enable S1",
            [
                _call_is_any_resource_except_stonith(["S1"]),
                ctf.LibCallSpec("resource.enable", (["S1"],)),
            ],
            supported_flags=["--wait", "-f"],
        )

    def test_more_resources(self):
        ctf.run(
            "stonith enable S1 S2",
            [
                _call_is_any_resource_except_stonith(["S1", "S2"]),
                ctf.LibCallSpec("resource.enable", (["S1", "S2"],)),
            ],
        )

    def test_not_stonith_resource(self):
        ctf.run(
            "stonith enable S1 R1",
            _call_is_any_resource_except_stonith(["S1", "R1"], output=True),
            exit_code=1,
            stderr=(
                "Error: This command does not accept resources. "
                "Please use 'pcs resource enable' instead.\n"
            ),
        )


class StonithDisable(TestCase):
    def test_no_args(self):
        ctf.run(
            "stonith disable",
            exit_code=1,
            stderr="Error: You must specify stonith resource(s) to disable\n",
        )

    def test_one_resource(self):
        ctf.run(
            "stonith disable S1",
            [
                _call_is_any_resource_except_stonith(["S1"]),
                ctf.LibCallSpec("resource.disable", (["S1"], set())),
            ],
        )

    def test_more_resources(self):
        ctf.run(
            "stonith disable S1 S2",
            [
                _call_is_any_resource_except_stonith(["S1", "S2"]),
                ctf.LibCallSpec("resource.disable", (["S1", "S2"], set())),
            ],
        )

    def test_force(self):
        ctf.run(
            "stonith disable S1 --force",
            [
                _call_is_any_resource_except_stonith(["S1"]),
                ctf.LibCallSpec(
                    "resource.disable", (["S1"], {reports.codes.FORCE})
                ),
            ],
        )

    def test_not_stonith_resource(self):
        ctf.run(
            "stonith disable S1 R1",
            _call_is_any_resource_except_stonith(["S1", "R1"], output=True),
            exit_code=1,
            stderr=(
                "Error: This command does not accept resources. "
                "Please use 'pcs resource disable' instead.\n"
            ),
        )
