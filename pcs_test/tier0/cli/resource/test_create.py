from dataclasses import replace
from unittest import TestCase

from pcs_test.tier0.cli.wait_mixin import WaitMixin
from pcs_test.tools import cli_test_framework as ctf
from pcs_test.tools.fixture_cli import FIXTURE_FUTURE_OPTION_DEPRECATION_WARNING

SYNTAX_CHANGED_HINT = (
    "Hint: Syntax has changed from previous version. "
    "See 'man pcs' -> Changes in pcs-1.0.\n"
)
_CREATE_SETTINGS = dict(
    allow_absent_agent=False,
    allow_invalid_operation=False,
    allow_invalid_instance_attributes=False,
    ensure_disabled=False,
    use_default_operations=True,
    allow_not_suitable_command=False,
    enable_agent_self_validation=False,
)


class ResourceCreateWaitPrimitive(WaitMixin, TestCase):
    cli_cmd = "resource create R dummy"
    lib_call = ctf.LibCallSpec(
        "resource.create", ("R", "dummy", [], {}, {}), _CREATE_SETTINGS
    )


class ResourceCreateWaitClone(WaitMixin, TestCase):
    cli_cmd = "resource create R dummy clone"
    lib_call = ctf.LibCallSpec(
        "resource.create_as_clone",
        ("R", "dummy", [], {}, {}, {}),
        dict(
            **_CREATE_SETTINGS,
            clone_id=None,
            allow_incompatible_clone_meta_attributes=False,
        ),
    )


class ResourceCreateWaitPromotable(ResourceCreateWaitClone):
    cli_cmd = "resource create R dummy promotable"
    lib_call = replace(
        ResourceCreateWaitClone.lib_call,
        args=("R", "dummy", [], {}, {}, dict(promotable="true")),
    )


class ResourceCreateWaitGroup(WaitMixin, TestCase):
    cli_cmd = "resource create R dummy group G"
    lib_call = ctf.LibCallSpec(
        "resource.create_in_group",
        ("R", "dummy", "G", [], {}, {}),
        dict(
            **_CREATE_SETTINGS,
            adjacent_resource_id=None,
            put_after_adjacent=False,
        ),
    )


class ResourceCreateWaitIntoBundle(WaitMixin, TestCase):
    cli_cmd = "resource create R dummy bundle B"
    lib_call = ctf.LibCallSpec(
        "resource.create_into_bundle",
        ("R", "dummy", [], {}, {}, "B"),
        dict(**_CREATE_SETTINGS, allow_not_accessible_resource=False),
    )


class ResourceCreateArgsValidation(TestCase):
    def test_too_few_args(self):
        ctf.run(
            "resource create R",
            exit_code=1,
            stderr=ctf.prepare_stderr_usage("resource", "create"),
        )

    def test_group_option_rejected(self):
        ctf.run(
            "resource create R ocf:pacemaker:Dummy --group G",
            exit_code=1,
            stderr=(
                "Error: Specified option '--group' is not supported in this "
                "command\n" + SYNTAX_CHANGED_HINT
            ),
        )

    def test_all_group_options_rejected(self):
        ctf.run(
            "resource create R ocf:pacemaker:Dummy "
            "--group G --before R1 --after R2",
            exit_code=1,
            stderr=(
                "Error: Specified options '--after', '--before', '--group' are "
                "not supported in this command\n" + SYNTAX_CHANGED_HINT
            ),
        )


class ResourceCreateInGroup(TestCase):
    create_call_cmd = "resource.create_in_group"

    @staticmethod
    def _create_call_kwargs(adjacent_resource_id, put_after_adjacent):
        return dict(
            **_CREATE_SETTINGS,
            adjacent_resource_id=adjacent_resource_id,
            put_after_adjacent=put_after_adjacent,
        )

    def test_group_keyword(self):
        ctf.run(
            "resource create R ocf:pacemaker:Dummy group G",
            ctf.LibCallSpec(
                self.create_call_cmd,
                ("R", "ocf:pacemaker:Dummy", "G", [], {}, {}),
                self._create_call_kwargs(None, False),
            ),
        )

    def test_group_with_before_keyword(self):
        ctf.run(
            "resource create R ocf:pacemaker:Dummy group G before R1",
            ctf.LibCallSpec(
                self.create_call_cmd,
                ("R", "ocf:pacemaker:Dummy", "G", [], {}, {}),
                self._create_call_kwargs("R1", False),
            ),
        )

    def test_group_with_after_keyword(self):
        ctf.run(
            "resource create R ocf:pacemaker:Dummy group G after R1",
            ctf.LibCallSpec(
                self.create_call_cmd,
                ("R", "ocf:pacemaker:Dummy", "G", [], {}, {}),
                self._create_call_kwargs("R1", True),
            ),
        )

    def test_group_with_before_and_after_keywords(self):
        ctf.run(
            "resource create R ocf:pacemaker:Dummy group G before R1 after R2",
            exit_code=1,
            stderr="Error: you cannot specify both 'before' and 'after'\n",
        )

    def test_future_is_noop_and_warns(self):
        ctf.run(
            "resource create R ocf:pacemaker:Dummy group G --future",
            ctf.LibCallSpec(
                self.create_call_cmd,
                ("R", "ocf:pacemaker:Dummy", "G", [], {}, {}),
                self._create_call_kwargs(None, False),
            ),
            stderr=(
                "Deprecation Warning: "
                + FIXTURE_FUTURE_OPTION_DEPRECATION_WARNING
                + "\n"
            ),
        )
