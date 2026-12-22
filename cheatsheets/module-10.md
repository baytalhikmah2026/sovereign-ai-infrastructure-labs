# Module 10 Cheat Sheet: Sovereign Deployment & Decentralized Research

[![Two islands in the sea with a bank branch on each. On the large island, the EU: a head office tower with flags, a harbour desk with coloured stickers, a small house of a partner bank with a contract on a table, a hut in the snow with crates, and an inspector with a clipboard. Between the islands a golden cable lies in the water and a lighthouse stands on a rock. On the small island: the US branch.](maps/module-10.png)](https://baytalhikmah2026.github.io/sovereign-ai-infrastructure-labs/cheatsheets/module-10.html)

In Lab 1 you had one laptop and one empty machine. Now your bank stands on two shores. 🌊 There is one book of rules for both, a private cable on the sea floor, and a lighthouse that sends every customer to a door that is open. You built all of it, one lab at a time. [Open the interactive page](https://baytalhikmah2026.github.io/sovereign-ai-infrastructure-labs/cheatsheets/module-10.html).

| Number | In the picture | In your project | What it does | Lab |
|---|---|---|---|---|
| 1 | The head office | Karmada | You write an app once. Karmada sends it to both branches, with a small change for the US. If somebody changes a copy by hand, it puts it back. | Lab 91 |
| 2 | The stickers | EU AI Act labels | Every AI service wears its risk tier. A Pod that is marked prohibited doesn't start, and neither does a GPU Pod without a tier. | Lab 92 |
| 3 | The partner next door | Lumen Bank | It gets your fraud numbers only with a signed contract, for one purpose. You also trained a model together, and nobody showed their customers. | Labs 93 and 96 |
| 4 | The hut in the snow | The air gap | This model server can't reach the internet. Everything it needs came in crates: Skopeo packed them, and your own registry keeps them. | Lab 94 |
| 5 | The cable | WireGuard | A private, encrypted line between the two regions. You trained one model across it. If the cable is cut, nothing leaks out: it just waits. | Lab 95 |
| 6 | The lighthouse | k8gb | Customers know one name. The light points to the EU while it is healthy, and to the US when it is not. | Lab 97 |
| 7 | The inspector | The audit | Doesn't ask how good the house is, but tries every door. That is how you found a back door to the agents' tools. | Lab 99 |

## ⌨️ Commands you used

Run these inside `sovereign-01`, from `~/sovereign-ai`. With `karmada.config` you talk to the head office, with `sovereign-us.config` to the US branch, and without either to the EU. Fill in the gaps, such as `NN`.

| Command | What it does |
|---|---|
| `kubectl --kubeconfig ~/.kube/karmada.config get clusters` | Are both regions in the federation, and ready? |
| `kubectl --kubeconfig ~/.kube/karmada.config apply -k federation/branch-portal` | Sends the portal to both regions, through the head office |
| `kubectl --kubeconfig ~/.kube/sovereign-us.config get deploy,cm -n meridian-portal` | What has arrived in the US branch? |
| `kubectl get pods -n ai-serving -L ai.meridian.bank/risk-tier` | Which risk tier does each service wear? |
| `kubectl get deployments,statefulsets,rollouts.argoproj.io -A -o json \| python3 compliance/ai-act/register.py > ~/ai-act-register.json` | Writes the AI Act register, from what is running now |
| `bash scripts/airgap/export.sh` then `bash scripts/airgap/import.sh` | Packs the images into files / unpacks them behind the air gap |
| `ping -c 3 10.99.0.2` then `sudo wg show` | Is the cable alive? Look for a fresh `latest handshake` |
| `EU_IP=$(hostname -I \| awk '{print $1}')` then `dig @"$EU_IP" -p 30053 portal.global.meridian.local +short` | Which region answers for the global name? |
| `sudo cryptsetup luksErase --batch-mode ~/retire/disk.img` | Destroys every key of a disk. **Nobody can ever read it again**, so check the file name twice |
| `bash audit/collect.sh` then `python3 audit/audit.py ~/audit/raw > ~/audit/audit-report.md` | Collects the evidence, then writes the audit report |
| `bash capstone/scorecard.sh` | The whole platform in nine lines. You want `9/9` |
| `git tag lab-NN` then `git push gitea main --tags` | Saves a checkpoint, on your machine and on Gitea |

## 🔑 Key words

| Word | Meaning |
|---|---|
| Federation | One place that looks after several clusters |
| PropagationPolicy | Where an app goes |
| OverridePolicy | What is different in one region |
| Risk tier | Prohibited, high, limited or minimal: it decides your duties |
| did:web, credential | An ID you publish yourself / a signed card that proves who you are |
| Air gap | No way in or out over a cable |
| Gradient | How much each weight of the model should change |
| Federated learning | The model travels to the data, and the data stays at home |
| GSLB | One name, and DNS picks the region |
| TTL | How long an answer may be kept |
| Redfish, BMC | The language you use / the small computer that switches a server on and off |
| Crypto-erase | Destroy the key, and the data is only noise |
| Partition | Both sides run, but they can't reach each other |

## 🩺 Common errors and their fixes

| You see | Why | Fix |
|---|---|---|
| A region says `READY False` | The head office can't reach its API at that address | Put the VM's real IP in with `make-configs.sh`, then join it again (Lab 91) |
| No answer from `10.99.0.2` | The tunnel is down, or an `Endpoint` is wrong | Compare both ends with `sudo wg show` (Lab 95) |
| The portal's name gives no address | The edge DNS or one of the k8gb servers doesn't answer | `kubectl logs -n platform deploy/edge-dns` (Lab 97) |
| Pods stay `Pending` after you wake the platform | There is not enough memory for everything at once | Wake one thing at a time: vLLM first, then Milvus (Lab 100) |
| `asks for a GPU but declares no AI risk tier` | The Pod doesn't wear a sticker | Put the tier into the Pod template (Lab 92) |
| A Rollout stays `Paused` | It waits for your go, as in Lab 50 | `kubectl argo rollouts promote llama-cpp -n ai-serving` (Labs 92 and 94) |
| `negotiation refused: credential: bad signature` | The cards come from an old authority | Issue both identities again, and push the new trust anchor (Lab 93) |

## 💼 Interview questions

1. **"How do you run one app in two regions?"** "I write it once and give it to a federation layer, Karmada in my case. One policy says where it runs, another one says what is different there. Data that must stay in the EU gets a rule that names one cluster only." (Lab 91)
2. **"How can two banks train a model together without sharing data?"** "The model travels, not the data. Each bank trains at home and sends back only the weights, and a server averages them. In my lab, one bank's model learned a kind of fraud that it had never seen itself." (Lab 96)
3. **"What is an air gap, and what breaks first?"** "No connection to the outside at all. The first thing to break is whatever downloads something at start: images, Python packages, model weights. So I carry the images in, remove the downloads, and prove it with the door closed." (Lab 94)
4. **"Tell me about a project you are proud of."** "I built a sovereign AI platform, from one empty VM to two regions. In the last drill I cut the line between the agents and the model during a rush. The circuit breaker opened, the alarm came, and it healed when the line was back." (Lab 100)

## 🌊 What you built, lab by lab

| Lab | What you added |
|---|---|
| 91 | Two regions under one head office |
| 92 | Every AI service wears its risk tier |
| 93 | A contract before any data moves |
| 94 | A model server without the internet |
| 95 | One model, trained across an ocean |
| 96 | Two banks, one model, no shared data |
| 97 | One name that survives a storm |
| 98 | A server retired, with proof |
| 99 | An honest look at your own work |
| 100 | The final drill, and 9 out of 9 |

## 📁 Your project folder

| Folder | What is in it |
|---|---|
| `federation/` | the portal, the EU-only rule, the storm drill |
| `compliance/ai-act/` | writes the register |
| `scripts/airgap/` | packs and unpacks the crates |
| `capstone/` | the scorecard for all of it |

Fell behind, or something got tangled? No stress: [snapshot lab-100 on GitHub](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-100).

## 🏁 Finish line

Read the picture once more, from the head office to the lighthouse. A hundred labs ago this was one empty machine. Now you can show it to anybody, explain every part of it, and say: I built this 🏆
