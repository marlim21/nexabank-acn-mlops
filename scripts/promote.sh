#!/usr/bin/env bash
# Abre un pull request que promueve a PRODUCCIÓN la imagen que hoy corre en STAGING.
# La promoción se hace efectiva solo cuando el PR se revisa y se fusiona; Argo CD sincroniza.
#   Uso: bash scripts/promote.sh            (toma el tag actual de staging)
#        bash scripts/promote.sh sha-abc1234 (tag explícito)
set -euo pipefail
cd "$(dirname "$0")/.."
git fetch -q origin main
TAG="${1:-$(git show origin/main:k8s/overlays/staging/kustomization.yaml | sed -n -E 's/ *newTag: *//p')}"
CURRENT="$(git show origin/main:k8s/overlays/prod/kustomization.yaml | sed -n -E 's/ *newTag: *//p')"
[ "$TAG" = "$CURRENT" ] && { echo "Producción ya usa $TAG"; exit 0; }
BRANCH="promote/prod-$TAG"
git switch -c "$BRANCH" origin/main
sed -i.bak -E "s|(newTag: ).*|\1$TAG|" k8s/overlays/prod/kustomization.yaml && rm k8s/overlays/prod/kustomization.yaml.bak
git commit -qam "deploy(prod): promover imagen $TAG (antes $CURRENT)"
git push -q -u origin "$BRANCH"
gh pr create --base main --head "$BRANCH" --title "deploy(prod): promover $TAG a producción" --body "## Promoción a producción
| | Tag |
|---|---|
| Actual en producción | \`$CURRENT\` |
| Propuesto (validado en staging) | \`$TAG\` |

### Checklist de aprobación
- [ ] CI en verde para este PR (pruebas, quality gate, imagen)
- [ ] Staging *Synced/Healthy* en Argo CD con \`$TAG\`
- [ ] Smoke test en staging: \`/health\` 200 y \`/api/v1/suggest\` responde
- [ ] Sin alertas activas en Grafana/Prometheus para staging

**Rollback:** \`git revert\` del merge de este PR; Argo CD vuelve a \`$CURRENT\`."
