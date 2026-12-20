"""Reproduce the offline mvp10 comparison from approved local files."""
import csv
from hashlib import sha256
from html import escape
import json
from math import ceil
from pathlib import Path
from statistics import median
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / ".cache/evaluation/live/mvp10"
FINAL = RUN / "step10f"
OUT = FINAL / "report"
CONFIGS = "ABCD"
COLORS = ("#685391", "#006966", "#9d4a18", "#354892")


def read(path):
    return json.loads(path.read_bytes())


def check():
    approval = FINAL / "approval.json"
    if sha256(approval.read_bytes()).hexdigest() != "beda2353b2127327f91f8e47fb27a0643d0ae2b5239e2cc9ad53b847084abe88":
        raise ValueError("Approval changed")
    audit = FINAL / "audit.json"
    if sha256(audit.read_bytes()).hexdigest() != "52f3bb2ead40db50d5f409d28f2cbb55de84c1a4972eeee8825da87598dd5b7b":
        raise ValueError("Import audit changed")
    for sources in (read(approval)["source_hashes"], read(audit)["sha256"]):
        for name, expected in sources.items():
            if sha256((ROOT / name).read_bytes()).hexdigest() != expected:
                raise ValueError(f"Changed input {name}")


def summarize(x, scores, groups, mapping):
    g = groups[x]
    eligible = [s for s in scores if s["experiment"] == x and s["answerable"]]
    ranks, lengths, matched = [], [], []
    timings = {"generation_s": [], "retrieval_s": []}
    for s in eligible:
        record = read(RUN / "raw" / (s["key"] + ".json"))
        relevant = mapping[record["id"]][record["request"]["strategy"]]
        hits = record["rounds"][-1]["hits"][:5] if record["rounds"] else []
        positions = [i for i, h in enumerate(hits, 1) if h["chunk_id"] in relevant]
        ranks.append(1 / positions[0] if positions else 0)
        lengths.append(len(hits))
        matched.append(len(positions))
        for field in timings:
            timings[field].append(record["report"]["metrics"][field])
    n = len(eligible)
    released = g["answers"]
    recommendations = g["recommendations_assessed"] + g["ambiguous"]
    row = dict(config=x, eligible=n, hits=g["final_hit_pct"], chunk=g["final_recall_pct"],
               song=g["final_song_recall_pct"], selected_chunk=g["selected_recall_pct"],
               selected_song=g["selected_song_recall_pct"], ceiling=g["final_ceiling_pct"],
               rr_sum=sum(ranks), mrr=sum(ranks)/n, relevant=sum(matched), returned=sum(lengths),
               precision=100*sum(matched)/(5*n), faith=g["faithfulness_pct"],
               unsupported=100*g["unsupported"]/g["assessable"],
               contradicted=100*g["contradicted"]/g["assessable"],
               suitable=g["suitability_pct"], unsuitable=100*g["unsuitable"]/recommendations,
               ambiguous=100*g["ambiguous"]/recommendations, relevance=g["relevance_pct"],
               released_relevance=100*sum(s["relevance"] for s in eligible)/(2*released),
               completion=100*released/n, valid=g["citation_pct"],
               partial=100*sum(s["status"] == "partial_evidence" for s in eligible)/n,
               failures=100*g["validation_failure"]/n, violations=100*g["violation_count"]/recommendations,
               abstention=g["abstention_pct"], median=g["latency"]["median"], p95=g["latency"]["p95"],
               usd=g["usd"], per_attempt=g["mean_usd"], per_release=g["mean_answered_usd"],
               spend_per_release=g["usd"]/released)
    for field, values in timings.items():
        row[field+"_median"] = median(values)
        row[field+"_p95"] = sorted(values)[ceil(.95*n)-1]
    return row


