#!/bin/bash
set -euo pipefail

cd "$(dirname "$0")/.."

IMAGE=$(kubectl get pod "$(hostname)" \
    -o jsonpath='{.spec.containers[0].image}')

echo "Using image: $IMAGE"

kubectl create configmap world-economics-verifier \
    --from-file=verify.py=src/verify.py \
    --dry-run=client -o yaml | kubectl apply -f -

aws configure export-credentials --format process | python -c '
import json, sys, os, subprocess
c = json.load(sys.stdin)
print("AWS_ACCESS_KEY_ID=" + c["AccessKeyId"])
print("AWS_SECRET_ACCESS_KEY=" + c["SecretAccessKey"])
if c.get("SessionToken"):
    print("AWS_SESSION_TOKEN=" + c["SessionToken"])
endpoint = (
    os.getenv("AWS_ENDPOINT_URL_S3")
    or os.getenv("AWS_ENDPOINT_URL")
    or os.getenv("AWS_S3_ENDPOINT")
    or subprocess.run(
        ["aws", "configure", "get", "endpoint_url"],
        capture_output=True, text=True
    ).stdout.strip()
)
if endpoint:
    if not endpoint.startswith(("https://", "http://")):
        endpoint = "https://" + endpoint
    print("AWS_ENDPOINT_URL=" + endpoint)
print("AWS_DEFAULT_REGION=us-east-1")
' | kubectl create secret generic world-economics-s3 \
    --from-env-file=/dev/stdin \
    --dry-run=client -o yaml | kubectl apply -f -

JOB=$(sed "s|__IMAGE__|$IMAGE|" k8s/verify-job.yaml \
    | kubectl create -f - -o name)

echo "$JOB"
kubectl wait --for=condition=complete --timeout=60s "$JOB"
kubectl logs "$JOB"

echo "$KUBERNETES_NAMESPACE"
date
kubectl get "$JOB"
