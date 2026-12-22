# Module 7 Cheat Sheet: Sovereign Data Pipelines & Vector Architectures

[![A post room with an archive. In front, from left to right: a reception desk, two filing cabinets marked EU and US with a courier between them, and a desk with a large stamp. Along the back wall: a cloakroom with coats and a counter, a wall of pigeonholes, a bookcase with a small card catalogue, and a safe.](maps/module-07.png)](https://baytalhikmah2026.github.io/sovereign-ai-infrastructure-labs/cheatsheets/module-07.html)

A bank runs on paper, and an assistant is only as good as the papers it can find. 📬 In this module you built the post room: letters come in, get checked, lose the names nobody needs, and land on a shelf where they can be found by meaning. And for the bad days, there is a safe. [Open the interactive page](https://baytalhikmah2026.github.io/sovereign-ai-infrastructure-labs/cheatsheets/module-07.html).

| Number | In the picture | In your project | What it does | Lab |
|---|---|---|---|---|
| 1 | The reception desk | The validator | Every document is checked against one form: a proper ID, a region that exists, a text of sensible length. Bad ones go back with the reasons, and a copy lands in the tray for returned forms. | Lab 64 |
| 2 | The cloakroom | Presidio and Redis | Names, phone numbers and IBANs are handed in for a ticket. The coats hang in Redis for 30 days, and only the admin key gets one back. | Lab 65 |
| 3 | The pigeonholes | Kafka | Letters wait here in the order they came, for up to 7 days. If the filing clerk is on a break, the pile grows, and nothing is lost. | Lab 63 |
| 4 | The library | Milvus | It finds a text by its meaning, not by its words. The books are in S3. The small catalogue is in etcd, and without it nobody finds anything. | Labs 61 and 62 |
| 5 | Two archives and a courier | SeaweedFS, EU and US | The EU archive keeps every new file on two servers. A courier copies `/archive` to the US store and back, all day long. | Labs 67 and 69 |
| 6 | The safe | Velero | A mirror copies your mistakes too. The safe keeps the state from before the accident, and you have already practised the way back. | Lab 68 |
| 7 | The passport desk | Kyverno | It looks at every new Job and Pod before it may start. Only approved training data, and EU data on EU nodes only. | Labs 66 and 70 |

## ⌨️ Commands you used

Run these inside `sovereign-01`, from `~/sovereign-ai`. Milvus and Presidio don't fit side by side, so wake only one: `replicas: 1` in Git, then push. The filing clerk wakes together with Milvus. Fill in the gaps, such as `NN`.

| Command | What it does |
|---|---|
| `kubectl get pods -n ai-data` | Who is awake? After Lab 70, Milvus, the ingest worker and Presidio nap. That is on purpose |
| `kubectl port-forward -n ai-data svc/validator 18080:80 >/dev/null &` then `kill %1` | Opens the front desk on port 18080 / closes it again |
| `kubectl exec -n kafka bank-kafka-dual-role-0 -- /opt/kafka/bin/kafka-consumer-groups.sh --bootstrap-server localhost:9092 --describe --group milvus-ingest` | How many letters are waiting? Read the `LAG` column |
| `kubectl exec -n kafka bank-kafka-dual-role-0 -- /opt/kafka/bin/kafka-console-consumer.sh --bootstrap-server localhost:9092 --topic bank-documents-rejected --from-beginning --timeout-ms 5000 2>/dev/null` | The tray of returned forms, each with its reasons |
| `kubectl delete job milvus-check -n ai-data` then `kubectl apply -k platform/milvus/check` then `kubectl logs -n ai-data job/milvus-check` | Counts the documents and asks one question. It only reads. Milvus must be awake |
| `cosign verify-blob --key policies/signing/cosign.pub --insecure-ignore-tlog=true --bundle ~/.sovereign-cosign/approvals/credit-v1.bundle training/provenance/credit-v1.manifest.json` | Is the signed list of training data still the one you approved? |
| `velero backup get` | What is in the safe, and how long is it kept? |
| `velero backup create milvus-meta-NN --include-namespaces ai-data --selector app=milvus-etcd --default-volumes-to-fs-backup --wait` | A new copy of the catalogue. Give each one its own number |
| `kubectl get policyreports -A` | Who passed the desk, and who would have been stopped? |
| `kubectl get nodes -L topology.kubernetes.io/region` | Where does each node stand? Both should say `eu` |
| `git tag lab-NN` then `git push gitea main --tags` | Saves a checkpoint, on your machine and on Gitea |

## 🔑 Key words

| Word | Meaning |
|---|---|
| RAG | Find the right documents first, then let the model answer with them |
| Embedding | A text as a list of numbers. Similar meaning, similar numbers |
| HNSW | The index that hops quickly to the nearest neighbours |
| Shard, replica | One piece of a collection / a second copy of that piece |
| Topic, partition | A named stream of messages / one slice of it, always in order |
| Offset, lag | How far the reader has come / how much is still waiting |
| Upsert | Insert, or replace if the ID is already there |
| Fail closed | If a safety step is down, stop. Never let things through unchecked |
| Merkle root | One fingerprint for a whole dataset. Change a byte, and it changes |
| Erasure coding | 10 data pieces and 4 repair pieces. Any 10 bring the file back |
| Active-active | Both sides take changes, and each copies them to the other |
| Audit / Deny | Only write it down / say no |

## 🩺 Common errors and their fixes

| You see | Why | Fix |
|---|---|---|
| A good document gets `503`, `anonymizer unavailable` | Presidio has been napping since Lab 68 | Milvus must sleep. Then set `replicas: 1` in `platform/presidio/analyzer.yaml` and push (Labs 65 and 68) |
| A Pod stays `Pending` | The small nodes are full. Not everyone can be awake at once | `kubectl top nodes`, then let one big service nap (Labs 61 to 69) |
| After a restore, Milvus can't find `bank_docs` | Flux was faster and built an empty catalogue | `flux suspend kustomization milvus` first. Then delete, restore, and resume at the very end (Lab 68) |
| The backup location says `Unavailable` | Velero can't reach its bucket | Check the bucket, and the rule `allow-backups-from-velero` in `ai-data` (Lab 68) |
| `DATASET CHANGED`, but you changed nothing | The build Job wasn't finished yet, or `tamper` ran last | Delete the Job `build-dataset`, then `kubectl apply -k training/provenance` (Lab 66) |
| A notice shows up in the EU, but never in the US | The courier only looks into `/archive` | Move the file there, then read the log of `filer-sync` (Lab 69) |

## 💼 Interview questions

1. **"How do you make sure no document is lost between Kafka and the vector store?"** "The worker writes the batch to Milvus first and commits the offset after that. If it crashes in between, it reads the batch again. Because it upserts by document ID, a second time does no harm." (Lab 63)
2. **"You already replicate your data. Why do you still need backups?"** "Replication copies my mistakes too: delete a file here, and it is gone there. A backup is a state from before the mistake. I have deleted our Milvus catalogue on purpose and restored it, so I know it works." (Labs 68 and 69)
3. **"How would you prove which data a model was trained on?"** "I hash every file into a Merkle tree and sign the list with the root. Kyverno accepts only Jobs with an approved root, and the Job hashes the data again before it trains." (Lab 66)
4. **"How do you introduce a new policy without breaking someone's work?"** "I start in Audit mode, read the policy reports for a few days, and fix what would fail. Only then do I switch to Deny. Both steps are commits in Git." (Lab 70)

## 📬 What you built, lab by lab

| Lab | What you added |
|---|---|
| 61 | Three archive rooms with Qdrant, and one closed for a test |
| 62 | Milvus, the library that stays |
| 63 | Kafka and a clerk who files the post |
| 64 | A form that every document must pass |
| 65 | Names swapped for tickets |
| 66 | Training data with a fingerprint and a seal |
| 67 | Storage on two servers, and what erasure coding needs |
| 68 | A fire drill: catalogue deleted, restored |
| 69 | EU and US archives that copy each other |
| 70 | EU data on EU nodes only |

## 📁 Your project folder

| Folder | What is in it |
|---|---|
| `apps/` | validator, anonymizer, ingest: your own code |
| `platform/` | milvus, kafka, redis, seaweedfs-ha, velero, kyverno |
| `policies/` | provenance and residency: the rules of the desk |

Fell behind, or something got tangled? No stress: [snapshot lab-70 on GitHub](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-70).

## 👉 Next: Module 8, Agentic Orchestration & MCP

The archive is full and in order. Now your model gets hands: in Module 8 it picks up the phone and asks the right department. Lab 71 is the first call ☎️
