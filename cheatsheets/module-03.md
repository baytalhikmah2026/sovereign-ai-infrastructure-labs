# Module 3 Cheat Sheet: Accelerated Compute Fundamentals

[![A power plant. In the middle, behind a fence with a gate, stand two generators marked H100, each split in two, with a special socket between them. On the left are two generators of a second brand and a finance desk with two budget jars. On the right are a control room with four gauges and a yard with rental vans and a price list.](maps/module-03.png)](https://baytalhikmah2026.github.io/sovereign-ai-infrastructure-labs/cheatsheets/module-03.html)

The bank has its own power plant now. ⚡ Generators (GPUs), a gate only GPU jobs may pass, fair budgets, and a control room that sees who really uses the power. No card at home? Yours are simulators, and Kubernetes treats them the same way. [Open the interactive page](https://baytalhikmah2026.github.io/sovereign-ai-infrastructure-labs/cheatsheets/module-03.html).

| Number | In the picture | In your project | What it does | Lab |
|---|---|---|---|---|
| 1 | The generators and their board | nvidia.com/gpu | A device plugin counts the cards and hands them out. Each card is shared in halves, so two cards give 4 seats, the same as in your cluster on the no-GPU path. | Labs 22 and 23 |
| 2 | The special socket | NVIDIA runtime | A container sees no GPU by itself. The NVIDIA Container Toolkit passes the card in, for every Pod that asks with `runtimeClassName: nvidia`. | Lab 21 |
| 3 | The second brand | amd.com/gpu | Same work, different plug. A job names the resource it needs, and a label on the node says which brand lives there. | Lab 24 |
| 4 | The gate and the badge | Taint and toleration | The taint keeps ordinary Pods out. The toleration is the badge that lets a GPU job in, but it doesn't send the job there: that is what affinity does. | Lab 25 |
| 5 | The budget desk | ResourceQuota | Training may hold 3 GPUs, serving 1. So nobody can take them all on a Friday evening. A LimitRange fills in CPU and memory when a job forgets them. | Lab 26 |
| 6 | The control room | Prometheus and KEDA | Prometheus writes down every meter: a booked card at 0% is money wasted. KEDA reads the same numbers and calls in more GPU workers, up to 3. | Labs 27 and 29 |
| 7 | The van hire desk | Karpenter | No free seat in its pool? Karpenter orders the cheapest machine that fits, and sends it back about 30 seconds after it's empty. The vans are simulated by KWOK, so they cost nothing. | Labs 28 and 30 |

## ⌨️ Commands you used

The first row runs on your own computer, the rest inside `sovereign-01`, from `~/sovereign-ai`. With your own NVIDIA card (GPU path), your NVIDIA node is `sovereign-01` and the AMD cards are on `sovereign-02`. Fill in the gaps, such as `NN`.

| Command | What it does |
|---|---|
| `multipass start sovereign-01` then `multipass start sovereign-02` then `multipass shell sovereign-01` | On your own computer: starts both machines and steps into the first |
| `bash scripts/gpu-check.sh` | Driver, toolkit and runtime of this node in one report |
| `bash scripts/simulate-amd-gpu.sh sovereign-01 2` | No-GPU path: announces the two AMD cards again if a restart removed them |
| `kubectl describe node sovereign-02 \| grep -A 12 "Allocated resources" \| grep nvidia` | How many GPUs are taken right now? |
| `kubectl describe resourcequota training-budget -n ai-training \| grep nvidia` | How much of its budget does training use? |
| `kubectl describe pod <name> -n ai-training \| tail -3` | Why is this Pod waiting? The last event says it |
| `kubectl port-forward -n observability svc/kube-prometheus-stack-prometheus 9090:9090` | Opens Prometheus at `http://127.0.0.1:9090`, for your GPU queries |
| `kubectl get nodes -L karpenter.sh/capacity-type,type` | Real machines and rented ones, spot or on-demand |
| `kubectl drain kwok-spot-1 --ignore-daemonsets --delete-emptydir-data` then `kubectl uncordon kwok-spot-1` | Empties a node politely / opens it again |
| `kubectl get nodeclaims -w` | Watches Karpenter order machines and send them back |
| `git push gitea main` then `flux reconcile kustomization sovereign-eu --with-source` | Delivers your commits and asks Flux to look now |
| `git tag lab-NN` then `git push gitea main --tags` | Saves a checkpoint, on your machine and on Gitea |

## 🔑 Key words

| Word | Meaning |
|---|---|
| Driver / Container Toolkit | Lets the operating system use the card / passes the card into a container |
| Device plugin | Tells the node's kubelet how many GPUs there are and hands them out |
| NFD | Node Feature Discovery: labels each node with the hardware it finds. NVIDIA is `pci-10de` |
| Time-slicing / MIG | Jobs take turns on one card, no walls / one card cut into up to 7 parts with real walls |
| ROCm | AMD's answer to CUDA. Its resource is `amd.com/gpu` |
| Taint / toleration / affinity | Keep-out sign on a node / the badge / the directions to a node |
| ResourceQuota / LimitRange | A namespace's budget / default sizes for Pods that bring none |
| DCGM Exporter / ServiceMonitor | Publishes the GPU meters / tells Prometheus where to collect them |
| ScaledObject | KEDA's order: which Deployment, how many copies, which metric |
| Spot / on-demand | Cheap, but can be taken back at short notice / normal price, stays |
| PodDisruptionBudget | How many Pods must stay up while a node is emptied on purpose |
| NodePool / NodeClaim | Karpenter's shopping policy (`gpu-fleet`, at most 16 GPUs) / one machine it ordered |

## 🩺 Common errors and their fixes

| You see | Why | Fix |
|---|---|---|
| `Pending`: Insufficient `nvidia.com/gpu` | All seats are taken, or the job asks for more than one node has | Look for forgotten jobs with `kubectl get pods -n ai-training` (Labs 22 and 23) |
| `Pending`: untolerated taint | The Pod has no badge for that node | A GPU job gets the `nvidia.com/gpu` toleration; an ordinary app belongs on the other node (Lab 25) |
| A Deployment stops at `3/4` | The budget is used up, so the last Pod is never created | Read the events with `kubectl describe replicaset` (Lab 26) |
| The AMD cards are gone after a restart | They were announced by hand, and a restart can clear that | `bash scripts/simulate-amd-gpu.sh sovereign-01 2` (Lab 24) |
| Stuck in `ContainerCreating` with the `nvidia` runtime | That node has no NVIDIA toolkit | Run it on a node with GPUs, and compare with `bash scripts/gpu-check.sh` (Lab 21) |
| A GPU query suddenly returns nothing | Prometheus lost the target. A wrong label gives no error, only silence | Compare `kubectl get servicemonitors -A` with the labels of the Service (Lab 27) |
| `ImagePullBackOff` for an image from your own registry | The node doesn't know that zot speaks plain HTTP | Copy `cluster/registries.yaml` to the node and restart K3s (Lab 30) |

## 💼 Interview questions

1. **"How does a Pod get a GPU in Kubernetes?"** "The node needs the driver and the container toolkit, and a device plugin that announces the cards. Then the Pod asks for nvidia.com/gpu, and the scheduler finds a node with one free." (Labs 21 and 22)
2. **"Time-slicing or MIG?"** "Time-slicing works on almost any NVIDIA card, but there are no memory walls, so one greedy job can crash the others. MIG gives each job its own memory and compute, but only some data-center cards have it." (Lab 23)
3. **"What's the difference between a toleration and node affinity?"** "A toleration only allows a Pod onto a tainted node. Affinity sends it there. For GPU nodes I use both: the taint keeps the others out, the affinity brings my jobs in." (Lab 25)
4. **"How do you keep GPU costs under control?"** "First I measure: booked but idle cards show up in Prometheus. Then quotas per team, spot machines for jobs that can restart, and Karpenter with a hard limit, so empty nodes go away by themselves." (Labs 26 to 30)

## ⚡ What you built, lab by lab

| Lab | What you added |
|---|---|
| 21 | The NVIDIA toolkit on the node, and a GPU readiness report |
| 22 | GPUs that Kubernetes can count, real or simulated; the first GPU Pod |
| 23 | Shared cards: four jobs on two cards |
| 24 | Two simulated AMD cards, and jobs that go to the right brand |
| 25 | A taint on the GPU node, and badges for the jobs that belong there |
| 26 | GPU budgets: 3 for training, 1 for serving |
| 27 | Prometheus with GPU meters: busy, or only booked? |
| 28 | A simulated spot fleet, and a batch job that survives losing it |
| 29 | KEDA: more workers when the GPUs get busy |
| 30 | Karpenter, built from source, orders machines just in time |

## 📁 Your project folder

| Folder | What is in it |
|---|---|
| `platform/gpu/` | the GPU stack for both paths, and small test jobs |
| `platform/monitoring/` | Prometheus |
| `platform/karpenter/` | price list and node pool |
| `training/` | batch, gpu-worker, burst |

Fell behind, or something got tangled? No stress: [snapshot lab-30 on GitHub](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-30).

## 👉 Next: Module 4, Distributed Training Networks

One GPU can only learn so fast. Next, several workers train one model together, like an orchestra that has to stay in time. Lab 31 lifts the first baton 🎼
