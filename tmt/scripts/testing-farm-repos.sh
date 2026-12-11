#!/bin/bash
# Prepare steps of the tmt plans, see the prepare: section in tmt/plans.fmf.
# Run from the root of the checked out tree on RHEL and CentOS Stream
# guests. Enable or disable testing-farm rpm repositories: the tag
# repositories may contain packages of different versions than we want,
# the HighAvailability repository is required for building pcs.
# Usage: testing-farm-repos.sh <enable|disable>

action="$1"

case "$action" in
  disable)
    repos=(
      "testing-farm-tag-repository"
      "testing-farm-tag-repository-mainline"
      "testing-farm-tag-repository-z-stream"
    )
    filter="enabled"
    ;;
  enable)
    repos=(
      "rhel-HighAvailability"
      "highavailability"
    )
    filter="disabled"
    ;;
  *)
    echo "Usage: $0 <enable|disable>" >&2
    exit 1
    ;;
esac

for repo in "${repos[@]}"; do
  if dnf repolist "--$filter" -v | grep "^Repo-id\s*:\s*${repo}$"; then
    dnf config-manager "--$action" "$repo"
  fi
done
