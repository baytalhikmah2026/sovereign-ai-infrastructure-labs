# Module 2 Cheat Sheet: Enterprise Containerization & GitOps

[![A bank branch cut open at the front, with two floors. Downstairs: a records cabinet, a log archive, two rooms with locked doors, a cupboard with standard forms, a guard at a gate and a manager reading an instruction book next to a laptop. Upstairs: a courier collecting notes and a service counter with a planner in front of a meter board.](maps/module-02.png)](https://baytalhikmah2026.github.io/sovereign-ai-infrastructure-labs/cheatsheets/module-02.html)

One room became a real branch. 🏢 Two floors, a guard who checks ID cards, doors that stay locked, and a manager who follows the book you write in Git. [Open the interactive page](https://baytalhikmah2026.github.io/sovereign-ai-infrastructure-labs/cheatsheets/module-02.html).

| Number | In the picture | In your project | What it does | Lab |
|---|---|---|---|---|
| 1 | The branch on two floors | Two nodes | `sovereign-01` runs the cluster and the model. `sovereign-02` upstairs adds room for more Pods. The cabinet on the left is etcd: the record of everything that should run. | Lab 11 |
| 2 | The instruction book and the branch manager | Gitea and Flux | You change the book (Git, on your own server). Flux reads it and makes the branch match. A change made by hand is put back. | Lab 14 |
| 3 | The standard forms and their cupboard | Helm chart and zot | One form with blanks for the model server. Dev and prod fill it in differently, and the cupboard (your own registry) keeps every signed copy. | Lab 12 |
| 4 | The guard who checks ID cards | The API's entrance | No card signed by the bank's own CA, no entry. Behind the gate there are three lanes: `/v1` with a speed limit, `/health`, and `/metrics` with a staff password. | Labs 16 and 17 |
| 5 | The doors that stay locked | Network policies | In the AI zone every door starts locked. Small rules open only the paths you need, and Calico enforces them on both floors. | Lab 18 |
| 6 | The couriers and the archive | Fluent Bit and Loki | One courier per floor picks up every note the Pods write, stamps it and sends it to the archive. It is kept for 72 hours, even if the Pod is long gone. | Lab 19 |
| 7 | The meter board and the shift planner | Metrics and HPA | The planner reads the meters every 15 seconds. Busy? More hello clerks, up to 5. Quiet for about 5 minutes? Back to 2. | Lab 20 |

## ⌨️ Commands you used

The first row runs on your own computer, the rest inside `sovereign-01`, from `~/sovereign-ai`. Where you see a gap, such as `NN`, fill it in yourself.

| Command | What it does |
|---|---|
| `multipass start sovereign-01` then `multipass start sovereign-02` then `multipass shell sovereign-01` | On your own computer: starts both machines and steps into the first |
| `kubectl get nodes -o wide` | Are both floors `Ready`? |
| `flux get kustomizations` | Is the branch in line with Git? If READY is `False`, the message says why |
| `git push gitea main` then `flux reconcile kustomization sovereign-eu --with-source` | Delivers your commits and asks Flux to look now |
| `git revert --no-edit HEAD` then `git push gitea main` | Undoes the last change you delivered, with a new commit |
| `bash scripts/ask.sh "<question>" https://api.sovereign.local` | Asks the model through the guarded entrance |
| `cd ~/sovereign-ai/infra/terraform` then `terraform plan` | Shows what Terraform would change in the team namespaces. It changes nothing |
| `kubectl auth can-i --list -n ai-training --as=amira@meridian.example --as-group=ai-research` | Shows one person's whole badge in one namespace |
| `kubectl port-forward -n observability svc/loki 3100:3100 >/dev/null &` then `export LOKI_ADDR=http://localhost:3100` then `logcli query '{namespace="default", app="hello"}' --since=5m --limit=5` | Opens a tunnel to the archive and searches it. `kill %1` closes the tunnel |
| `kubectl top nodes` then `kubectl top pods -A --sort-by=memory \| head -8` | Who uses how much right now? |
| `git tag lab-NN` then `git push gitea main --tags` | Saves a checkpoint, on your machine and on Gitea |
| `git reset --hard lab-NN` then `git clean -fd` then `git push --force gitea main` | The panic button: back to the end of Lab NN, and Flux follows. Deletes all newer work, so go on only if each line worked |

## 🔑 Key words

| Word | Meaning |
|---|---|
| Server node / agent node | Runs the cluster and Pods (`sovereign-01`) / only runs Pods (`sovereign-02`) |
| etcd / snapshot | The database with the cluster's whole state / a backup file of it |
| Chart / values / revision | The form with blanks (`charts/inference`) / what you fill in / one numbered version of the release |
| Terraform state / lock | Its record of what it built, kept in a Secret / the sign that says "somebody is working on it" |
| GitOps, reconcile, prune | Git holds the truth / compare and repair / remove what was removed from Git |
| Drift | The cluster no longer matches the code, usually after a change by hand |
| Role / binding | The list of doors on a badge / handing that badge to a person, a group or a program |
| Middleware | A check Traefik does on the way in, such as `api-rate-limit` or `ops-only` |
| CA / mTLS | The office that signs ID cards / both sides have to show one |
| Default deny | Everything is blocked first; then you allow what is needed |
| Request / limit / HPA | What a container says it needs / the most it may use / the planner that adds and removes copies |

## 🩺 Common errors and their fixes

| You see | Why | Fix |
|---|---|---|
| You pushed, but nothing changes | Flux hasn't looked yet, or it refuses a broken file | `flux get kustomizations` shows the reason. Fix it in Git, push, reconcile (Labs 14 and 15) |
| `wget: download timed out` between Pods | A network policy drops the packets, often because the namespace has the zone label | `kubectl get networkpolicy -A`, then add a small allow rule in Git (Lab 18) |
| A certificate error from `api.sovereign.local` | The call shows no client certificate, or its file is empty | Check `ls -l ~/.sovereign-mtls`; if a file is empty, copy the certificate out of its Secret again (Lab 17) |
| The Job was created, but no Pod appears | The namespace has a budget, and the Job doesn't say how much it needs | Give it CPU and memory requests and a memory limit (Lab 15) |
| `Error acquiring the state lock` | Another Terraform run is open, or one was cut off | Wait for it. Only if surely nobody is running it: `terraform force-unlock <ID>` (Lab 13) |
| The HPA shows `<unknown>/50%` | No measurement yet, or the container has no CPU request | Wait half a minute; if it stays, add a request (Lab 20) |

## 💼 Interview questions

1. **"What is GitOps, and why would a bank want it?"** "Git holds what should run, and an agent in the cluster keeps it that way. I used Flux with our own Git server. Every change is a commit you can review and undo." (Lab 14)
2. **"What's the difference between TLS and mutual TLS?"** "With TLS only the server proves who it is. With mTLS the client shows a certificate too. I set that up with a private CA in cert-manager, and a certificate I had signed myself was refused." (Lab 17)
3. **"How do you stop an attacker moving from one Pod to the next?"** "Default deny. Everything in the zone is blocked except DNS, and then I allow single paths, for example from Traefik to the model. I test it with a small probe Pod before and after." (Lab 18)
4. **"Helm, Terraform or Flux: what do you use for what?"** "Helm packages an app, Terraform describes the layout around it, such as namespaces and quotas, and Flux keeps the cluster equal to what's in Git." (Labs 12, 13 and 14)

## 🏢 What you built, lab by lab

| Lab | What you added |
|---|---|
| 11 | A new K3s with etcd and Calico, and `sovereign-02` as the second node |
| 12 | Your own Helm chart, stored in the zot registry; a failed upgrade that rolls back |
| 13 | Four team namespaces and a training budget, written in Terraform |
| 14 | Gitea and Flux: a `git push` changes the cluster |
| 15 | Badges for research, operations and one program (RBAC) |
| 16 | Three lanes at the API's door: a rate limit, health, staff only |
| 17 | The bank's own CA, HTTPS, and ID cards for callers (mTLS) |
| 18 | Locked doors in the AI zone, with only the needed paths open |
| 19 | Every container's logs in Loki, searched with `logcli` |
| 20 | Meters with `kubectl top`, and hello scaling from 2 to 5 copies |

## 📁 Your project folder

| Folder | What is in it |
|---|---|
| `charts/inference/` | your Helm chart, with dev and prod values |
| `infra/terraform/` | team namespaces and the training budget |
| `gitops/` | what Flux keeps in sync |
| `policies/` | badges (rbac) and doors (network) |

Fell behind, or something got tangled? No stress: [snapshot lab-20 on GitHub](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-20).

## 👉 Next: Module 3, Accelerated Compute Fundamentals

The branch runs on ordinary power. Next it gets its own power plant: GPUs. No graphics card at home? There's a path for you too. Lab 21 is next ⚡
