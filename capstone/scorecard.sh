#!/usr/bin/env bash
# Lab 100: the capstone scorecard. One read-only check per pillar of the sovereign platform.
# Usage (on sovereign-01, from the project folder): bash capstone/scorecard.sh
set -uo pipefail
cd "$(dirname "$0")/.."
EU_IP=$(ip -4 -o addr show scope global | awk '{print $4}' | cut -d/ -f1 | head -1)
US=$HOME/.kube/sovereign-us.config
KARMADA=$HOME/.kube/karmada.config
PASS=0; TOTAL=0

check() {  # check "<what>" <command...>: PASS if the command succeeds
  local what=$1; shift
  TOTAL=$((TOTAL + 1))
  if "$@" >/dev/null 2>&1; then
    PASS=$((PASS + 1)); printf '  PASS  %s\n' "$what"
  else
    printf '  FAIL  %s\n' "$what"
  fi
}

two_regions()  { [ "$(kubectl --kubeconfig "$KARMADA" get clusters --no-headers | grep -c ' True ')" -eq 2 ]; }
residency()    { kubectl get cm eu-customer-ledger-index -n meridian-portal &&
                 ! kubectl --kubeconfig "$US" get cm eu-customer-ledger-index -n meridian-portal; }
global_name()  { dig @"$EU_IP" -p 30053 portal.global.meridian.local +short | grep -qx "$EU_IP"; }
tunnel()       { ping -c 1 -W 2 10.99.0.2; }
ai_act()       { kubectl get deployments,statefulsets,rollouts.argoproj.io -A -o json |
                   python3 compliance/ai-act/register.py; }
agent_answer() { kubectl exec -n ai-agents deploy/agent-gateway -c agent-gateway -- python -c '
import json, urllib.request
req = urllib.request.Request("http://localhost:8080/ask",
    json.dumps({"question": "How much is 100 EUR in USD?", "max_steps": 4}).encode(),
    {"Content-Type": "application/json", "X-Agent-Id": "capstone"})
answer = json.load(urllib.request.urlopen(req, timeout=180))["answer"]
assert answer, "empty answer"'; }
attested()     { kubectl exec -n ai-serving deploy/attested-inference -c scorer -- python -c '
import json, urllib.request
assert json.load(urllib.request.urlopen("http://localhost:8080/healthz", timeout=10))["status"] == "ok"'; }
vector_db()    { [ "$(kubectl get pods -n ai-data --no-headers | grep '^milvus' | grep -vc ' Running ')" -eq 0 ] &&
                 [ "$(kubectl get pods -n ai-data --no-headers | grep -c '^milvus')" -gt 0 ]; }
model_up()     { kubectl get --raw '/api/v1/namespaces/observability/services/kube-prometheus-stack-prometheus:9090/proxy/api/v1/query?query=up%7Bnamespace%3D%22ai-serving%22%2Cjob%3D~%22.%2Avllm.%2A%22%7D' |
                   grep -q '"value":\[[^]]*,"1"\]'; }

echo "Meridian Bank sovereign platform: capstone scorecard"
check "two regions joined under one federation (Lab 91)"              two_regions
check "EU-only data exists in the EU and not in the US (Labs 70, 91)" residency
check "global name answered by the EU region (Lab 97)"                global_name
check "encrypted tunnel between the regions (Lab 95)"                 tunnel
check "every AI workload declares its EU AI Act tier (Lab 92)"        ai_act
check "an agent answers through the gateway and vLLM (Labs 73-80)"    agent_answer
check "attested inference holds its model key (Labs 55-58)"           attested
check "vector archive (Milvus) is running (Lab 62)"                   vector_db
check "Prometheus sees the model server up (Lab 81)"                  model_up
echo "Score: ${PASS}/${TOTAL}"
[ "$PASS" -eq "$TOTAL" ]
