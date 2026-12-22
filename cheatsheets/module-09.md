# Module 9 Cheat Sheet: Observability, Resilience & FinOps

[![A control room at night. At the back, from left to right: a tall recorder with needles and a paper roll, a wall with four screens, and a large cost meter. In front: a board with a parcel's journey, a desk with a red phone, a red lamp and the night porter, an open service book on a stand, and a fire drill lever with a bell.](maps/module-09.png)](https://baytalhikmah2026.github.io/sovereign-ai-infrastructure-labs/cheatsheets/module-09.html)

For eight modules you built things. Now you watch over them. 📺 In this module you built the control room: needles that never sleep, a wall of screens, a red phone, and a night porter who knows the binder by heart. You even pulled the fire alarm yourself, just to see who comes running. [Open the interactive page](https://baytalhikmah2026.github.io/sovereign-ai-infrastructure-labs/cheatsheets/module-09.html).

| Number | In the picture | In your project | What it does | Lab |
|---|---|---|---|---|
| 1 | The parcel's journey | Jaeger | OpenTelemetry follows one question through every room, and Jaeger draws its journey. The longest bar shows where the time went. If the tracing breaks, customers still get their answer. | Lab 83 |
| 2 | The needles | Prometheus | It reads the model, the gateway, the nodes and the GPUs every few seconds, and remembers three days. It also checks your alert rules. | Lab 81 |
| 3 | The wall of screens | Grafana | Four dashboards of your own: GPU fleet, latency, cost and DORA. They are files in Git, so nobody can bend them by hand. | Lab 82 |
| 4 | The red phone and the porter | Alertmanager and runbook bot | The phone rings, the porter opens the binder. They may restart one thing, the model server. For everything else they write a note. | Lab 89 |
| 5 | The meter | OpenCost | It adds up what each team reserves, with your own prices. One GPU-hour costs about as much as 30 vCPU-hours, busy or not. | Labs 85 and 87 |
| 6 | The fire drill | Chaos Mesh | You break one small thing on purpose, for three minutes, and watch. First you write down what you expect. | Lab 88 |
| 7 | The service book | The DORA report | On the first of every month it writes a PDF: how long the services were up, what went wrong, and how fast you were back. | Lab 90 |

## ⌨️ Commands you used

Run these inside `sovereign-01`, from `~/sovereign-ai`. Jaeger and OpenCost nap after Lab 90. To wake them: `replicas: 1` in `observability/tracing/jaeger.yaml`, and the line `- opencost.yaml` back in the Flux list. Fill in the gaps, such as `NN`.

| Command | What it does |
|---|---|
| `kubectl port-forward -n observability svc/kube-prometheus-stack-prometheus 9090:9090` | The line to Prometheus. Leave it open in a second terminal |
| `q() { curl -s localhost:9090/api/v1/query --data-urlencode "query=$1" \| jq -r '.data.result[] \| "\(.metric) \(.value[1])"'; }` | A small helper: from now on, `q` asks Prometheus. Paste it in every new terminal |
| `q 'up{namespace="ai-serving", service="vllm"}'` | Can Prometheus see the model? You want `1` |
| `q 'histogram_quantile(0.95, sum by (le) (rate(vllm:time_to_first_token_seconds_bucket[10m])))'` | How long do 95 of 100 customers wait for the first word, in seconds? |
| `curl -s localhost:9090/api/v1/rules \| jq -r '.data.groups[] \| select(.name \| test("model-serving\|agents\|gpu")) \| .rules[] \| "\(.name) \(.state)"'` | Your four alarms: `inactive`, `pending` or `firing`? |
| `kubectl port-forward -n ai-agents svc/runbook-bot 8082:80 &` then `curl -s localhost:8082/incidents \| jq '.[0]'` | The porter's last entry. The first line opens the way there |
| `kubectl apply -f chaos/experiments/model-network-delay.yaml` then `kubectl describe networkchaos model-network-delay -n ai-serving \| tail -15` then `kubectl delete -f chaos/experiments/model-network-delay.yaml` | A drill: slows the road to the model / did it hit anything? / ends it |
| `kubectl apply -k training/leakhunt` then `kubectl logs -n ai-training -l app=leak-hunt --tail=40` | Hunts a memory leak and shows the line that holds on |
| `kubectl get nodepools` then `kubectl get nodeclaims` | Which machines did Karpenter rent? Spot first, on-demand for the critical work |
| `kubectl create job --from=cronjob/dora-report dora-report-now -n observability` then `kubectl logs -n observability job/dora-report-now` | Writes the DORA report now, not on the first of the month |
| `git tag lab-NN` then `git push gitea main --tags` | Saves a checkpoint, on your machine and on Gitea |

## 🔑 Key words

| Word | Meaning |
|---|---|
| Metric | A number with a name, read again and again |
| Counter, gauge | Only goes up / goes up and down |
| PromQL | The language you ask Prometheus in |
| Alert rule, `for` | A condition / how long it must be true before it counts |
| Trace, span | One question's whole journey / one step of it |
| Memory leak | Memory that is taken and never given back |
| Spot, on-demand | Cheap, but it can be taken away / full price, and it stays |
| Recording rule | A long question, asked every minute and saved under a short name |
| Showback | Showing each team what it costs |
| Steady state, blast radius | What healthy looks like / how much a drill may touch |
| Runbook, cooldown | The steps for an alarm / the wait before the next try |
| MTTR | How long it takes, on average, until you are back |
| DORA | The EU's rules for keeping a bank's systems running |

## 🩺 Common errors and their fixes

| You see | Why | Fix |
|---|---|---|
| The cost screens say `No data` | OpenCost has been napping since Lab 90 | Put `- opencost.yaml` back into the Flux list and push (Labs 85 and 90) |
| Jaeger doesn't open, or it is empty | It naps too, and it keeps traces in memory only | `replicas: 1` in `jaeger.yaml`. The old traces are gone (Labs 83 and 90) |
| `ModelServerDown`, but the model answers | Prometheus can't get in. The door is closed | `flux reconcile kustomization network` (Labs 81 and 89) |
| One panel says `No data`, without an error | The metric's name is wrong, or nobody sends it | Paste the query into Explore first (Lab 82) |
| A Pod ends with `OOMKilled`, code 137 | It used more memory than its limit. Perhaps it leaks | Run the leak hunt before you raise the limit (Lab 84) |
| The phone rings, but no note arrives | The two `runbook-bot-token` Secrets are different | Create both again, from the same value (Lab 89) |
| A critical GPU Pod stays `Pending` | The on-demand pool is at its limit of 2 GPUs | Raise the limit on purpose, in `gpu-pools.yaml` (Lab 86) |

## 💼 Interview questions

1. **"Metrics, logs and traces: when do you use which?"** "Metrics tell me that something is slow. A trace shows me where in the request the time went. The log of that service tells me why. I start with the metric and work my way down." (Labs 81 to 83)
2. **"What does an answer from your language model cost?"** "I take the hourly cost of the server and divide it by the tokens it handled in that hour. A busy server is cheap per token. An idle one costs the same and earns nothing, so I look at utilisation first." (Lab 87)
3. **"Which incidents would you let a bot fix?"** "Only those where the diagnosis is certain and the fix is harmless. Mine may restart one Deployment, once in ten minutes, and it always writes down what it did. I have seen it restart a healthy model because of a closed door." (Lab 89)
4. **"How do you know that your platform survives a failure?"** "I try it. I write down what I expect, break one small thing for a few minutes, and compare. I also check that the experiment really hit something." (Lab 88)

## 📺 What you built, lab by lab

| Lab | What you added |
|---|---|
| 81 | Prometheus sees the model and the agents |
| 82 | Dashboards that live in Git |
| 83 | One question, followed from room to room |
| 84 | A memory leak, caught on its line |
| 85 | A bill for every team |
| 86 | Cheap GPUs for batch, safe ones for the critical work |
| 87 | The price of 1,000 tokens |
| 88 | Three fire drills, and one that hit nobody |
| 89 | A porter who answers the red phone |
| 90 | A report for the regulator, every month |

## 📁 Your project folder

| Folder | What is in it |
|---|---|
| `observability/` | rules, dashboards, monitors, tracing, reports |
| `chaos/experiments/` | three drills, each with its expectation |
| `apps/runbook-bot/` | the porter and the binder |
| `training/leakhunt/` | the leaky worker |

Fell behind, or something got tangled? No stress: [snapshot lab-90 on GitHub](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-90).

## 👉 Next: Module 10, Sovereign Deployment & Decentralized Research

One bank, one building, and you see everything in it. In Module 10 the bank crosses the ocean: a second cluster, one set of rules, and a cable in between. Lab 91 opens the US branch 🌍
