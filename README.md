# 👋 Welcome to the AI Infrastructure Bootcamp: GPUs, Kubernetes, Security Labs!

This is the companion code for the Udemy course **[AI Infrastructure Bootcamp: GPUs, Kubernetes, Security](https://www.udemy.com/course/ai-infrastructure/)** by Bayt Al Hikmah. Over 100 hands-on labs you'll build a private, secure AI platform for a bank, from one laptop VM to two regions, one small step at a time. 🛠️

Every lab has its own snapshot, so if you ever get stuck or just want to peek ahead, the finished code for that lab is one click away. 🙂

## 🧰 What you'll use

K3s v1.37 · Helm 4 · Flux · NVIDIA GPU or no-GPU path · vLLM · Ray · Kubeflow Trainer · Istio · Kyverno · Prometheus · Karmada

## 🚀 How to use the snapshots

- **Just want to look?** Click any lab below. It opens the code as it is at the end of that lab.
- **Want to start a lab from the previous one?** Clone the repository and jump to that lab's snapshot (the tags run from `lab-01` to `lab-100`). For example, to start Lab 13 from the end of Lab 12:

```bash
git clone https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs.git
cd sovereign-ai-infrastructure-labs
git checkout lab-12
```

## 📄 Cheat sheets, one per module

One picture you can walk around in 3D, with every command, the key words, common errors and interview questions. Open the interactive page, or print the PDF and pin it above your desk. 📌

| Module | Interactive page | PDF |
|---|---|---|
| Module 1: Foundations & The Local AI Sandbox | [Open](https://baytalhikmah2026.github.io/sovereign-ai-infrastructure-labs/cheatsheets/module-01.html) | [PDF](cheatsheets/Module%201%20Cheat%20Sheet.pdf) |
| Module 2: Enterprise Containerization & GitOps | [Open](https://baytalhikmah2026.github.io/sovereign-ai-infrastructure-labs/cheatsheets/module-02.html) | [PDF](cheatsheets/Module%202%20Cheat%20Sheet.pdf) |
| Module 3: Accelerated Compute Fundamentals | [Open](https://baytalhikmah2026.github.io/sovereign-ai-infrastructure-labs/cheatsheets/module-03.html) | [PDF](cheatsheets/Module%203%20Cheat%20Sheet.pdf) |
| Module 4: Distributed Training Networks | [Open](https://baytalhikmah2026.github.io/sovereign-ai-infrastructure-labs/cheatsheets/module-04.html) | [PDF](cheatsheets/Module%204%20Cheat%20Sheet.pdf) |
| Module 5: Serving Infrastructure & Inference Scaling | [Open](https://baytalhikmah2026.github.io/sovereign-ai-infrastructure-labs/cheatsheets/module-05.html) | [PDF](cheatsheets/Module%205%20Cheat%20Sheet.pdf) |
| Module 6: Hardware-Rooted Security & Zero Trust AI | [Open](https://baytalhikmah2026.github.io/sovereign-ai-infrastructure-labs/cheatsheets/module-06.html) | [PDF](cheatsheets/Module%206%20Cheat%20Sheet.pdf) |
| Module 7: Sovereign Data Pipelines & Vector Architectures | [Open](https://baytalhikmah2026.github.io/sovereign-ai-infrastructure-labs/cheatsheets/module-07.html) | [PDF](cheatsheets/Module%207%20Cheat%20Sheet.pdf) |
| Module 8: Agentic Orchestration & MCP | [Open](https://baytalhikmah2026.github.io/sovereign-ai-infrastructure-labs/cheatsheets/module-08.html) | [PDF](cheatsheets/Module%208%20Cheat%20Sheet.pdf) |
| Module 9: Observability, Resilience & FinOps | [Open](https://baytalhikmah2026.github.io/sovereign-ai-infrastructure-labs/cheatsheets/module-09.html) | [PDF](cheatsheets/Module%209%20Cheat%20Sheet.pdf) |
| Module 10: Sovereign Deployment & Decentralized Research | [Open](https://baytalhikmah2026.github.io/sovereign-ai-infrastructure-labs/cheatsheets/module-10.html) | [PDF](cheatsheets/Module%2010%20Cheat%20Sheet.pdf) |

## Module 1: Foundations & The Local AI Sandbox

- [Lab 1: Architecting the Baseline: System Requirements and CLI Tooling](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-01)
- [Lab 2: Containerization Deep Dive: Docker, containerd, and cgroups](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-02)
- [Lab 3: Virtualizing CPU and Memory Limits for AI Workloads](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-03)
- [Lab 4: Bootstrapping K3s: Your First Lightweight Cluster](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-04)
- [Lab 5: Pod Topologies and Ephemeral Storage for ML Data](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-05)
- [Lab 6: Local Networking: CoreDNS and Internal Load Balancing](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-06)
- [Lab 7: Persistent Volumes: Mounting Local Data Lakes](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-07)
- [Lab 8: Deploying the Inferencing Engine: Local vLLM Sandbox](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-08)
- [Lab 9: Exposing the API: Ingress Controllers and Local DNS](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-09)
- [Lab 10: Initial Success Milestone — Bypassing the Cloud with a Local Chat API](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-10)

## Module 2: Enterprise Containerization & GitOps

- [Lab 11: Production Kubernetes: Migrating K3s from Sandbox to Multi-Node Cluster](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-11)
- [Lab 12: Helm Chart Mastery for ML Workloads](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-12)
- [Lab 13: Infrastructure as Code: Terraform State for AI Clusters](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-13)
- [Lab 14: GitOps Synchronization: FluxCD for Continuous Delivery](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-14)
- [Lab 15: RBAC for AI Teams: Restricting Namespace Access](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-15)
- [Lab 16: Advanced Ingress Traffic Routing and Rate Limiting](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-16)
- [Lab 17: Zero-Trust Foundations: Cert-Manager and mTLS](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-17)
- [Lab 18: Calico Network Policies: Isolating Training Pods](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-18)
- [Lab 19: Log Streaming: Fluent Bit for Stochastic AI Events](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-19)
- [Lab 20: The Metrics Server: Preparing for Auto-Scaling](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-20)

## Module 3: Accelerated Compute Fundamentals (GPUs & TPUs)

- [Lab 21: Compiling and Injecting CUDA Drivers into K8s](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-21)
- [Lab 22: Deploying the NVIDIA Device Plugin and Node Feature Discovery](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-22)
- [Lab 23: Multi-Instance GPU (MIG): Slicing Hopper Architecture](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-23)
- [Lab 24: AMD ROCm Equivalencies: Configuring MI300X Nodes](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-24)
- [Lab 25: Taints, Tolerations, and Node Affinity for GPU Scheduling](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-25)
- [Lab 26: Resource Quotas—Preventing GPU Starvation](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-26)
- [Lab 27: Telemetry Deep Dive: NVIDIA DCGM Exporter](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-27)
- [Lab 28: Spot Instance Fleets: Cost-Effective Node Provisioning](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-28)
- [Lab 29: Horizontal Pod Autoscaling (HPA) via Custom Metrics](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-29)
- [Lab 30: Karpenter: Just-in-Time GPU Node Provisioning](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-30)

## Module 4: Distributed Training Networks

- [Lab 31: Architecting Ray: Head Nodes, Worker Nodes, and KubeRay](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-31)
- [Lab 32: Submitting Ray Core Jobs: Distributed Python](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-32)
- [Lab 33: Distributed Data Loading and Memory Mapping](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-33)
- [Lab 34: PyTorch FSDP (Fully Sharded Data Parallel) Concepts](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-34)
- [Lab 35: The Quantum Highway: Configuring InfiniBand and RoCEv2](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-35)
- [Lab 36: NCCL Backend Optimization on Kubernetes](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-36)
- [Lab 37: Multi-Node Gradient Descent — The Symphony of Weights](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-37)
- [Lab 38: Volcano Scheduler: Gang Scheduling for Distributed Training](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-38)
- [Lab 39: Fault Tolerance: Persistent Checkpointing to S3](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-39)
- [Lab 40: Orchestrating Megatron-LM for Billion-Parameter Scale](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-40)

## Module 5: Serving Infrastructure & Inference Scaling

- [Lab 41: Triton Inference Server: Multi-Framework Serving](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-41)
- [Lab 42: Memory Orchestration for Hyper-Scale Inference](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-42)
- [Lab 43: Compiling Engines with TensorRT-LLM](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-43)
- [Lab 44: MLflow: Centralizing the Model Registry](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-44)
- [Lab 45: Multi-LoRA Architecture: Serving Adapters Dynamically](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-45)
- [Lab 46: Semantic Routing: Directing Prompts by Intent](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-46)
- [Lab 47: The Memory Architect — KV Cache Optimization and Cross-Node Sharing](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-47)
- [Lab 48: Speculative Decoding: Accelerating Time-To-First-Token](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-48)
- [Lab 49: Envoy Proxy: Advanced Load Balancing for gRPC](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-49)
- [Lab 50: Blue/Green Deployments for Zero-Downtime Model Updates](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-50)

## Module 6: Hardware-Rooted Security & Zero Trust AI

- [Lab 51: Designing the Zero Trust Mesh: Istio Integration](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-51)
- [Lab 52: Hardware Keys: vTPM Integration for K8s Nodes](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-52)
- [Lab 53: Confidential Containers (CoCo): AMD SEV-SNP and Intel TDX](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-53)
- [Lab 54: SPIFFE/SPIRE: Cryptographic Identity for AI Workloads](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-54)
- [Lab 55: Encrypted Enclaves: Running Inference in the Dark](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-55)
- [Lab 56: Sigstore and Cosign: Container Image Provenance](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-56)
- [Lab 57: Falco—Runtime Threat Detection on GPU Nodes](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-57)
- [Lab 58: Data-in-Use Encryption: Protecting Weights in VRAM](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-58)
- [Lab 59: Defending the API Layer: Real-Time Prompt Injection Protection](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-59)
- [Lab 60: Penetration Testing the Inference Endpoint](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-60)

## Module 7: Sovereign Data Pipelines & Vector Architectures

- [Lab 61: Vector Database Topologies: Scale and Sharding](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-61)
- [Lab 62: Deploying Milvus Multi-Node on Kubernetes: The Scalable Neural Memory](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-62)
- [Lab 63: Kafka Streaming: Real-Time RAG Ingestion](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-63)
- [Lab 64: Pydantic Data Validation at the Network Edge](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-64)
- [Lab 65: Anonymization Proxies: GDPR-Compliant Data Masking](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-65)
- [Lab 66: Data Provenance: Cryptographic Hashing of Training Sets](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-66)
- [Lab 67: Sovereign Storage Tiers: S3 High Availability with SeaweedFS](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-67)
- [Lab 68: Disaster Recovery—Velero Backups for Vector Stores](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-68)
- [Lab 69: The Global Neural Bridge — Cross-Region Active-Active Replication](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-69)
- [Lab 70: Enforcing Data Residency Policies with Kyverno](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-70)

## Module 8: Agentic Orchestration & the Model Context Protocol

- [Lab 71: The Model Context Protocol (MCP) Architecture Review](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-71)
- [Lab 72: Building the First MCP Server: Exposing Internal Databases](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-72)
- [Lab 73: The Master Orchestrator — MCP Client Configuration and Prompt Routing](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-73)
- [Lab 74: Shifting from LangChain to Native Execution Protocols](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-74)
- [Lab 75: Tool Calling at Scale: Validating Output Artifacts](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-75)
- [Lab 76: The Persistence Engine — Stateful Agents with Redis](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-76)
- [Lab 77: Fortifying the Edge: Sandboxing Execution Environments for Agent Tools](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-77)
- [Lab 78: Enterprise Webhook Integrations (Jira, GitHub, Slack)](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-78)
- [Lab 79: The Governor of the Swarm: Rate Limiting and Token Throttling](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-79)
- [Lab 80: Multi-Agent Swarm Orchestration under High Load](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-80)

## Module 9: Enterprise Observability, Resilience & FinOps

- [Lab 81: Prometheus Stack for AI Infrastructure](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-81)
- [Lab 82: Grafana Mastery: Visualizing DCGM and Latency](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-82)
- [Lab 83: OpenTelemetry: Distributed Tracing for RAG Pipelines](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-83)
- [Lab 84: Surgical Precision: Profiling GPU Memory Leaks in Production](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-84)
- [Lab 85: Cost Allocation: OpenCost for Namespace Billing](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-85)
- [Lab 86: Advanced Spot Fleet Automation Strategies](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-86)
- [Lab 87: FinOps for LLMs: Tracking Cost Per Token Request](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-87)
- [Lab 88: The Architect’s Resilience: Chaos Engineering on GPU Nodes](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-88)
- [Lab 89: Automating Incident Response Runbooks: The Self-Healing GPU Fabric](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-89)
- [Lab 90: Generating DORA Compliance Dashboards and Reports](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-90)

## Module 10: Sovereign Deployment & Decentralized Research

- [Lab 91: Multi-Cluster Federation (KubeFed and Karmada)](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-91)
- [Lab 92: Compliance-as-Code: Automating EU AI Act Risk Tiering](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-92)
- [Lab 93: Sovereign Cloud Interoperability (Gaia-X Standards)](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-93)
- [Lab 94: The Air-Gapped Architecture: Offline Model Serving](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-94)
- [Lab 95: Decentralized Model Training over WAN](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-95)
- [Lab 96: Federated Learning Pipelines across Multiple Organizations](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-96)
- [Lab 97: Global Traffic Management and Border-Aware Routing](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-97)
- [Lab 98: The Ghost in the Machine: Physical Hardware Lifecycle](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-98)
- [Lab 99: The Architect's Review: Auditing the Entire Stack](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-99)
- [Lab 100: The Sovereign Blackwell Architecture Capstone](https://github.com/baytalhikmah2026/sovereign-ai-infrastructure-labs/tree/lab-100)

## 🎓 The full course

The videos and the full step-by-step guide for every lab are in the Udemy course [AI Infrastructure Bootcamp: GPUs, Kubernetes, Security](https://www.udemy.com/course/ai-infrastructure/) by Bayt Al Hikmah.

---

Stuck on a lab? Ask in the course Q&A, we read every question. 💬 Enjoy the build! 🎉
