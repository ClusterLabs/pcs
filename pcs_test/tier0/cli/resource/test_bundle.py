from unittest import TestCase

from pcs import usage
from pcs.common import reports
from pcs.lib.errors import LibraryError

from pcs_test.tier0.cli.wait_mixin import WaitMixin
from pcs_test.tools import cli_test_framework as ctf


def _create_kwargs(**kwargs):
    return dict(
        dict(
            container_options={},
            network_options={},
            port_map=[],
            storage_map=[],
            meta_attributes={},
            force_options=False,
            ensure_disabled=False,
        ),
        **kwargs,
    )


def _update_kwargs(**kwargs):
    return dict(
        dict(
            container_options={},
            network_options={},
            port_map_add=[],
            port_map_remove=[],
            storage_map_add=[],
            storage_map_remove=[],
            meta_attributes={},
            force_options=False,
        ),
        **kwargs,
    )


class BundleCreateWait(WaitMixin, TestCase):
    cli_cmd = "resource bundle create B container docker image=img"
    lib_call = ctf.LibCallSpec(
        "resource.bundle_create",
        ("B", "docker"),
        _create_kwargs(container_options={"image": "img"}),
    )


class BundleResetWait(WaitMixin, TestCase):
    cli_cmd = "resource bundle reset B container image=img"
    lib_call = ctf.LibCallSpec(
        "resource.bundle_reset",
        ("B",),
        _create_kwargs(container_options={"image": "img"}),
    )


class BundleUpdateWait(WaitMixin, TestCase):
    cli_cmd = "resource bundle update B container image=img"
    lib_call = ctf.LibCallSpec(
        "resource.bundle_update",
        ("B",),
        _update_kwargs(container_options={"image": "img"}),
    )


class BundleCreate(TestCase):
    lib_cmd = "resource.bundle_create"

    def test_no_args(self):
        ctf.run(
            "resource bundle create",
            exit_code=1,
            stderr=usage.resource(["bundle", "create"]) + "\n",
        )

    def test_success(self):
        ctf.run(
            "resource bundle create B container docker image=img",
            ctf.LibCallSpec(
                self.lib_cmd,
                ("B", "docker"),
                _create_kwargs(container_options={"image": "img"}),
            ),
            supported_flags=["--force", "--disabled", "--wait", "-f"],
        )

    def test_success_all_options(self):
        ctf.run(
            "resource bundle create B container docker image=img replicas=2 "
            "network control-port=12345 "
            "port-map port=80 port-map port=443 "
            "storage-map source-dir=/a target-dir=/b "
            "meta target-role=Stopped "
            "--force --disabled",
            ctf.LibCallSpec(
                self.lib_cmd,
                ("B", "docker"),
                _create_kwargs(
                    container_options={"image": "img", "replicas": "2"},
                    network_options={"control-port": "12345"},
                    port_map=[{"port": "80"}, {"port": "443"}],
                    storage_map=[{"source-dir": "/a", "target-dir": "/b"}],
                    meta_attributes={"target-role": "Stopped"},
                    force_options=True,
                    ensure_disabled=True,
                ),
            ),
        )

    def test_parse_error(self):
        ctf.run(
            "resource bundle create B container docker image=img meta",
            exit_code=1,
            stderr="Error: No meta options specified\n",
        )

    def test_lib_error(self):
        lib_reports = [
            reports.ReportItem.error(
                reports.messages.IdAlreadyExists("B"),
            )
        ]
        ctf.run(
            "resource bundle create B container docker image=img",
            ctf.LibCallSpec(
                self.lib_cmd,
                ("B", "docker"),
                _create_kwargs(container_options={"image": "img"}),
                raises=LibraryError(),
                reports=lib_reports,
            ),
            exit_code=1,
            stderr=ctf.prepare_stderr_reports(
                lib_reports, additional_error=True
            ),
        )


