# Module 1 Cheat Sheet: Foundations & The Local AI Sandbox

[![One office room standing on a base marked Your computer. At the front are a reception desk with a visitor list and a chat counter. An AI specialist sits in a glass box on the right. At the back are a cabinet with three storage boxes, a telephone with a phone book, and a manager with a list on the wall. A browser window stands outside the room.](maps/module-01.png)](https://baytalhikmah2026.github.io/sovereign-ai-infrastructure-labs/cheatsheets/module-01.html)

Remember your first day at Meridian Bank? 🔑 You got one empty office and a set of keys. Look at it now: a reception desk, a customer counter, and an AI specialist who never leaves the building. [Open the interactive page](https://baytalhikmah2026.github.io/sovereign-ai-infrastructure-labs/cheatsheets/module-01.html).

| Number | In the picture | In your project | What it does | Lab |
|---|---|---|---|---|
| 1 | The office | sovereign-01 | A whole Ubuntu machine inside your own computer, made from a recipe file. What happens in here can't touch your own files. | Lab 1 |
| 2 | The operations manager | K3s | Reads your written instructions (manifests) and never stops checking. A Pod is missing? It starts a new one. | Lab 4 |
| 3 | The reception desk | Traefik | Every web visitor comes in on port 80 and says a name. Traefik looks at the visitor list (your Ingress rules) and shows the way. | Labs 9 and 10 |
| 4 | The customer counter | Open WebUI | The chat window for the bank's staff. The clerk passes each question to the specialist and brings the answer back. | Lab 10 |
| 5 | The phone and phone book | Service | One number that never changes, even when the Pods behind it do. CoreDNS is the phone book that finds it by name. | Lab 6 |
| 6 | The specialist in a glass box | vLLM | Serves the model Qwen3-0.6B. The box is its container: the walls decide what it can see, the line on the gauge how much memory it may use (5 GiB). | Labs 2, 3 and 8 |
| 7 | The deposit boxes and the tray | Volumes | Three boxes that outlive any Pod: the data lake, the model's files, the chats. The tray beside them is scratch space, emptied when its Pod goes. | Labs 5, 7, 8 and 10 |

## ⌨️ Commands you used

The first row runs on your own computer, the rest inside the VM, from `~/sovereign-ai`. Where you see a gap, such as `NN`, fill it in yourself.

| Command | What it does |
|---|---|
| `multipass start sovereign-01` then `multipass shell sovereign-01` | On your own computer: starts the machine and steps inside |
| `cd ~/sovereign-ai` then `bash scripts/preflight.sh` | Goes to the project and checks that the machine is ready |
| `kubectl get pods -A` | Shows everything that runs, in every namespace |
| `kubectl describe pod -n ai-serving open-webui-0` | Why is this Pod not running? Read the Events at the bottom |
| `kubectl logs -n ai-serving deploy/vllm -f` | Follows the model server's log (Ctrl + C to stop) |
| `kubectl get endpointslices -l kubernetes.io/service-name=hello` | Shows which Pods stand behind the Service `hello` |
| `bash scripts/ask.sh "<question>" http://api.sovereign.local` | Asks the model from the terminal |
| `kubectl apply -k apps/hello` | Hands a folder of manifests to the manager |
| `git add .` then `git commit -m "..."` then `git tag lab-NN` | Saves a checkpoint you can always return to |
| `git reset --hard lab-NN` then `git clean -fd` | The panic button: project files back to the end of Lab NN. Deletes all newer work, so run line 2 only if line 1 worked |

## 🔑 Key words

| Word | Meaning |
|---|---|
| Container | A normal Linux process with walls: namespaces decide what it sees, cgroups how much it may use |
| Image / registry | The packed, read-only template (`python:3.12-slim`) / the online store it comes from |
| Pod / Deployment | One or more containers that live together / the instruction that keeps the right number of Pods running |
| Manifest, `kubectl apply -k` | A YAML file that says what you want / hands a whole folder of them to the cluster |
| Service / Ingress | A fixed name inside the cluster / the rule that lets web visitors in by host name |
| `emptyDir` / PVC | Scratch space that goes with its Pod / a request for storage that outlives it |
| Label, `nodeSelector` | A tag such as `sovereign.local/role=ml` / "only run me on nodes with this tag" |
| Inference engine | The program that loads a model's weights and answers requests. Yours is vLLM |
| KV cache | The model's short-term memory for a conversation; you gave it 1 GiB |
| Helm chart / values / release | The package / your settings / one installed copy |

## 🩺 Common errors and their fixes

| You see | Why | Fix |
|---|---|---|
| The names stopped working after a restart | The VM may have a new IP address | Compare `multipass list` with your hosts file and correct the IP on your computer and in the VM (Lab 9) |
| `localhost:8080 was refused` | `kubectl` didn't find your kubeconfig | `source ~/.bashrc`, then try again (Lab 4) |
| The chat opens, but has no model | vLLM is not ready, so nobody picks up the phone | Wait until its Pod shows `1/1` in `kubectl get pods -n ai-serving` (Lab 10) |
| `404 page not found` | Traefik has no rule for that name, or you used the bare IP | Use the name; compare it with `kubectl get ingress -n ai-serving` (Lab 9) |
| A Pod stays `Pending` | Often a missing node label, or a claim that can't be filled | Read the Events in `kubectl describe pod`; check the label and the StorageClass (Labs 5 and 7) |
| `OOMKilled`, or exit status 137 | The program hit its memory ceiling | Check the limit against what it needs just to start, then `free -g` (Labs 3 and 8) |
| A Service's name works, but nobody answers | Its selector matches no ready Pod | Look at its endpoints first; an empty list means a wrong label (Lab 6) |

## 💼 Interview questions

1. **"How does a container actually work?"** "It's a normal Linux process. Namespaces decide what it can see, and cgroups decide how much it can use. I've looked at both from the outside with lsns and the cgroup files." (Labs 2 and 3)
2. **"What happens when a Pod dies?"** "The Deployment sees that a copy is missing and starts a new one. It has a new address, so I put a Service in front, and I keep data that matters on a persistent volume." (Labs 4, 6 and 7)
3. **"How would you build a private ChatGPT for a bank?"** "I built a small one: browser, ingress, chat app, model server, all in one cluster. The chat app finds vLLM by its Service name, and no question goes to an outside AI provider." (Lab 10)
4. **"A Service resolves by name, but nothing answers. What do you check?"** "Its endpoints. If the list is empty, the selector doesn't match any ready Pod. Then I look at the Pods themselves." (Lab 6)

## 🔑 What you built, lab by lab

| Lab | What you added |
|---|---|
| 1 | The Ubuntu machine `sovereign-01`, the project folder, the pre-flight check |
| 2 | The hello service in a container; its namespaces and cgroup |
| 3 | A memory ceiling and a CPU limit, with scripts and by hand |
| 4 | K3s, your kubeconfig, and hello as a Deployment |
| 5 | Two containers in one Pod with a memory tray; the `ml` node label |
| 6 | Three hello Pods behind one Service, found by name |
| 7 | The data lake on a persistent volume |
| 8 | vLLM with Qwen3-0.6B, its files on `model-cache`, and `ask.sh` |
| 9 | The front door `api.sovereign.local`, with Traefik |
| 10 | Milestone: a private chat at `chat.sovereign.local` |

## 📁 Your project folder

| Folder | What is in it |
|---|---|
| `cluster/` | the machine's recipe and the K3s settings |
| `apps/hello/` | the hello service and its manifests |
| `platform/` | data-lake, vllm, open-webui |
| `scripts/` | preflight, ask, hosts-line, two limit demos |

Fell behind, or something got tangled? No stress: [snapshot lab-10 on GitHub](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-10).

## 👉 Next: Module 2, Enterprise Containerization & GitOps

One room was a good start. Now the bank opens a proper branch: a second machine, your own registry, and everything deployed from Git. Lab 11 starts with the second machine. See you there 👋
