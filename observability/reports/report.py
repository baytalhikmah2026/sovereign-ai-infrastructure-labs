"""Lab 90: Meridian Bank's ICT resilience report for DORA (EU Digital Operational Resilience Act).

Reads availability and answer rates from Prometheus and the incident log of the runbook bot
(Lab 89), works out incident counts and the mean time to recover, writes a PDF with
reportlab and stores it in s3://compliance/dora/. The summary is also printed to the log.
"""
import math
import os
from datetime import datetime, timedelta, timezone
from io import BytesIO

import httpx
import s3fs
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

PROMETHEUS = os.environ.get("PROMETHEUS_URL", "http://kube-prometheus-stack-prometheus.observability.svc:9090")
RUNBOOK_BOT = os.environ.get("RUNBOOK_BOT_URL", "http://runbook-bot.ai-agents.svc.cluster.local")
DAYS = int(os.environ.get("REPORT_DAYS", "1"))
BUCKET = os.environ.get("REPORT_BUCKET", "compliance")
# An incident counts as "major" here if it was critical or took longer than this to recover
MAJOR_MINUTES = int(os.environ.get("MAJOR_MINUTES", "120"))


def prometheus_value(query: str) -> float | None:
    response = httpx.get(f"{PROMETHEUS}/api/v1/query", params={"query": query}, timeout=20)
    response.raise_for_status()
    result = response.json()["data"]["result"]
    return float(result[0]["value"][1]) if result else None


def parse(stamp: str) -> datetime:
    return datetime.fromisoformat(stamp.replace("Z", "+00:00"))


def load_incidents(since: datetime) -> list[dict]:
    response = httpx.get(f"{RUNBOOK_BOT}/incidents", params={"limit": 500}, timeout=20)
    response.raise_for_status()
    incidents = []
    for item in response.json():
        started = parse(item["started"])
        if started < since:
            continue
        minutes = None
        if item.get("resolved"):
            minutes = (parse(item["resolved"]) - started).total_seconds() / 60
        major = item.get("severity") == "critical" or (minutes or 0) > MAJOR_MINUTES
        incidents.append({**item, "minutes": minutes, "major": major})
    return incidents


def percent(value: float | None) -> str:
    # NaN appears when nothing happened (for example 0 answered of 0 questions)
    return "no data" if value is None or math.isnan(value) else f"{value * 100:.2f}%"


def build_pdf(period: str, numbers: dict, incidents: list[dict]) -> bytes:
    styles = getSampleStyleSheet()
    story = [
        Paragraph("Meridian Bank: ICT operational resilience report", styles["Title"]),
        Paragraph(f"Regulation (EU) 2022/2554 (DORA). Scope: AI platform sovereign-eu. Period: {period}.", styles["Normal"]),
        Spacer(1, 12),
        Paragraph("1. Availability and service quality", styles["Heading2"]),
    ]
    summary = [
        ["Measure", "Value"],
        ["Model server availability", percent(numbers["vllm"])],
        ["Agent gateway availability", percent(numbers["gateway"])],
        ["Customer questions answered", percent(numbers["answered"])],
        ["ICT incidents (all)", str(numbers["count"])],
        ["Major incidents (to classify under Art. 18)", str(numbers["major"])],
        ["Mean time to recover", numbers["mttr"]],
        ["Incidents still open", str(numbers["open"])],
    ]
    story.append(table(summary))
    story += [Spacer(1, 12), Paragraph("2. Incident register", styles["Heading2"])]
    rows = [["Started (UTC)", "Alert", "Severity", "Recovered after", "Action", "Major"]]
    for item in incidents:
        rows.append([
            item["started"][:16].replace("T", " "),
            item.get("alertname", "?"),
            item.get("severity", "?"),
            "open" if item["minutes"] is None else f"{item['minutes']:.0f} min",
            Paragraph(item.get("action", "-")[:120], styles["BodyText"]),
            "yes" if item["major"] else "no",
        ])
    story.append(table(rows, widths=[85, 105, 55, 65, 150, 35]))
    story += [
        Spacer(1, 12),
        Paragraph(
            "Source: Prometheus (availability, answer rates) and the runbook bot's incident log. "
            "Major incidents must be classified and, where the criteria are met, reported to the "
            "competent authority within the deadlines of DORA Art. 19.",
            styles["Italic"],
        ),
    ]
    buffer = BytesIO()
    SimpleDocTemplate(buffer, pagesize=A4, title="DORA ICT resilience report").build(story)
    return buffer.getvalue()


def table(rows: list[list], widths: list[int] | None = None) -> Table:
    t = Table(rows, colWidths=widths, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f3a5f")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    return t


def main() -> None:
    now = datetime.now(timezone.utc)
    since = now - timedelta(days=DAYS)
    period = f"{since:%Y-%m-%d %H:%M} to {now:%Y-%m-%d %H:%M} UTC"
    incidents = load_incidents(since)
    recovered = [i["minutes"] for i in incidents if i["minutes"] is not None]
    numbers = {
        "vllm": prometheus_value('meridian:service_availability:ratio_1d{service="vllm"}'),
        "gateway": prometheus_value('meridian:service_availability:ratio_1d{service="agent-gateway"}'),
        "answered": prometheus_value("meridian:ask_success:ratio_1d"),
        "count": len(incidents),
        "major": sum(1 for i in incidents if i["major"]),
        "open": len(incidents) - len(recovered),
        "mttr": f"{sum(recovered) / len(recovered):.1f} min" if recovered else "no recovered incidents",
    }
    pdf = build_pdf(period, numbers, incidents)
    s3 = s3fs.S3FileSystem(endpoint_url=os.environ["S3_ENDPOINT"])
    path = f"{BUCKET}/dora/dora-report-{now:%Y-%m-%dT%H%M}.pdf"
    with s3.open(path, "wb") as target:
        target.write(pdf)
    print(f"DORA report for {period}")
    for key in ("vllm", "gateway", "answered"):
        print(f"  {key:9} {percent(numbers[key])}")
    print(f"  incidents {numbers['count']} (major {numbers['major']}, open {numbers['open']}), MTTR {numbers['mttr']}")
    print(f"  PDF: s3://{path} ({len(pdf)} bytes)")


if __name__ == "__main__":
    main()
