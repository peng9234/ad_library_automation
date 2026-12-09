"""Rule results, release eligibility, and machine/human-readable audit evidence."""

from collections import Counter
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
import json
from pathlib import Path

RULE_COUNTS = {"R1-SPEC": 7, "R2-SCH": 7, "R3-PCB": 14, "R4-3D": 5, "R5-XREF": 5, "R6-REG": 6}
RULE_IDS = tuple(f"{prefix}-{i:03d}" for prefix, count in RULE_COUNTS.items() for i in range(1, count+1))


@dataclass(frozen=True)
class RuleResult:
    rule_id: str
    title: str
    severity: str
    status: str
    detail: str
    remediation: str = ""
    threshold_ref: str | None = None
    waiver: dict | None = None


@dataclass
class AuditReport:
    spec_path: Path
    output_dir: Path
    ruleset_version: int
    rules: list[RuleResult] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    evidence: dict = field(default_factory=dict)
    part_id: str | None = None
    category: str | None = None
    audited_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    @property
    def counts(self):
        return {severity: sum(r.status == "FAIL" and r.severity == severity for r in self.rules)
                + (len(self.errors) if severity == "BLOCKER" else 0)
                for severity in ("BLOCKER", "WARNING", "INFO")}

    @property
    def blocker_count(self):
        return self.counts["BLOCKER"]

    @property
    def warning_count(self):
        return self.counts["WARNING"]

    @property
    def passed(self):
        return (self.blocker_count == 0 and Counter(r.rule_id for r in self.rules) == Counter(RULE_IDS)
                and all(r.status in {"PASS", "FAIL", "WAIVED", "NA"} for r in self.rules))

    @property
    def json_path(self):
        return self.output_dir / "audit_report.json"

    @property
    def md_path(self):
        return self.output_dir / "audit_report.md"

    def as_dict(self):
        return dict(spec=str(self.spec_path), part_id=self.part_id, category=self.category,
                    audited_at=self.audited_at, ruleset_version=self.ruleset_version, passed=self.passed,
                    blocker_count=self.blocker_count, counts=self.counts,
                    statuses=dict(Counter(r.status for r in self.rules)), errors=self.errors,
                    evidence=self.evidence, rules=[asdict(result) for result in self.rules])


def _cell(value):
    return str(value).replace("|", r"\|").replace("\n", " ").replace("\r", " ")


def write_report(report):
    report.output_dir.mkdir(parents=True, exist_ok=True)
    report.json_path.write_text(json.dumps(report.as_dict(), ensure_ascii=False, indent=2, allow_nan=False)
                                + "\n", encoding="utf-8")
    # Keep Unicode here independent of PowerShell console encodings.
    lines = ["# AD23 \u72ec\u7acb\u5ba1\u67e5\u62a5\u544a", "",
             f"- \u5668\u4ef6 **{report.part_id or report.spec_path.stem}**",
             f"- \u7ed3\u8bba **{'PASS' if report.passed else 'FAIL'}**",
             "- " + " / ".join(f"{k} {v}" for k, v in report.counts.items()),
             f"- \u89c4\u5219\u7ed3\u679c {len(report.rules)} / {len(RULE_IDS)}",
             f"- \u5ba1\u67e5\u65f6\u95f4 {report.audited_at}"]
    if "overlay" in report.evidence:
        lines.append("- [2D/3D \u53e0\u56fe](overlay.png)")
    if report.errors:
        lines.extend(["", "## \u95e8\u7981\u9519\u8bef", "", *(f"- {error}" for error in report.errors)])
    lines.extend(["", "## \u89c4\u5219\u6c47\u603b", "",
                  "| \u89c4\u5219\u7ec4 | \u603b\u6570 | PASS | FAIL | WAIVED | NA |",
                  "| --- | ---: | ---: | ---: | ---: | ---: |"])
    for prefix, count in RULE_COUNTS.items():
        totals = Counter(row.status for row in report.rules if row.rule_id.startswith(prefix + "-"))
        figures = " | ".join(str(totals[k]) for k in ("PASS", "FAIL", "WAIVED", "NA"))
        lines.append(f"| {prefix} | {count} | {figures} |")
    lines.extend(["", "## \u9010\u6761\u7ed3\u679c", "",
                  "| \u89c4\u5219 | \u6807\u9898 | \u7ea7\u522b | \u7ed3\u679c | \u5b9e\u6d4b |",
                  "| --- | --- | --- | --- | --- |"])
    for r in report.rules:
        lines.append("| " + " | ".join(map(_cell, (r.rule_id, r.title, r.severity, r.status, r.detail))) + " |")
    lines.extend(["", "## \u4fee\u590d\u4e0e\u8c41\u514d", ""])
    for r in report.rules:
        if r.status == "FAIL":
            lines.append(f"- **{r.rule_id}** {r.detail} \u3002{r.remediation}")
        if r.waiver:
            lines.append(f"- **{r.rule_id}** {r.waiver['reason']} ({r.waiver['approved_by']})")
    report.md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