def chart(name, title, subtitle, rows, series, limit, unit):
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 480" width="900" height="480">',
             '<rect width="900" height="480" fill="#faf9f6"/>',
             '<g font-family="Arial,sans-serif" fill="#261d38">']

    def label(x, y, text, size=16, anchor="start"):
        parts.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}">{escape(text)}</text>')

    label(32, 39, title, 26)
    label(32, 69, subtitle)
    for i in range(6):
        x = 222 + i*118
        parts.append(f'<path d="M{x} 106V454" stroke="#d1ccd6"/>')
        label(x, 99, f"{limit*i/5:g}{unit}", 14, "middle")
    for i, row in enumerate(rows):
        y = 121 + i*86
        label(40, y+34, row["config"], 24)
        for j, (key, caption) in enumerate(series):
            top = y + j*25
            width = row[key]*590/limit
            label(211, top+14, caption, 15, "end")
            parts.append(f'<rect x="222" y="{top}" width="{width}" height="17" fill="{COLORS[j]}"/>')
            label(230+width, top+14, f"{row[key]:.2f}{unit}", 15)
    parts.append("</g></svg>")
    save_svg(name, parts)


def save_svg(name, parts):
    svg = "\n".join(parts)
    ElementTree.fromstring(svg)
    (OUT / (name+".svg")).write_text(svg+"\n", encoding="utf-8")


def cost_chart(rows):
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 480" width="900" height="480">',
             '<rect width="900" height="480" fill="#faf9f6"/>',
             '<g font-family="Arial,sans-serif" fill="#261d38" font-size="16">',
             '<text x="32" y="39" font-size="26">Cost versus normalized relevance</text>',
             '<text x="32" y="69">Relevance (% of 36 points) · Suppressed answers earn zero · Detail view</text>']
    for i in range(6):
        y = 400 - 60*i
        x = 100 + 140*i
        parts += [f'<path d="M100 {y}H800 M{x} 100V400" stroke="#d1ccd6"/>',
                  f'<text x="51" y="{y+5}">{75+5*i}%</text>',
                  f'<text x="{x}" y="425" text-anchor="middle">{.00085+i*.0001:.5f}</text>']
    for row, color in zip(rows, COLORS, strict=True):
        x = 100 + (row["per_attempt"]-.00085)*1400000
        y = 400 - (row["relevance"]-75)*12
        parts += [f'<circle cx="{x}" cy="{y}" r="7" fill="{color}"/>',
                  f'<text x="{x+11}" y="{y+5}">{row["config"]}</text>']
    parts.append('<text x="450" y="461" text-anchor="middle">Reported USD per attempt · 20 per configuration · shared embedding excluded</text></g></svg>')
    save_svg("cost", parts)


def main():
    check()
    scores = read(FINAL / "scores.json")
    ratings = read(FINAL / "owner-ratings.json")
    expected = {f"Q{i:02}-{x}" for i in range(1, 21) for x in CONFIGS}
    if len(scores) != 80 or {s["key"] for s in scores} != expected:
        raise ValueError("Incomplete experiment")
    if len(ratings) != 502 or len({(r["key"], r["item"]) for r in ratings}) != 502:
        raise ValueError("Incomplete ratings")
    if any(r["score"] not in r["choices"] or not r["score"] for r in ratings):
        raise ValueError("Invalid score")
    groups = read(FINAL / "metrics.json")["groups"]
    mapping = read(RUN / "mapping.json")
    rows = [summarize(x, scores, groups, mapping) for x in CONFIGS]
    OUT.mkdir(exist_ok=True)
    with (OUT / "measures.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    chart("retrieval", "Retrieval quality at five", "18 answerable questions each · Mean per-question recall",
          rows, [("hits","Evidence hit"),("chunk","Chunk recall"),("song","Song recall")], 100, "%")
    chart("support", "Released claims and recommendations",
          "Claims A–D  104 / 100 / 84 / 76   ·   Clear recommendations  20 / 18 / 14 / 12   ·   5 ambiguous excluded",
          rows, [("faith","Faithfulness"),("suitable","Suitability")], 100, "%")
    chart("answers", "Answer relevance and completion",
          "36 relevance points and 18 eligible requests each · Includes partial evidence · Suppressions earn zero",
          rows, [("relevance","Relevance"),("completion","Completion")], 100, "%")
    chart("latency", "End-to-end latency", "18 answerable attempts each · Nearest-rank P95 equals the sample maximum",
          rows, [("median","Median"),("p95","P95")], 12, " s")
    cost_chart(rows)
    print("80 cases, 502 ratings, input hashes verified. Five SVG charts and measures.csv in", OUT)


if __name__ == "__main__":
    main()
