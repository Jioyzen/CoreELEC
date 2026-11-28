#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail

state=${1:?release staging directory required}
branches=(sei500-8822cs jiefu-bu-8822cs jiefu-nu-8822bs)
recipe=projects/Amlogic-ce/packages/tools/u-boot-tools/package.mk
original=$(git rev-parse HEAD)
trap 'git switch --detach "$original"' EXIT

# The release and all tested branch tips come from a single fetch.
refs=()
for branch in "${branches[@]}"; do
  refs+=("refs/heads/${branch}:refs/remotes/origin/${branch}")
done
git fetch --no-tags origin "${refs[@]}"

upstream=
if [ "${SYNC_UPSTREAM}" = true ]; then
  git fetch --no-tags https://github.com/CoreELEC/CoreELEC.git coreelec-22
  upstream=$(git rev-parse FETCH_HEAD)
fi
printf '%s\n' "$upstream" > "$state/upstream"

merge_upstream() {
  local conflict
  if git merge-base --is-ancestor "$upstream" HEAD; then
    return
  fi
  if ! git merge --no-ff --no-commit "$upstream"; then
    conflict=$(git diff --name-only --diff-filter=U)
    # The fork pins the official U-Boot 2016.03 tarball. Keep that pin
    # when the only difference is where the same version is downloaded.
    if [ "$conflict" = "$recipe" ] &&
       git show ":2:$recipe" | grep -qx 'PKG_VERSION="2016.03"' &&
       diff -q <(git show ":2:$recipe" | sed '/^PKG_\(SHA256\|SITE\|URL\)=/d') \
               <(git show ":3:$recipe" | sed '/^PKG_\(SHA256\|SITE\|URL\)=/d'); then
      git checkout --ours -- "$recipe"
      git add "$recipe"
    else
      git merge --abort
      echo "::error::Upstream merge conflicts on $branch: $conflict"
      return 1
    fi
  fi
  # Workflows are maintained on the fork and run with repository write access.
  if ! git diff --cached --quiet -- .github/workflows; then
    git restore --source=HEAD --staged --worktree -- .github/workflows
  fi
  git -c user.name='S905X2 build bot' -c user.email='s905x2-build@users.noreply.github.com' \
    commit -m "Merge official CoreELEC coreelec-22 into $branch"
}

: > "$state/sources.tsv"
for branch in "${branches[@]}"; do
  before=$(git rev-parse "refs/remotes/origin/$branch")
  git switch --detach "$before"
  if [ -n "$upstream" ]; then
    merge_upstream
  fi
  printf '%s\t%s\t%s\n' "$branch" "$before" "$(git rev-parse HEAD)" >> "$state/sources.tsv"
done

while IFS=$'\t' read -r branch before candidate; do
  git switch --detach "$candidate"
  (
    if [ "$branch" = sei500-8822cs ]; then
      . "${XDG_CONFIG_HOME:-$HOME/.config}/coreelec-s905x2/build.env"
      export TARGET_DIR="$BUILD_DIR/target"
      ./tools/media/build.sh
      output="$TARGET_DIR/s905x2-media-release"
    else
      . tools/jiefu/env.sh
      ./tools/jiefu/build.sh
      output="$TARGET_DIR/jiefu-release"
    fi
    cp -a "$output" "$state/$branch"
  )
done < "$state/sources.tsv"
