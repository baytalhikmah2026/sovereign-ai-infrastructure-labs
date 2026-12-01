#!/usr/bin/env python3
"""Lab 92: Meridian Bank's EU AI Act register, built from the cluster itself.

Usage (on sovereign-01):
    kubectl get deployments,statefulsets,rollouts.argoproj.io -A -o json \
      | python3 compliance/ai-act/register.py > ~/ai-act-register.json

Reads every workload in the AI service namespaces, takes its risk tier (Pod template label
ai.meridian.bank/risk-tier) and its purpose (annotation ai.meridian.bank/purpose), and writes a
JSON register: one entry per AI system with the obligations of its tier, the supporting parts
that are outside the AI Act, and anything that has not declared a tier yet.
Only the Python standard library is used. Exit code 1 if something is undeclared.
"""
import json
import sys
from collections import Counter
from datetime import datetime, timezone

SCOPE = ["ai-serving", "ai-agents"]
TIER_LABEL = "ai.meridian.bank/risk-tier"
PURPOSE = "ai.meridian.bank/purpose"

# What each tier asks of the bank (Regulation (EU) 2024/1689). Article 4 (AI literacy of the
# staff who run and use AI) applies to every AI system, whatever its tier.
OBLIGATIONS = {
    "prohibited": [
        "Article 5: a prohibited practice; it may not be placed on the market, put into service or used",
    ],
    "high": [
        "Article 9: risk management system",
        "Article 10: data and data governance",
        "Article 11 and Annex IV: technical documentation",
        "Article 12: automatic logs (record-keeping)",
        "Article 13: instructions and transparency for deployers",
        "Article 14: human oversight",
        "Article 15: accuracy, robustness and cybersecurity",
        "Article 26: deployer duties (use as instructed, monitor, keep logs)",
        "Article 27: fundamental rights impact assessment (deployers using credit scoring, Annex III 5(b))",
        "Article 49: registration in the EU database",
    ],
    "limited": [
        "Article 50: tell people they are talking to an AI; mark AI-generated content",
    ],
    "minimal": [
        "No mandatory obligations; voluntary codes of conduct (Article 95)",
    ],
}
ALL_TIERS = ["prohibited", "high", "limited", "minimal"]


def entry(item):
    meta = item["metadata"]
    template = item.get("spec", {}).get("template", {}).get("metadata", {})
    labels = template.get("labels", {})
    annotations = template.get("annotations", {})
    containers = item.get("spec", {}).get("template", {}).get("spec", {}).get("containers", [])
    return {
        "name": meta["name"],
        "namespace": meta["namespace"],
        "kind": item["kind"],
        "tier": labels.get(TIER_LABEL, ""),
        "purpose": annotations.get(PURPOSE, "not stated"),
        "replicas": item.get("spec", {}).get("replicas", 1),
        "images": sorted({c.get("image", "") for c in containers}),
    }


def main() -> int:
    items = [i for i in json.load(sys.stdin)["items"] if i["metadata"]["namespace"] in SCOPE]
    systems, outside, undeclared = [], [], []
    for item in sorted(items, key=lambda i: (i["metadata"]["namespace"], i["metadata"]["name"])):
        e = entry(item)
        if e["tier"] in ALL_TIERS:
            e["obligations"] = OBLIGATIONS[e["tier"]]
            systems.append(e)
        elif e["tier"] == "not-ai":
            outside.append({k: e[k] for k in ("name", "namespace", "kind", "purpose")})
        else:
            undeclared.append({k: e[k] for k in ("name", "namespace", "kind")})

    register = {
        "title": "Meridian Bank: EU AI Act register of AI systems",
        "regulation": "Regulation (EU) 2024/1689 (Artificial Intelligence Act)",
        "role": "provider and deployer (own systems, used in-house)",
        "generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "scope_namespaces": SCOPE,
        "applies_to_all": "Article 4: AI literacy for the staff who run and use these systems",
        "summary": {t: Counter(s["tier"] for s in systems).get(t, 0) for t in ALL_TIERS}
        | {"outside_ai_act": len(outside), "undeclared": len(undeclared)},
        "systems": systems,
        "outside_ai_act": outside,
        "undeclared": undeclared,
    }
    json.dump(register, sys.stdout, indent=2)
    sys.stdout.write("\n")
    s = register["summary"]
    print(
        f"AI systems: {len(systems)} (high {s['high']}, limited {s['limited']}, minimal {s['minimal']}, "
        f"prohibited {s['prohibited']}); outside the AI Act: {len(outside)}; undeclared: {len(undeclared)}",
        file=sys.stderr,
    )
    for u in undeclared:
        print(f"  undeclared: {u['namespace']}/{u['name']} ({u['kind']})", file=sys.stderr)
    return 1 if undeclared else 0


if __name__ == "__main__":
    sys.exit(main())
