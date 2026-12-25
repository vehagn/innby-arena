#!/usr/bin/env bash
# Lints the chart and renders it with each values file in its ci/, checking the manifests
# against the Kubernetes schemas, and the Gateway API's and Cilium's from the CRDs catalog.
# Settings that can't work must stop the render.
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
chart=innby-arena
for values in "$chart"/ci/*.yaml; do
  helm lint --strict --quiet "$chart" --values "$values"
  helm template innby "$chart" --values "$values" \
    | kubeconform -strict -summary -kubernetes-version 1.35.0 \
        -schema-location default \
        -schema-location 'https://raw.githubusercontent.com/datreeio/CRDs-catalog/main/{{.Group}}/{{.ResourceKind}}_{{.ResourceAPIVersion}}.json'
done
fails() {
  if helm template innby "$chart" --values "$chart/ci/minimal-values.yaml" "$@" >/dev/null 2>&1; then
    echo "expected the chart to refuse: $*" >&2
    exit 1
  fi
}
fails --set url=
fails --set url=https://example.com/arena
fails --set internalUrl=
fails --set key.value=
fails --set matches=0
fails --set httpRoute.enabled=true
fails --set httpRout.enabled=true
fails --set ciliumNetworkPolicy.enabled=true --set ciliumNetworkPolicy.ingressFromEntities=null
echo "The chart refuses the settings that can't work."
# As part of another chart, the way Innby's has it, that one renders the Deployment, with an
# init container that works the key out, unless the key is given.
parent="$(mktemp -d)"
trap 'rm -rf "$parent"' EXIT
mkdir -p "$parent/charts" "$parent/templates"
cp -R "$chart" "$parent/charts/"
printf 'apiVersion: v2\nname: innby\nversion: 0.0.0\n' > "$parent/Chart.yaml"
cat > "$parent/templates/arena.yaml" <<'EOF'
{{- include "innby-arena.deployment" (dict "arena" (index .Subcharts "innby-arena")
      "keyInit" "- name: game-keys\n  image: innby" "linkKey" "link") }}
EOF
part_of() { helm template innby "$parent" --set innby-arena.url=https://arena.example.com "$@"; }
expect() {
  [[ "$(grep -cE "$2" <<< "$3" || true)" == "$1" ]] \
    || { echo "expected $1 of '$2' as part of Innby's chart" >&2; exit 1; }
}
rendered="$(part_of)"
kubeconform -strict -kubernetes-version 1.35.0 <<< "$rendered"
expect 1 '^kind: Deployment$' "$rendered"
expect 0 '^kind: Secret$' "$rendered"
expect 1 'name: game-keys$' "$rendered"
expect 1 'name: INNBY_GAME_KEYS_DIR, value: /keys ' "$rendered"
expect 0 'name: INNBY_GAME_KEY_ARENA$' "$rendered"
rendered="$(part_of --set innby-arena.key.existingSecret=keys)"
expect 1 '^kind: Deployment$' "$rendered"
expect 0 'game-keys|INNBY_GAME_KEYS_DIR' "$rendered"
expect 1 'name: INNBY_GAME_KEY_ARENA$' "$rendered"
echo "As part of Innby's chart, its key is worked out, unless it's given."
# Kustomize, from 5.8 on, leaves it to a chart to say what namespace its resources are in,
# and one that doesn't say lands wherever Argo CD puts the rest.
for values in "$chart"/ci/*.yaml; do
  adrift="$(helm template innby "$chart" --namespace party --values "$values" \
    | perl -0777 -ne 'for (split /^---\n/m) {
        next unless /^kind: (.*)/m;
        print " $1" unless /^metadata:\n  name: .*\n  namespace: "party"$/m;
      }')"
  [[ -z "$adrift" ]] || { echo "expected the release's namespace, with $values, on:$adrift" >&2; exit 1; }
done
echo "The chart's resources are all in the release's namespace."
