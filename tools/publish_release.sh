#!/bin/bash
# Called only by the gated GitHub Actions release job, after all targets pass.
set -euo pipefail
: "${TAG:?}" "${GITHUB_SHA:?}" "${GH_REPO:?}" "${RUNNER_TEMP:?}"
[[ "$TAG" =~ ^[0-9]{8}$ ]] || { echo 'Release tag must be DDMMYYYY' >&2; exit 1; }
assets_dir="${1:?Pass the directory containing the verified artifacts}"
cd "$assets_dir"
assets=(7zFM-linux-x86_64 7zFM-windows-x86_64.exe 7zFM-macos-x86_64.tar.gz 7zFM-macos-arm64.tar.gz)
files=()
for asset in "${assets[@]}"; do
  test -s "$asset"
  sha256sum -c "$asset.sha256"
  files+=("$asset" "$asset.sha256")
done
cat "${assets[@]/%/.sha256}" > SHA256SUMS
files+=(SHA256SUMS)
notes="$RUNNER_TEMP/7zfm-release-notes.md"
{
  echo "7zFM build: $TAG (Europe/Tallinn)."
  echo
  echo "Source commit: $GITHUB_SHA"
  echo "Build: https://github.com/$GH_REPO/actions/runs/$GITHUB_RUN_ID"
  echo
  echo 'All four build/test/package jobs passed. SHA-256 checksums are attached.'
  echo
  echo '- Linux x86_64: one static musl ELF; separate 7zG and data embedded.'
  echo '- Windows x86_64: one portable EXE.'
  echo '- macOS Intel: .app targeting 10.12; Apple Silicon: .app targeting 11.0.'
  echo
  echo 'Development bootstrap; full TASK.md parity is not complete. Windows still uses the original Win32 GUI. macOS apps are ad-hoc signed, not notarized; runtime tests execute on macOS 15, not the oldest deployment targets.'
  echo "Details: https://github.com/$GH_REPO/blob/$GITHUB_SHA/PLATFORM_SUPPORT.md"
} > "$notes"
# GitHub's default token cannot release an older workflow tree after main has
# changed. Publish only the current main; stale runs retain their CI artifacts.
head_commit=$(gh api "repos/$GH_REPO/commits/${GITHUB_REF_NAME:-main}" --jq .sha)
if [[ "$head_commit" != "$GITHUB_SHA" ]]; then
  echo 'A newer main commit exists; preserving artifacts and leaving publication to its workflow.'
  exit 0
fi
state="$RUNNER_TEMP/7zfm-release-state.json"
if gh release view "$TAG" --json isDraft,targetCommitish > "$state" 2> "$RUNNER_TEMP/7zfm-release-view.log"; then
  draft=$(python3 -c 'import json,sys; print(str(json.load(open(sys.argv[1]))["isDraft"]).lower())' "$state")
  if [[ "$draft" == false ]]; then
    echo "Release $TAG is already published; keeping its tag and assets."
    exit 0
  fi
  target=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["targetCommitish"])' "$state")
  [[ "$draft" == true && "$target" == "$GITHUB_SHA" ]] || {
    echo 'Existing draft belongs to another commit; rerun that commit to resume it.' >&2; exit 1;
  }
fi
# Never attach one commit's binaries to a different existing tag.
if tag_commit=$(gh api "repos/$GH_REPO/commits/$TAG" --jq .sha 2> "$RUNNER_TEMP/7zfm-release-tag.log"); then
  [[ "$tag_commit" == "$GITHUB_SHA" ]] || { echo 'Existing tag points to another commit; preserving it.' >&2; exit 1; }
fi
if ! test -s "$state"; then
  gh release create "$TAG" --target "$GITHUB_SHA" --title "$TAG" --notes-file "$notes" --draft
fi
# Published releases are never overwritten. A same-commit draft can resume an
# interrupted upload; it becomes public only after every asset upload succeeds.
gh release upload "$TAG" "${files[@]}" --clobber
gh release edit "$TAG" --title "$TAG" --notes-file "$notes" --draft=false --prerelease=false --latest
if [[ -n "${GITHUB_STEP_SUMMARY:-}" ]]; then
  echo "Published [$TAG](https://github.com/$GH_REPO/releases/tag/$TAG)." >> "$GITHUB_STEP_SUMMARY"
fi
