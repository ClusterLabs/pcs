#!/bin/bash
# Test /python_smoke_tests in tmt/tests.fmf, see the test definition there.
# Run from the root of the checked out tree after the rpm_build test put
# the built pcs rpm into $TMT_PLAN_DATA. Install the rpm, start pcsd and
# run the pcs smoke tests against it.

set -eux

# tmt sets TMT_PLAN_DATA, TMT_TEST_DATA and COMPOSE_NAME; when running
# the script manually from the repository without tmt, read the data
# from /tmp (where rpm_build.sh puts it) and use a neutral compose name
TMT_PLAN_DATA="${TMT_PLAN_DATA:-/tmp/pcs-tmt-data/plan}"
TMT_TEST_DATA="${TMT_TEST_DATA:-/tmp/pcs-tmt-data/test}"
COMPOSE_NAME="${COMPOSE_NAME:-local}"
# tmt creates the data directories, create them when they do not exist
mkdir -p "$TMT_PLAN_DATA" "$TMT_TEST_DATA"

dnf install -y \
  "$TMT_PLAN_DATA"/rpms/pcs-*"${COMPOSE_NAME}"*"$(rpm -E %{dist})."*.rpm
# rm -rf pcs pcsd pcs_bundled - to make sure we are testing installed
# packages and not sources
rm -rf pcs pcsd pcs_bundled
sed -n -i "s/^PCSD_DEBUG=.*/PCSD_DEBUG=true/p" /etc/sysconfig/pcsd
systemctl start pcsd
sleep 2

# the smoke tests failure must not stop the script - pcsd logs are
# collected below and the failure is reported as the exit code
set +e
exit_code=0
pcs_test/smoke.sh || exit_code=$?
set -e

mkdir -p "$TMT_PLAN_DATA/var/log" "$TMT_TEST_DATA/var/log"
cp -rv /var/log/pcsd "$TMT_PLAN_DATA"/var/log
cp -rv /var/log/pcsd "$TMT_TEST_DATA"/var/log
exit "$exit_code"
