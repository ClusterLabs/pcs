from unittest import TestCase

from pcs_test.tier0.cli.wait_mixin import WaitMixin
from pcs_test.tools import cli_test_framework as ctf


class StonithCreateWait(WaitMixin, TestCase):
    cli_cmd = "stonith create R dummy"
    lib_call = ctf.LibCallSpec(
        "stonith.create",
        ("R", "dummy", [], {}, {}),
        dict(
            allow_absent_agent=False,
            allow_invalid_operation=False,
            allow_invalid_instance_attributes=False,
            ensure_disabled=False,
            use_default_operations=True,
            enable_agent_self_validation=False,
        ),
    )
