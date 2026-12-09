"""Score retrieval accuracy and answer accuracy, then write eval/report.md."""

from __future__ import annotations

import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from app.agent import run_agent
from app.config import ROOT, UNKNOWN_ANSWER
from app.retrieve import ranked_hits

QUESTIONS_PATH = ROOT / "eval" / "questions.json"
REPORT_PATH = ROOT / "eval" / "report.md"


def load_questions() -> list[dict]:
    return json.loads(QUESTIONS_PATH.read_text(encoding="utf-8"))


def _matches(citation: dict, spec: dict) -> bool:
    if citation["document_id"] != spec["document_id"]:
        return False
    needle = spec.get("section_contains", "")
    if needle and needle.casefold() not in citation["section"].casefold():
        return False
    version = spec.get("version_contains", "")
    if version and version not in citation["version"]:
        return False
    return True


def _phrases(item: dict) -> list[str]:
    if item.get("phrases"):
        return item["phrases"]
    if item.get("phrase"):
        return [item["phrase"]]
    return []


def _retrieval_ok(item: dict, result: dict) -> bool:
    citations = result["citations"]
    if item["expect"] == "answered":
        accept = item.get("accept") or []
        if not citations or not accept:
            return False
        if item.get("require_all"):
            return all(any(_matches(citation, spec) for citation in citations) for spec in accept)
        return any(any(_matches(citation, spec) for citation in citations) for spec in accept)
    hidden = item.get("hidden_document_id")
    if hidden and any(citation["document_id"] == hidden for citation in citations):
        return False
    return not citations


def _answer_ok(item: dict, result: dict, retrieval_ok: bool) -> bool:
    forbidden = item.get("must_not_contain") or []
    body = result["answer"].casefold()
    hidden_ok = all(piece.casefold() not in body for piece in forbidden)
    if item["expect"] == "answered":
        phrases = [phrase.casefold() for phrase in _phrases(item)]
        return (
            retrieval_ok
            and result["outcome"] == "answered"
            and hidden_ok
            and all(phrase in body for phrase in phrases)
        )
    return (
        result["outcome"] == "unknown"
        and result["answer"] == UNKNOWN_ANSWER
        and not result["citations"]
        and hidden_ok
    )


def score(questions: list[dict] | None = None) -> dict:
    rows = []
    for item in questions or load_questions():
        result = run_agent(item["question"], item["team"])
        retrieval_ok = _retrieval_ok(item, result)
        answer_ok = _answer_ok(item, result, retrieval_ok)
        debug = ""
        if not retrieval_ok or not answer_ok:
            hits = ranked_hits(item["question"], item["team"], limit=3)
            debug = ", ".join(
                f"{hit['document_id']}#{hit['section']} overlap={hit['overlap']:.2f} relevant={hit['relevant']}"
                for hit in hits
            ) or "no hits"
        cited = "; ".join(
            f"{citation['document_id']}#{citation['section']}" for citation in result["citations"]
        )
        rows.append(
            {
                "id": item["id"],
                "team": item["team"],
                "category": item["category"],
                "expect": item["expect"],
                "retrieval_ok": retrieval_ok,
                "answer_ok": answer_ok,
                "rewrites": result["rewrites"],
                "outcome": result["outcome"],
                "cited": cited,
                "debug": debug,
            }
        )
    total = len(rows) or 1
    retrieval_hits = sum(1 for row in rows if row["retrieval_ok"])
    answer_hits = sum(1 for row in rows if row["answer_ok"])
    return {
        "rows": rows,
        "total": len(rows),
        "retrieval_hits": retrieval_hits,
        "answer_hits": answer_hits,
        "retrieval_accuracy": retrieval_hits / total,
        "answer_accuracy": answer_hits / total,
        "failures": [row for row in rows if not row["retrieval_ok"] or not row["answer_ok"]],
    }


def _pct(value: float) -> str:
    return f"{value * 100:.1f}%"


def render_report(summary: dict) -> str:
    by_category: dict[str, list[dict]] = defaultdict(list)
    for row in summary["rows"]:
        by_category[row["category"]].append(row)
    generated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        "# Evaluation report",
        "",
        f"Generated: {generated}",
        "",
        "Questions are answered by the LangGraph agent with the team fixed the way the API key would fix it. "
        "A hidden document is correct only when the reply is the same generic refusal as a missing document "
        "and the hidden document is not cited.",
        "",
        "## Scores",
        "",
        f"- Questions: {summary['total']}",
        f"- Retrieval accuracy: **{_pct(summary['retrieval_accuracy'])}** ({summary['retrieval_hits']}/{summary['total']})",
        f"- Answer accuracy: **{_pct(summary['answer_accuracy'])}** ({summary['answer_hits']}/{summary['total']})",
        "",
        "Retrieval accuracy is the share of questions whose top citation is the gold section, "
        "or which return no citation when the gold label is unknown.",
        "Answer accuracy also requires the gold phrase in that cited section, or the exact reply `I don't know.` "
        "with none of the forbidden phrases. Answers are copied from the cited section, so the two scores "
        "match when retrieval is right and the phrase lives in that section.",
        "",
        "## By category",
        "",
        "| Category | Questions | Retrieval | Answer |",
        "| --- | ---: | ---: | ---: |",
    ]
    for category in ("part_a", "part_b", "part_c", "part_d"):
        group = by_category.get(category, [])
        if not group:
            continue
        retrieval = sum(1 for row in group if row["retrieval_ok"])
        answer = sum(1 for row in group if row["answer_ok"])
        lines.append(f"| {category} | {len(group)} | {retrieval}/{len(group)} | {answer}/{len(group)} |")
    lines.extend(
        [
            "",
            "## Questions",
            "",
            "| Id | Team | Category | Retrieval | Answer | Rewrites | Cited |",
            "| --- | --- | --- | --- | --- | ---: | --- |",
        ]
    )
    for row in summary["rows"]:
        lines.append(
            "| {id} | {team} | {category} | {retrieval} | {answer} | {rewrites} | {cited} |".format(
                id=row["id"],
                team=row["team"],
                category=row["category"],
                retrieval="pass" if row["retrieval_ok"] else "fail",
                answer="pass" if row["answer_ok"] else "fail",
                rewrites=row["rewrites"],
                cited=row["cited"] or "—",
            )
        )
    if summary["failures"]:
        lines.extend(["", "## Failures", ""])
        for row in summary["failures"]:
            lines.append(f"- `{row['id']}` ({row['team']}): {row['debug']}")
    lines.append("")
    return "\n".join(lines)


def write_report(summary: dict | None = None) -> Path:
    summary = summary or score()
    REPORT_PATH.write_text(render_report(summary), encoding="utf-8", newline="\n")
    return REPORT_PATH


def main() -> None:
    summary = score()
    path = write_report(summary)
    print(
        f"retrieval accuracy {summary['retrieval_accuracy'] * 100:.1f}% "
        f"({summary['retrieval_hits']}/{summary['total']})"
    )
    print(
        f"answer accuracy {summary['answer_accuracy'] * 100:.1f}% "
        f"({summary['answer_hits']}/{summary['total']})"
    )
    for row in summary["failures"]:
        print(f"FAIL {row['id']}: {row['debug']}")
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
