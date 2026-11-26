from unittest import TestCase

from pcs_test.tier0.cli.wait_mixin import WaitMixin
from pcs_test.tools import cli_test_framework as ctf


class ResourceMoveWithConstraintWait(WaitMixin, TestCase):
    cli_cmd = "resource move-with-constraint R node1"
    lib_call = ctf.LibCallSpec(
        "resource.move",
        ("R",),
        dict(node="node1", master=False, lifetime=None),
    )


class ResourceBanWait(WaitMixin, TestCase):
    cli_cmd = "resource ban R node1"
    lib_call = ctf.LibCallSpec(
        "resource.ban",
        ("R",),
        dict(node="node1", master=False, lifetime=None),
    )


class ResourceClearWait(WaitMixin, TestCase):
    cli_cmd = "resource clear R node1"
    lib_call = ctf.LibCallSpec(
        "resource.unmove_unban",
        ("R",),
        dict(node="node1", master=False, expired=False),
    )


class MoveBanArgsMixin:
    """
    Expects:
      * cmd - pcs command, e.g. "resource ban"
      * lib_cmd - the library command the pcs command calls
      * no_args_error - error printed when no resource is specified
    """

    @property
    def usage(self):
        return ctf.prepare_stderr_usage(*self.cmd.split())

    def _lib_call(self, node=None, master=False, lifetime=None):
        return ctf.LibCallSpec(
            self.lib_cmd,
            ("R",),
            dict(node=node, master=master, lifetime=lifetime),
        )

    def test_no_args(self):
        ctf.run(
            self.cmd,
            exit_code=1,
            stderr=f"Error: {self.no_args_error}\n",
        )

    def test_too_many_args(self):
        ctf.run(f"{self.cmd} R arg1 arg2 arg3", exit_code=1, stderr=self.usage)

    def test_node_twice(self):
        ctf.run(f"{self.cmd} R node1 node2", exit_code=1, stderr=self.usage)

    def test_lifetime_twice(self):
        ctf.run(
            f"{self.cmd} R lifetime=1h lifetime=2h",
            exit_code=1,
            stderr=self.usage,
        )

    def test_success(self):
        ctf.run(
            f"{self.cmd} R",
            self._lib_call(),
            supported_flags=["-f", "--promoted", "--wait"],
        )

    def test_success_node(self):
        ctf.run(f"{self.cmd} R node1", self._lib_call(node="node1"))

    def test_success_lifetime(self):
        ctf.run(f"{self.cmd} R lifetime=1h", self._lib_call(lifetime="P1h"))

    def test_success_lifetime_unchanged(self):
        ctf.run(f"{self.cmd} R lifetime=T1h", self._lib_call(lifetime="T1h"))

    def test_success_node_lifetime(self):
        ctf.run(
            f"{self.cmd} R node1 lifetime=1h",
            self._lib_call(node="node1", lifetime="P1h"),
        )

    def test_success_lifetime_node(self):
        ctf.run(
            f"{self.cmd} R lifetime=1h node1",
            self._lib_call(node="node1", lifetime="P1h"),
        )

    def test_success_all_options(self):
        ctf.run(
            f"{self.cmd} R lifetime=1h node1 --promoted",
            self._lib_call(node="node1", master=True, lifetime="P1h"),
        )


class ResourceMoveWithConstraintArgs(MoveBanArgsMixin, TestCase):
    cmd = "resource move-with-constraint"
    lib_cmd = "resource.move"
    no_args_error = "must specify a resource to move"


class ResourceBanArgs(MoveBanArgsMixin, TestCase):
    cmd = "resource ban"
    lib_cmd = "resource.ban"
    no_args_error = "must specify a resource to ban"


class ResourceClearArgs(TestCase):
    lib_cmd = "resource.unmove_unban"

    def _lib_call(self, node=None, master=False, expired=False):
        return ctf.LibCallSpec(
            self.lib_cmd,
            ("R",),
            dict(node=node, master=master, expired=expired),
        )

    def test_no_args(self):
        ctf.run(
            "resource clear",
            exit_code=1,
            stderr="Error: must specify a resource to clear\n",
        )

    def test_too_many_args(self):
        ctf.run(
            "resource clear R arg1 arg2",
            exit_code=1,
            stderr=ctf.prepare_stderr_usage("resource", "clear"),
        )

    def test_success(self):
        ctf.run(
            "resource clear R",
            self._lib_call(),
            supported_flags=["-f", "--expired", "--promoted", "--wait"],
        )

    def test_success_node(self):
        ctf.run("resource clear R node1", self._lib_call(node="node1"))

    def test_success_all_options(self):
        ctf.run(
            "resource clear R node1 --promoted --expired",
            self._lib_call(node="node1", master=True, expired=True),
        )
