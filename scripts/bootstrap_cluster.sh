#!/usr/bin/env bash
# Crea el clúster kind, instala Argo CD y registra la aplicación raíz (app of apps).
# A partir de aquí, TODO cambio en los ambientes ocurre vía Git (pull request) y Argo CD lo sincroniza.
#   Requisitos: docker (o colima), kind, kubectl, argocd (brew install kind kubectl argocd)
#   Uso: bash scripts/bootstrap_cluster.sh
set -euo pipefail
ARGOCD_VERSION="${ARGOCD_VERSION:-v3.6.3}"
cd "$(dirname "$0")/.."

if ! kind get clusters | grep -qx acn; then
  kind create cluster --config k8s/kind-config.yaml --wait 120s
fi
kubectl config use-context kind-acn

kubectl create namespace argocd --dry-run=client -o yaml | kubectl apply -f -
kubectl apply -n argocd --server-side --force-conflicts \
  -f "https://raw.githubusercontent.com/argoproj/argo-cd/${ARGOCD_VERSION}/manifests/install.yaml"
kubectl -n argocd rollout status deploy/argocd-server --timeout=300s
kubectl -n argocd rollout status deploy/argocd-repo-server --timeout=300s

kubectl apply -f argocd/root-app.yaml
echo
echo "Argo CD listo. Contraseña inicial de admin:"
kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath='{.data.password}' | base64 -d; echo
echo "UI:        kubectl -n argocd port-forward svc/argocd-server 8443:443   -> https://localhost:8443"
echo "Staging:   kubectl -n acn-staging port-forward svc/acn 8001:8000         -> http://localhost:8001"
echo "Prod:      kubectl -n acn-prod port-forward svc/acn 8002:8000            -> http://localhost:8002"
echo "Grafana:   kubectl -n monitoring port-forward svc/grafana 3000:3000      -> http://localhost:3000"
echo "Prometheus kubectl -n monitoring port-forward svc/prometheus 9090:9090   -> http://localhost:9090"
