image := env("ARENA_IMAGE", "ghcr.io/vehagn/innby-arena")
# The container engine for `just image`, e.g. ENGINE=podman.
engine := env("ENGINE", "docker")

[private]
default:
    @just --list

# The first time downloads about 1 GB and takes some minutes. It needs Linux and the tools
# build/build.sh names; README.md has a line for those without.
[doc("Build the game into dist/")]
build work="work":
    @bash build/build.sh "{{ work }}"

[doc("Run the tests; with dist/ there, on a real match too")]
test:
    node --test test/*.test.js

[doc("Lint and render the Helm chart, and check its manifests")]
chart:
    @bash charts/check.sh

# With an Innby from `just up`, set INNBY_GAME_KEY_ARENA too: `innby game-key arena` there.
[doc("Serve the game on :8084")]
serve:
    node server/serve.js

[doc("Build the image for this machine, from dist/")]
image tag="dev":
    {{ engine }} build --file Containerfile --tag "{{ image }}:{{ tag }}" .

# Bumps the chart and README.md if needed, and tags v<version> (signed). The tag's message is
# the release's notes: the changes since the last release, a line a commit, opened in your
# editor to tidy. Then asks whether to publish it.
[doc("Release a version, e.g. `just release 0.2.0`")]
release version:
    #!/usr/bin/env bash
    set -euo pipefail
    version="{{ trim_start_match(version, "v") }}"
    tag="v$version"
    chart=charts/innby-arena/Chart.yaml
    [[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+(-[0-9A-Za-z.-]+)?$ ]] \
      || { echo "not a version: $version (want e.g. 0.2.0)" >&2; exit 1; }
    [[ "$(git branch --show-current)" == main ]] || { echo "check out main first" >&2; exit 1; }
    [[ -z "$(git status --porcelain)" ]] || { echo "commit or stash your changes first" >&2; exit 1; }
    gh auth status >/dev/null 2>&1 || { echo "log in first: gh auth login" >&2; exit 1; }
    git fetch --quiet --tags origin main
    git merge-base --is-ancestor origin/main HEAD || { echo "main is behind origin/main" >&2; exit 1; }
    ! git rev-parse --quiet --verify "refs/tags/$tag" >/dev/null || { echo "$tag already exists" >&2; exit 1; }
    current=$(sed -n 's/^version: //p' "$chart")
    if [[ "$current" != "$version" ]]; then
      # GNU's sed and macOS's only agree on -i with a suffix for the backup.
      sed -i.bak -e "s/^version: .*/version: $version/" \
        -e "s/^appVersion: .*/appVersion: \"$version\"/" "$chart"
      # The version README.md says to install.
      sed -i.bak -e "s/--version [0-9][^ ]*/--version $version/" README.md
      rm "$chart.bak" README.md.bak
      git commit --quiet --message "Release $tag" -- "$chart" README.md
      echo "Bumped $current → $version"
    fi
    # What changed since the last release, oldest first, without the commits that only
    # bumped a version.
    notes=$(mktemp) && trap 'rm -f "$notes"' EXIT
    previous=$(git describe --tags --abbrev=0 --match 'v*' 2>/dev/null || true)
    {
      echo "Arena $version"
      echo
      echo "## Changes${previous:+ since $previous}"
      echo
      git log --reverse --no-merges --format='- %s' ${previous:+"$previous.."}HEAD \
        | grep -v '^- Release v' || echo "- Nothing but the version."
    } > "$notes"
    # `--cleanup=verbatim` keeps the headings, whose # git would take for a comment.
    git tag --sign --edit --cleanup=verbatim --file "$notes" "$tag"
    git --no-pager log --oneline --decorate -1
    read -rp "Push main and $tag to origin, and make the GitHub release? [y/N] " answer
    if [[ "$answer" == [yY] ]]; then
      just publish "$version"
    else
      echo "Not published. Later: just publish $version"
    fi

# Pushes main and the tag `just release` made, from which CI publishes the image and the
# chart, and makes the GitHub release from the tag's notes. Can be run again if it fails.
[private]
publish version:
    #!/usr/bin/env bash
    set -euo pipefail
    version="{{ trim_start_match(version, "v") }}"
    tag="v$version"
    git push --atomic origin main "$tag"
    flags=(--verify-tag --title "Arena $version" --notes-file -)
    # A version like 1.0.0-rc.1 is a pre-release.
    if [[ "$version" == *-* ]]; then flags+=(--prerelease); fi
    # The message without its first line, the title, and without the signature.
    git for-each-ref "refs/tags/$tag" --format='%(contents:body)' | gh release create "$tag" "${flags[@]}"
    echo "CI now builds and publishes the image and the chart: gh run watch"
