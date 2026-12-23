{{/* Everything's name: innby-arena in a release called innby. */}}
{{- define "innby-arena.fullname" -}}
{{- if .Values.fullnameOverride }}
{{- .Values.fullnameOverride | trunc 63 | trimSuffix "-" }}
{{- else if contains "arena" .Release.Name }}
{{- .Release.Name | trunc 63 | trimSuffix "-" }}
{{- else }}
{{- printf "%s-arena" .Release.Name | trunc 63 | trimSuffix "-" }}
{{- end }}
{{- end }}

{{/* What the pods are known by. Innby's chart lets in those with these labels, so they
don't go by .Chart.Name, which is another where this is part of a chart. */}}
{{- define "innby-arena.selectorLabels" -}}
app.kubernetes.io/name: innby-arena
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end }}

{{- define "innby-arena.labels" -}}
helm.sh/chart: {{ printf "innby-arena-%s" .Chart.Version | replace "+" "_" }}
{{ include "innby-arena.selectorLabels" . }}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
app.kubernetes.io/part-of: innby
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- end }}

{{- define "innby-arena.image" -}}
{{- $image := .Values.image }}
{{- if $image.digest }}
{{- printf "%s@%s" $image.repository $image.digest }}
{{- else }}
{{- printf "%s:%s" $image.repository (default (printf "v%s" .Chart.AppVersion) $image.tag) }}
{{- end }}
{{- end }}

{{/* The hostname guests reach it at. */}}
{{- define "innby-arena.hostname" -}}
{{- (urlParse (required "url: where guests reach the game, a hostname of its own, e.g. https://arena.example.com" .Values.url)).hostname }}
{{- end }}

{{/* Innby's internal API: as part of its chart, the Service that makes, by the name it has
in a release called this unless its names are overridden. */}}
{{- define "innby-arena.internalUrl" -}}
{{- if .Values.internalUrl }}
{{- trimSuffix "/" .Values.internalUrl }}
{{- else if .Chart.IsRoot }}
{{- fail "internalUrl: Innby's internal API, which takes the scores, e.g. http://innby-internal:8083" }}
{{- else }}
{{- $innby := ternary .Release.Name (printf "%s-innby" .Release.Name) (contains "innby" .Release.Name) }}
{{- printf "http://%s-internal:8083" ($innby | trunc 63 | trimSuffix "-") }}
{{- end }}
{{- end }}
