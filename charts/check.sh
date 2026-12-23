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
