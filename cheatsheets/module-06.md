# Module 6 Cheat Sheet: Hardware-Rooted Security & Zero Trust AI

[![A secured corridor. In front, a doorman with a list next to the chat door, a gate with a badge reader and a fingerprint reader, and a guard below three camera screens. Along the back wall, from left to right: a table with sealed crates, a key office with keys on a board, a round vault door, and a safe with a chip and a logbook page.](maps/module-06.png)](https://baytalhikmah2026.github.io/sovereign-ai-infrastructure-labs/cheatsheets/module-06.html)

Until now, everyone inside the walls was trusted. That is over. 🔐 In this module you built a corridor where nobody passes on a friendly face: every visitor shows a badge, every delivery has a seal, and the model stays locked until the right one comes for it. [Open the interactive page](https://baytalhikmah2026.github.io/sovereign-ai-infrastructure-labs/cheatsheets/module-06.html).

| Number | In the picture | In your project | What it does | Lab |
|---|---|---|---|---|
| 1 | The doorman with a list | NeMo Guardrails | He reads every chat message before the model does, and turns away the ones that try to break the rules. No doorman, no entry: the door stays shut. | Lab 59 |
| 2 | The gate: badge and fingerprint | Istio and SPIRE | Istio gives each Pod in `ai-serving` a badge and encrypts the calls between them. SPIRE gives the identity to the app itself. Both renew it for you, and there is no password to steal. | Labs 51 and 54 |
| 3 | The key office | Trustee | First the proof, then the rules, then the key. A program must show what it is and where it runs before it gets the model key. | Lab 53 |
| 4 | The vault and its pouch | The attested scorer | The fraud model lies in S3, encrypted. The scorer gets the key from the key office and opens the model in memory only. No key, no service. | Labs 55 and 58 |
| 5 | The safe that checks the room | TPM | Its logbook, PCR 23, notes the fingerprint of your K3s. The safe opens only if the page looks the same as on the day you locked it. | Lab 52 |
| 6 | The wax seals | cosign | A tag is only a name, and names can be moved. The seal belongs to the exact contents, so a swapped image has none. | Lab 56 |
| 7 | The cameras and their guard | Falco | They don't stop anyone, but they see it at once: a strange program at the GPU, or one that reads the model file. | Lab 57 |

## ⌨️ Commands you used

Run these inside `sovereign-01`, from `~/sovereign-ai`. The scorer, Guardrails and the chat app nap after Lab 60, so wake one before you ask for its log: `replicas: 1` in Git (parts 1 and 4). Fill in the gaps, such as `NN`.

| Command | What it does |
|---|---|
| `kubectl get pods -n istio-system` | Is the badge office open? You want `istiod` and `kiali` |
| `kubectl port-forward -n istio-system svc/kiali 20001:20001 --address 0.0.0.0` | The live map of your services. Open port 20001 of the VM in your browser |
| `export TPM2TOOLS_TCTI="swtpm:host=127.0.0.1,port=2321"` | In every new terminal, before you use a `tpm2_` command |
| `bash scripts/tpm/measure.sh` then `bash scripts/tpm/unseal-model-key.sh` | After a restart of the VM: writes the logbook again / opens the safe |
| `kubectl port-forward -n coco-tenant svc/kbs 18080:8080` | In a second terminal: the line to the key office |
| `bash scripts/coco/admin-token.sh` | A fresh admin pass. It is good for 24 hours |
| `kbs-client --url http://127.0.0.1:18080 get-resource --path default/model-key/1 \| base64 -d \| sha256sum \| cut -c1-16` | Asks for the model key, and shows only its fingerprint |
| `kubectl get clusterspiffeids` | The staff list: which Pods get an identity? |
| `kubectl logs -n falco -l app.kubernetes.io/name=falco -c falco -f --max-log-requests 4 \| grep --line-buffered -E 'GPU\|nvidia-smi\|Model weights'` | The guard's screen: only your own three rules (Ctrl + C to stop) |
| `kubectl port-forward -n ai-serving svc/envoy 18100:8100 >/dev/null &` then `kill %1` | Opens the chat door in the background / closes it again |
| `git tag lab-NN` then `git push gitea main --tags` | Saves a checkpoint, on your machine and on Gitea |

## 🔑 Key words

| Word | Meaning |
|---|---|
| Zero trust | Nobody is trusted for being inside. Every call shows who it is |
| mTLS, sidecar | Both sides show a certificate / the helper container that does it for the app |
| SPIFFE ID, SVID | A program's name, like `spiffe://sovereign.local/ns/ai-data/sa/rag-worker` / the short-lived certificate that proves it |
| PCR, seal | A logbook page you can only add to / lock a secret to that page |
| TEE | A part of the computer that even its administrator can't look into |
| Attestation | Proof of what runs where, before a secret is handed over |
| Rego | The language of the key office's rules |
| Tag / digest | A name that can move / the fingerprint of the exact contents |
| AES-256-GCM, AAD | Encryption that also notices a change / a label sealed in with it |
| eBPF | Small, safe programs in the Linux kernel. Falco sees through them |
| Prompt injection | A message written to make the model drop its rules |
| garak | Sends known attacks to your model and counts how many get through |

## 🩺 Common errors and their fixes

| You see | Why | Fix |
|---|---|---|
| Chat answers `no healthy upstream`, HTTP 503 | Guardrails is napping | Set `replicas: 1` in `apps/guardrails/deployment.yaml` and push (Labs 59 and 60) |
| The safe won't open after a restart | The logbook is empty again. That is by design | Run `measure.sh` first, then `unseal-model-key.sh` (Lab 52) |
| The key office says “unauthorized” | Your admin pass is older than 24 hours | `bash scripts/coco/admin-token.sh` (Lab 53) |
| The scorer stops with `InvalidTag` | The model was locked with another key or label | Did you publish a new key? Then run the encrypt Job again (Lab 58) |
| A Pod hangs in `Init`, and `istio-proxy` can't reach port 15012 | The door to the badge office is closed | Look for `allow-mesh-control-plane` in `ai-serving` (Lab 51) |
| `model-store` or `rag-worker` stays at `1/2` | It got no identity from SPIRE | Check the label `sovereign.local/spiffe: demo` on the Pod (Lab 54) |

## 💼 Interview questions

1. **"What does zero trust mean inside a Kubernetes cluster?"** "No call is trusted because of where it comes from. With Istio, both sides show a certificate and the traffic is encrypted. Exceptions are small, one port at a time, and they are in Git." (Lab 51)
2. **"How do you keep model weights safe from someone with access to the storage?"** "I store them encrypted. The key sits with a key broker, which releases it only to a program that proved what it is. The model is decrypted in memory only." (Labs 53 and 58)
3. **"Why sign the digest of an image and not the tag?"** "A tag can be pointed at something else tomorrow. The digest is the fingerprint of the exact contents, so a swapped image has no valid signature." (Lab 56)
4. **"Can you stop prompt injection completely?"** "No. I put a guard in front that fails closed, and then I attack my own endpoint with garak, with and without the guard. The report shows what still gets through, and that decides the next step." (Labs 59 and 60)

## 🔐 What you built, lab by lab

| Lab | What you added |
|---|---|
| 51 | Istio: badges and encryption in `ai-serving` |
| 52 | A software TPM that locks a key to your K3s |
| 53 | A key office that asks for proof |
| 54 | Two services that trust each other without a password |
| 55 | A scorer that starts only with its key |
| 56 | Images with a seal, checked before you ship |
| 57 | Cameras: three Falco rules of your own |
| 58 | The fraud model, encrypted and opened in memory |
| 59 | A doorman in front of the chat |
| 60 | You attack your own model, with and without the guard |

## 📁 Your project folder

| Folder | What is in it |
|---|---|
| `policies/` | mesh, attestation, signing, network: the rules |
| `platform/` | istio, spire, falco: the guards |
| `scripts/` | tpm, coco, sign: your tools |

Fell behind, or something got tangled? No stress: [snapshot lab-60 on GitHub](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-60).

## 👉 Next: Module 7, Sovereign Data Pipelines & Vector Architectures

The corridor is safe. Now the bank's own documents may come in, and your model learns to look things up. Lab 61 opens the archive 📬
