#!/bin/bash
# Test /rpm_build in tmt/tests.fmf, see the test definition there.
# Run from the root of the checked out tree after the autotools_rpmbuild
# test configured the tree and built pcs. Build a pcs rpm package and
# copy it into $TMT_PLAN_DATA (from where it is imported into the testing
# farm artifacts) and $TMT_TEST_DATA (from where the following tests in
# the plan can access it).

set -eux

# tmt sets TMT_PLAN_DATA, TMT_TEST_DATA and COMPOSE_NAME; when running
# the script manually from the repository without tmt, put the data into
# /tmp and use a neutral compose name in rpm names
TMT_PLAN_DATA="${TMT_PLAN_DATA:-/tmp/pcs-tmt-data/plan}"
TMT_TEST_DATA="${TMT_TEST_DATA:-/tmp/pcs-tmt-data/test}"
COMPOSE_NAME="${COMPOSE_NAME:-local}"
# tmt creates the data directories, create them when they do not exist
mkdir -p "$TMT_PLAN_DATA" "$TMT_TEST_DATA"

# Pass SPEC_CONFIGURE_BUNDLE_OPTIONS to make when it is set in the plan
# environment, so each plan builds rpms with its own bundling options.
bundle_options=""
if [ -n "${SPEC_CONFIGURE_BUNDLE_OPTIONS+x}" ]; then
  bundle_options="$SPEC_CONFIGURE_BUNDLE_OPTIONS"
fi

make CI_BRANCH="${COMPOSE_NAME}" rpm/pcs.spec ${bundle_options:+"SPEC_CONFIGURE_BUNDLE_OPTIONS=$bundle_options"}
dnf builddep -y rpm/pcs.spec
make CI_BRANCH="${COMPOSE_NAME}" rpm ${bundle_options:+"SPEC_CONFIGURE_BUNDLE_OPTIONS=$bundle_options"}

mkdir -p rpms
for rpm in $(find rpm -type f -name '*.rpm' -not -name '*.src.rpm'); do
  cp -v "$rpm" rpms
done
cp -rv rpms "$TMT_PLAN_DATA"
cp -rv rpms "$TMT_TEST_DATA"
