"""Lab 99: the architect's review. One Markdown report from three sources of evidence.

Usage (on sovereign-01):  bash audit/collect.sh
                          python3 audit/audit.py ~/audit/raw > ~/audit/audit-report.md

1. CIS Kubernetes Benchmark: Trivy Operator's ClusterComplianceReport k8s-cis-1.23.
2. Policy results: every Kyverno PolicyReport, failures grouped by policy.
3. MCP connectivity map: which workloads in ai-agents can reach which MCP tool server over the
   network (from the NetworkPolicies), next to what the agent gateway's catalogue allows.
Only the Python standard library is used.
"""
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path


def load(raw: Path, name: str) -> dict:
    return json.loads((raw / name).read_text())


# ---------- 1. CIS ----------
def cis_section(cis: dict) -> list[str]:
    status = cis.get("status", {})
    summary = status.get("summary", {})
    checks = status.get("summaryReport", {}).get("controlCheck", [])
    failed = sorted((c for c in checks if c.get("totalFail")), key=lambda c: (c.get("severity", ""), c["id"]))
    lines = ["## 1. CIS Kubernetes Benchmark (k8s-cis-1.23, Trivy Operator)", "",
             f"Controls passed: **{summary.get('passCount', 0)}**, failed: **{summary.get('failCount', 0)}**.", ""]
    if failed:
        lines += ["| Control | Severity | Failed checks | Title |", "|---|---|---|---|"]
        lines += [f"| {c['id']} | {c.get('severity', '')} | {c['totalFail']} | {c.get('name', '')} |" for c in failed]
    lines += ["", "K3s runs the control plane inside one process, so some file and flag checks written for "
              "kubeadm clusters do not apply as written; read them with the K3s CIS hardening guide.", ""]
    return lines


# ---------- 2. Kyverno ----------
def policy_section(reports: dict) -> list[str]:
    results = Counter()
    failures = defaultdict(set)
    for report in reports.get("items", []):
        for r in report.get("results", []):
            results[r.get("result", "?")] += 1
            if r.get("result") == "fail":
                for res in r.get("resources", []) or [report.get("scope", {})]:
                    failures[r.get("policy", "?")].add(f"{res.get('namespace', '')}/{res.get('name', '?')}")
    lines = ["## 2. Policy reports (Kyverno)", "",
             "Results: " + ", ".join(f"{k} **{v}**" for k, v in sorted(results.items())) + ".", ""]
    if failures:
        lines += ["| Policy | Failing resources |", "|---|---|"]
        lines += [f"| {p} | {len(r)}: {', '.join(sorted(r)[:5])}{' ...' if len(r) > 5 else ''} |"
                  for p, r in sorted(failures.items())]
    else:
        lines += ["No failing results."]
    return lines + [""]


# ---------- 3. MCP connectivity ----------
def matches(selector: dict, labels: dict) -> bool:
    """Kubernetes label selector (matchLabels + matchExpressions) against a set of labels."""
    for k, v in (selector.get("matchLabels") or {}).items():
        if labels.get(k) != v:
            return False
    for e in selector.get("matchExpressions") or []:
        key, op, values = e["key"], e["operator"], e.get("values", [])
        if op == "In" and labels.get(key) not in values:
            return False
        if op == "NotIn" and key in labels and labels[key] in values:
            return False
        if op == "Exists" and key not in labels:
            return False
        if op == "DoesNotExist" and key in labels:
            return False
    return True


def peer_allows(peers, labels: dict, ns_labels: dict) -> bool:
    """Does one rule's from/to list let a Pod (in our own namespace) through? Ports are not checked."""
    if peers is None:
        return True  # a rule without from/to allows everyone
    for p in peers:
        if "ipBlock" in p:
            continue
        if "namespaceSelector" in p and not matches(p["namespaceSelector"], ns_labels):
            continue
        if "podSelector" in p and not matches(p["podSelector"], labels):
            continue
        return True
    return False


def allowed(policies, src: dict, dst: dict, ns_labels: dict) -> bool:
    """Both ends must agree: an Ingress rule on the target and an Egress rule on the source.
    In ai-agents a Calico default deny covers every Pod, so no rule means no traffic."""
    def direction(kind, owner, other, field):
        for pol in policies:
            spec = pol["spec"]
            if kind in spec.get("policyTypes", ["Ingress"]) and matches(spec.get("podSelector", {}), owner):
                if any(peer_allows(rule.get(field), other, ns_labels) for rule in spec.get(kind.lower(), [])):
                    return True
        return False
    return direction("Ingress", dst, src, "from") and direction("Egress", src, dst, "to")


def mcp_section(agents: dict, ns: dict, servers: dict) -> list[str]:
    items = agents.get("items", [])
    policies = [i for i in items if i["kind"] == "NetworkPolicy"]
    apps = {}
    for pod in (i for i in items if i["kind"] == "Pod"):
        labels = pod["metadata"].get("labels", {})
        if "app" in labels:
            apps.setdefault(labels["app"], labels)
    ns_labels = ns["metadata"].get("labels", {})
    mcp = sorted(a for a in apps if a.startswith("mcp-"))
    sources = sorted(a for a in apps if not a.startswith("mcp-"))
    catalogue = {f"mcp-{name}": cfg["allowed_tools"] for name, cfg in servers["servers"].items()}

    lines = ["## 3. MCP connectivity map (ai-agents)", "",
             "Can a workload open a network connection to an MCP tool server? (NetworkPolicies, any port)", "",
             "| Workload | " + " | ".join(mcp) + " |", "|---|" + "---|" * len(mcp)]
    direct = []
    for s in sources:
        cells = []
        for m in mcp:
            ok = allowed(policies, apps[s], apps[m], ns_labels)
            cells.append("yes" if ok else "no")
            if ok and s != "agent-gateway":
                direct.append((s, m))
        lines.append(f"| {s} | " + " | ".join(cells) + " |")
    lines += ["", "What the agent gateway's catalogue allows (servers.json, Lab 73):", ""]
    lines += [f"- {m}: {', '.join(t)}" for m, t in sorted(catalogue.items())]
    lines += ["", "### Findings", ""]
    if direct:
        lines += [f"- **{s}** can reach **{m}** directly, around the gateway's allow-list and audit log."
                  for s, m in direct]
        lines += ["", "Recommendation: only `agent-gateway` should reach the MCP servers; narrow the "
                  "NetworkPolicy that opens the namespace (least privilege)."]
    else:
        lines += ["- Only the agent gateway reaches the MCP servers."]
    return lines + [""]


def main() -> None:
    raw = Path(sys.argv[1]).expanduser()
    out = [f"# Meridian Bank: stack audit, {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC", ""]
    out += cis_section(load(raw, "cis.json"))
    out += policy_section(load(raw, "policyreports.json"))
    out += mcp_section(load(raw, "ai-agents.json"), load(raw, "namespace.json"), load(raw, "servers.json"))
    print("\n".join(out))


if __name__ == "__main__":
    main()
