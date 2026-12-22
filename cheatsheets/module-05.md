# Module 5 Cheat Sheet: Serving Infrastructure & Inference Scaling

[![A restaurant kitchen. In front, a host at the router desk and a runner at the Envoy counter. Behind them, from left to right: a pantry with a catalogue where one page has a champion sticker, two ovens under one Triton counter, a big vLLM range with sixteen pans and a spice jar called tldr, a small llama.cpp stove, and a trial stove with a taster and a lever.](maps/module-05.png)](https://baytalhikmah2026.github.io/sovereign-ai-infrastructure-labs/cheatsheets/module-05.html)

Rush hour. 🍳 The orders pour in, and every guest wants a hot plate now. In this module you built the kitchen that keeps up: the right stove for each dish, no double work, and a new recipe that goes live while everyone keeps eating. [Open the interactive page](https://baytalhikmah2026.github.io/sovereign-ai-infrastructure-labs/cheatsheets/module-05.html).

| Number | In the picture | In your project | What it does | Lab |
|---|---|---|---|---|
| 1 | The host at the door | Semantic router | Nobody has to know model names. The host reads your first line, understands what you want, and sends summaries to `tldr` and the rest to `qwen3-0.6b`. | Lab 46 |
| 2 | The big range with 16 pans | vLLM and tldr | It serves up to 16 conversations at once, and they share the counter space (the KV cache). The jar is a LoRA adapter: 4.6 MB that give the same model a new skill. | Labs 42, 45 and 47 |
| 3 | The small, light stove | llama.cpp | The same model in fewer bits: a smaller file, less memory to read, faster words on a CPU. It now serves the 8-bit copy. | Labs 43 and 50 |
| 4 | The trial stove and its taster | Argo Rollouts | A new version starts next to the old one and gets tasted first. You pull the lever, all guests switch at once, and nobody waits. | Lab 50 |
| 5 | The runner between the stoves | Envoy | It keeps one conversation at one stove, where its notes are still warm. For the short fraud calls it does the opposite: each one goes to the server with less to do. | Labs 47 and 49 |
| 6 | Two ovens, one counter | Triton | One fraud model in two formats, ONNX and TorchScript, behind one API. It naps after this module, with `replicas: 0` in Git. | Labs 41 and 50 |
| 7 | The pantry and its catalogue | S3 and MLflow | S3 keeps the files. MLflow knows who made each version and how well it did. The apps ask for the `champion`, so a rollback is one sticker moved. | Labs 41 and 44 |

## ⌨️ Commands you used

Run these inside `sovereign-01`, from `~/sovereign-ai`. The model server is awake again. The chat app sleeps until Module 6, and Triton naps from now on. Fill in the gaps, such as `NN`.

| Command | What it does |
|---|---|
| `kubectl get pods -n ai-serving` | Who is in the kitchen right now? |
| `kubectl port-forward -n ai-serving svc/router 18080:8080` | In a second terminal: the line to the router |
| `kubectl port-forward -n ai-serving svc/vllm 18001:8000` | In a second terminal: the line to vLLM. Start it again after every new Pod |
| `curl -s localhost:18001/v1/models \| jq -r '.data[] \| "\(.id)  (parent: \(.parent // "none"))"'` | Which models can you ask vLLM for? |
| `kubectl apply -k platform/vllm/bench` then `kubectl logs -n ai-serving job/vllm-bench -f` | Sends 24 test requests, 8 at a time, and shows the result |
| `kubectl delete -k platform/vllm/bench` | Removes the finished test. Do this before the next one |
| `curl -s localhost:19901/clusters \| grep -E '^llama_cpp::.*::rq_total'` | Which server got how many requests? Needs Envoy's port-forward (part 5) |
| `kubectl argo rollouts get rollout llama-cpp -n ai-serving --watch` | Watches a new version arrive (Ctrl + C to stop) |
| `kubectl argo rollouts promote llama-cpp -n ai-serving` then `kubectl argo rollouts abort llama-cpp -n ai-serving` | Your “go” for the new version / calls it off |
| `kubectl port-forward -n platform svc/mlflow 15000:5000` | In a second terminal: the line to MLflow |
| `git tag lab-NN` then `git push gitea main --tags` | Saves a checkpoint, on your machine and on Gitea |

## 🔑 Key words

| Word | Meaning |
|---|---|
| TTFT / TPOT | The wait for the first word / the time for each word after it |
| KV cache | The model's notes about every token it has read. All conversations share the space |
| Continuous batching | New requests join at the next step, not after the whole group |
| `--max-num-seqs` | How many conversations are served at the same time (yours: 16) |
| Quantization, GGUF | Fewer bits for each number / llama.cpp's one-file format |
| LoRA adapter | A small extra file that teaches a big model a new skill |
| Embedding | A sentence as a list of numbers. Similar meaning, similar numbers |
| Prefix caching | The same beginning is read once and used again |
| Ring hash / least request | Same session, same server / each call to the less busy server |
| Speculative decoding | Guess a few words, check them in one step. Great when the answer copies its prompt |
| Headless Service | Gives you the address of every Pod, not one for all |
| Alias, `champion` | A label you can move from one model version to another |

## 🩺 Common errors and their fixes

| You see | Why | Fix |
|---|---|---|
| `localhost:18001` stops answering after a change | The port-forward was tied to the old Pod | Start it again when the new Pod is `1/1 Running` (Lab 42) |
| You fixed the values, but vLLM is still broken | Helm is still waiting for the failed upgrade | `flux reconcile helmrelease vllm -n ai-serving --force` (Lab 48) |
| vLLM hangs in `Init:CrashLoopBackOff` | The adapter isn't in S3, or the storage key is old | Read the `fetch-adapters` log (part 2). It names the file or the access problem (Lab 45) |
| The router sends every request to `default` | It reads only the first line, and none of the examples is close enough | Put the wish in the first line, or add an example in `apps/router/app.py` (Lab 46) |
| The new version stays `Pending` | Old and new need memory at the same time | Check `kubectl top nodes`, and that Triton is napping (Lab 50) |
| The model server's log mentions S3 | The key or the door to the storage is missing | `kubectl get secret models-s3 -n ai-serving`, then look for `allow-model-storage` (Lab 41) |

## 💼 Interview questions

1. **"Users say the chatbot is slow. What do you measure first?"** "Time to first token and time per token, because they have different causes. A long wait at the start often means a queue or a long prompt. Slow words mean the engine itself is busy." (Lab 42)
2. **"Ten teams want their own fine-tuned model. How do you serve that?"** "One base model with a LoRA adapter for each team. An adapter is a few megabytes, and vLLM picks the right one for each request, so I don't need ten copies in memory." (Lab 45)
3. **"Why does a gRPC service often use only one of its Pods?"** "gRPC keeps one connection open, and a Kubernetes Service chooses a Pod for each connection. I put Envoy in front, which balances every single call and checks each server's health." (Lab 49)
4. **"How do you update a model without downtime?"** "Blue/green. The new version starts next to the old one, automatic checks send it real requests, and then I switch all traffic at once. If a check fails, customers never see it." (Lab 50)

## 🍳 What you built, lab by lab

| Lab | What you added |
|---|---|
| 41 | A fraud model in two formats, served by Triton |
| 42 | vLLM's memory dials, measured with 2 and 16 seats |
| 43 | Qwen3 in fewer bits, served by llama.cpp |
| 44 | MLflow: versions, scores and a champion |
| 45 | One base model with a clip-on skill, `tldr` |
| 46 | A router that reads the meaning of a request |
| 47 | Shared prompts read once, conversations kept together |
| 48 | Guessing ahead with speculative decoding, measured |
| 49 | Fraud calls spread over two servers by Envoy |
| 50 | A new model goes live, and nobody waits |

## 📁 Your project folder

| Folder | What is in it |
|---|---|
| `platform/` | triton, vllm, llama-cpp, mlflow, envoy, argo-rollouts |
| `apps/router/` | the host at the door |
| `training/` | models, quantize, registry, lora: where the files come from |

Fell behind, or something got tangled? No stress: [snapshot lab-50 on GitHub](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-50).

## 👉 Next: Module 6, Hardware-Rooted Security & Zero Trust AI

The kitchen is open. But who may come in, and who may touch the recipes? In Lab 51 you start on the vault 🔐
