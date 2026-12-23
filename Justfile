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
