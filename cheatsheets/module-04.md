# Module 4 Cheat Sheet: Distributed Training Networks

[![A concert hall with two stages, one for each node. Two violinists, rank 0 and rank 1, play on different stages with two bridges between them. A big score cut in two hangs on the wall. In front stand a conductor, a booking desk, and an archive with a trolley. On the right is a shelf with saved recordings.](maps/module-04.png)](https://baytalhikmah2026.github.io/sovereign-ai-infrastructure-labs/cheatsheets/module-04.html)

One computer is one musician. For a symphony you need an orchestra. 🎻 In this module you made several machines work as one: they shared the music, stayed in tune, and picked up again after a crash. [Open the interactive page](https://baytalhikmah2026.github.io/sovereign-ai-infrastructure-labs/cheatsheets/module-04.html).

| Number | In the picture | In your project | What it does | Lab |
|---|---|---|---|---|
| 1 | The conductor and the musicians | Ray | The head hands out the work, and the workers play it. You write normal Python and put `@ray.remote` on the parts that may run anywhere. | Labs 31 and 32 |
| 2 | The archive and the trolley | Ray Data | Never carry the whole archive to your desk. A memory-mapped file is read page by page, and the workers get it in batches. | Lab 33 |
| 3 | Two players, one piece | DDP and Trainer | Each one has the whole model and practises on different data. After every step they average their corrections, so both stay the same. Kubeflow Trainer sets up the chairs. | Lab 37 |
| 4 | Two ways between the stages | eth0 and net1 | The grey one is the normal Pod network. The gold one is a second network card for training Pods. A program may pick the wrong one, so you tell it which. | Labs 35 and 36 |
| 5 | The score that is too big | FSDP, TP and PP | When a model doesn't fit on one device, you cut it. FSDP: everyone keeps a part of everything. TP: each layer is cut. PP: the first layers here, the rest there. | Labs 34 and 40 |
| 6 | The booking desk | Volcano | Seats for the whole group, or for nobody. So no job sits there half started, blocking places it can't use. | Lab 38 |
| 7 | The saved recordings | Checkpoints on S3 | Every 10 steps the model goes to your own storage, SeaweedFS. If the Pod dies, the next one loads the newest complete save and goes on. | Lab 39 |

## ⌨️ Commands you used

Run these inside `sovereign-01`, from `~/sovereign-ai`. The model server and the chat app still sleep here. The runs in this module use the CPU, so they are the same with or without a graphics card. Fill in the gaps, such as `NN`.

| Command | What it does |
|---|---|
| `kubectl apply -f training/ray/raycluster.yaml` then `kubectl delete -f training/ray/raycluster.yaml` | Brings the Ray cluster on stage / sends it home |
| `kubectl port-forward -n ai-training svc/bank-ray-head-svc 8265:8265` | In a second terminal: opens the line to Ray. Keep it running |
| `source ~/.venvs/ray/bin/activate` then `export RAY_API_SERVER_ADDRESS=http://127.0.0.1:8265` | In every new terminal, before you use `ray job` |
| `ray job submit --working-dir training/ray/jobs -- python risk_scores.py` then `ray job list` | Sends your folder to the cluster and runs the script / lists all jobs |
| `kubectl apply -k training/ddp` then `kubectl get trainjob fraud-ddp -n ai-training` | Starts the training on two nodes / shows its state |
| `kubectl delete -k training/ddp` | Removes a finished run. Do this before you start it again |
| `kubectl logs -n ai-training job/ckpt-train -f` | Follows a training log (Ctrl + C to stop) |
| `kubectl describe podgroup -n ai-training \| tail -5` | Why is the group still waiting? |
| `kubectl describe resourcequota training-budget -n ai-training` | Is there room left in the training budget? |
| `kubectl get networkpolicy -n ai-training` | Which doors does the training team have? |
| `git tag lab-NN` then `git push gitea main --tags` | Saves a checkpoint, on your machine and on Gitea |

## 🔑 Key words

| Word | Meaning |
|---|---|
| Rank / world size | The number of one process / how many there are |
| Task / actor / `ObjectRef` | Ray runs a function / keeps an object alive / gives you a ticket for the result |
| `/dev/shm` | A folder in memory that processes share. Ray needs more than the usual 64 MB |
| Loss / gradient | How wrong the model is / how each weight should change |
| All-reduce | Everybody's numbers are added, and everybody gets the result |
| DDP / FSDP | Everyone has the whole model / everyone keeps one part of it |
| TP / PP | Tensor parallel: each layer is cut / pipeline parallel: groups of layers, one after the other |
| gloo / NCCL | How processes talk: between CPUs / between NVIDIA GPUs |
| RDMA, InfiniBand, RoCEv2 | Network cards that write straight into another machine's memory / two networks that can do it |
| Multus / NAD | Gives a Pod a second network card / the file that describes it (`training-lane`) |
| Gang scheduling, `minAvailable` | All or nobody / how many must fit at the same time |
| Checkpoint, `.metadata` | A saved state / the file written last, so you know the save is complete |

## 🩺 Common errors and their fixes

| You see | Why | Fix |
|---|---|---|
| `ray job submit` can't connect to `127.0.0.1:8265` | The port-forward stopped, or this terminal doesn't know the address | Start the port-forward again and export `RAY_API_SERVER_ADDRESS` (Lab 32) |
| A Ray job never makes progress | A task asks for more CPUs than one worker has | Ask for less, for example `num_cpus=1` (Lab 32) |
| A training Pod can't install PyTorch | The namespace is locked and the download door is missing | `kubectl get networkpolicy -n ai-training` should show `allow-internet-downloads` (Lab 34) |
| `apply -k` says the Job's template can't be changed | A Job can't be edited after it was created | Delete it with `kubectl delete -k`, then apply again (Lab 34) |
| A timeout to port 8333 | The door between training and storage is closed | Look for `allow-checkpoint-storage` in `ai-training` (Lab 39) |
| A new Pod starts from step 0 again | There was no complete save yet | Let it pass a save point first, then try again (Lab 39) |

## 💼 Interview questions

1. **"DDP or FSDP: when do you use which?"** "DDP if the model fits on every GPU: each has a full copy, and only the gradients travel. If it doesn't fit, FSDP. Then each one keeps only a part of the weights, gradients and optimizer state." (Labs 34 and 37)
2. **"Why does distributed training need gang scheduling?"** "Because one missing worker stops all the others. Without it, two jobs can each hold half the cluster and wait forever. I used Volcano with minAvailable, so a group starts complete or not at all." (Lab 38)
3. **"A training job is slow across nodes. Where do you look?"** "First, which network card it uses. I pin it, then measure all-reduce with small and large sizes. Small ones show the delay, large ones the bandwidth." (Lab 36)
4. **"How do you make a long training run survive a crash?"** "Regular checkpoints to storage outside the Pod, and a start routine that loads the newest complete one. I tested it by deleting the Pod in the middle." (Lab 39)

## 🎻 What you built, lab by lab

| Lab | What you added |
|---|---|
| 31 | Ray on Kubernetes: a head and a worker |
| 32 | 4,000 loan applications scored in parallel |
| 33 | 2 million transactions, read without loading them all |
| 34 | FSDP: two processes, half a model each |
| 35 | A second network card for training Pods, with Multus |
| 36 | All-reduce measured across two nodes |
| 37 | One fraud model trained on two nodes, with a TrainJob |
| 38 | Volcano: start together or not at all |
| 39 | Your own S3 storage, and training that survives a crash |
| 40 | A tiny GPT, cut by layers and across layers |

## 📁 Your project folder

| Folder | What is in it |
|---|---|
| `training/` | ray, fsdp, network, collectives, ddp, volcano, checkpoint, parallel |
| `platform/` | the operators: kuberay, multus, volcano, seaweedfs |
| `policies/network/` | the doors for downloads and storage |

Fell behind, or something got tangled? No stress: [snapshot lab-40 on GitHub](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-40).

## 👉 Next: Module 5, Serving Infrastructure & Inference Scaling

The model has learned enough. Next it has to serve: many guests, all at once, and nobody wants to wait. Lab 41 opens the kitchen 🍳