class BundleReset(TestCase):
    lib_cmd = "resource.bundle_reset"

    def test_no_args(self):
        ctf.run(
            "resource bundle reset",
            exit_code=1,
            stderr=usage.resource(["bundle", "reset"]) + "\n",
        )

    def test_success(self):
        ctf.run(
            "resource bundle reset B",
            ctf.LibCallSpec(self.lib_cmd, ("B",), _create_kwargs()),
            supported_flags=["--force", "--disabled", "--wait", "-f"],
        )

    def test_success_all_options(self):
        ctf.run(
            "resource bundle reset B container image=img replicas=2 "
            "network control-port=12345 "
            "port-map port=80 port-map port=443 "
            "storage-map source-dir=/a target-dir=/b "
            "meta target-role=Stopped "
            "--force --disabled",
            ctf.LibCallSpec(
                self.lib_cmd,
                ("B",),
                _create_kwargs(
                    container_options={"image": "img", "replicas": "2"},
                    network_options={"control-port": "12345"},
                    port_map=[{"port": "80"}, {"port": "443"}],
                    storage_map=[{"source-dir": "/a", "target-dir": "/b"}],
                    meta_attributes={"target-role": "Stopped"},
                    force_options=True,
                    ensure_disabled=True,
                ),
            ),
        )

    def test_parse_error(self):
        ctf.run(
            "resource bundle reset B meta",
            exit_code=1,
            stderr="Error: No meta options specified\n",
        )

    def test_lib_error(self):
        lib_reports = [
            reports.ReportItem.error(
                reports.messages.IdNotFound("B", ["bundle"]),
            )
        ]
        ctf.run(
            "resource bundle reset B",
            ctf.LibCallSpec(
                self.lib_cmd,
                ("B",),
                _create_kwargs(),
                raises=LibraryError(),
                reports=lib_reports,
            ),
            exit_code=1,
            stderr=ctf.prepare_stderr_reports(
                lib_reports, additional_error=True
            ),
        )


class BundleUpdate(TestCase):
    lib_cmd = "resource.bundle_update"

    def test_no_args(self):
        ctf.run(
            "resource bundle update",
            exit_code=1,
            stderr=usage.resource(["bundle", "update"]) + "\n",
        )

    def test_success(self):
        ctf.run(
            "resource bundle update B",
            ctf.LibCallSpec(self.lib_cmd, ("B",), _update_kwargs()),
            supported_flags=["--force", "--wait", "-f"],
        )

    def test_success_all_options(self):
        ctf.run(
            "resource bundle update B container image=img replicas= "
            "network control-port=12345 "
            "port-map add port=80 port-map remove B-port-map-443 "
            "storage-map add source-dir=/a target-dir=/b "
            "storage-map delete B-storage-map B-storage-map-1 "
            "meta target-role=Stopped "
            "--force",
            ctf.LibCallSpec(
                self.lib_cmd,
                ("B",),
                _update_kwargs(
                    container_options={"image": "img", "replicas": ""},
                    network_options={"control-port": "12345"},
                    port_map_add=[{"port": "80"}],
                    port_map_remove=["B-port-map-443"],
                    storage_map_add=[{"source-dir": "/a", "target-dir": "/b"}],
                    storage_map_remove=["B-storage-map", "B-storage-map-1"],
                    meta_attributes={"target-role": "Stopped"},
                    force_options=True,
                ),
            ),
        )

    def test_parse_error(self):
        ctf.run(
            "resource bundle update B port-map port=80",
            exit_code=1,
            stderr=(
                "Error: When using 'port-map' you must specify either 'add' "
                "and options or either of 'delete' or 'remove' and id(s)\n"
            ),
        )

    def test_lib_error(self):
        lib_reports = [
            reports.ReportItem.error(
                reports.messages.IdNotFound("B", ["bundle"]),
            )
        ]
        ctf.run(
            "resource bundle update B",
            ctf.LibCallSpec(
                self.lib_cmd,
                ("B",),
                _update_kwargs(),
                raises=LibraryError(),
                reports=lib_reports,
            ),
            exit_code=1,
            stderr=ctf.prepare_stderr_reports(
                lib_reports, additional_error=True
            ),
        )
