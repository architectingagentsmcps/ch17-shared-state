"""Scoped evidence reconciliation; not distributed consensus or a truth oracle."""

from dataclasses import asdict, dataclass
import json


@dataclass(frozen=True)
class Finding:
    tenant: str
    resource: str
    fact: str
    value: str
    source: str
    version: int


def reconcile(findings, *, tenant, resource, source_priority=None):
    if not findings or len(findings) > 32:
        raise ValueError("FINDING_COUNT_INVALID")
    retained = []
    for finding in findings:
        if not isinstance(finding, Finding):
            raise ValueError("FINDING_INVALID")
        if finding.tenant != tenant or finding.resource != resource:
            raise ValueError("FINDING_SCOPE_DENIED")
        if (any(not isinstance(value, str) or not value.strip() or len(value) > 500
                for value in (finding.tenant, finding.resource, finding.fact,
                              finding.value, finding.source))
                or type(finding.version) is not int or finding.version < 1):
            raise ValueError("FINDING_INVALID")
        if finding not in retained:
            retained.append(finding)
    if len({finding.fact for finding in retained}) != 1:
        raise ValueError("FACT_MISMATCH")
    provenance = {}
    for finding in retained:
        key = (finding.source, finding.version)
        if key in provenance and provenance[key] != finding.value:
            return {"status": "disputed", "value": None, "reason": "SOURCE_EQUIVOCATION",
                    "findings": [asdict(item) for item in retained]}
        provenance[key] = finding.value
    priority = {} if source_priority is None else dict(source_priority)
    if any(not isinstance(key, str) or type(rank) is not int or rank < 0
           for key, rank in priority.items()):
        raise ValueError("SOURCE_POLICY_INVALID")
    current = [finding for finding in retained if finding.version == max(
        item.version for item in retained if item.source == finding.source)]
    values = {finding.value for finding in current}
    status, value, reason = "disputed", None, "NO_AUTHORITATIVE_RESOLUTION"
    if len(values) == 1:
        status, value, reason = "agreed", next(iter(values)), "CURRENT_SOURCES_AGREE"
    else:
        ranked = [finding for finding in current if finding.source in priority]
        if ranked:
            best_rank = min(priority[finding.source] for finding in ranked)
            preferred = {finding.value for finding in ranked
                         if priority[finding.source] == best_rank}
            if len(preferred) == 1:
                status, value, reason = "resolved", next(iter(preferred)), "SERVER_SOURCE_POLICY"
    return {"status": status, "value": value, "reason": reason,
            "findings": [asdict(item) for item in retained]}


def main():
    findings = [Finding("blue", "Atlas", "budget", "120", "approved-ledger", 1),
                Finding("blue", "Atlas", "budget", "50", "draft-report", 2)]
    print(json.dumps({
        "without_policy": reconcile(findings, tenant="blue", resource="Atlas"),
        "with_policy": reconcile(findings, tenant="blue", resource="Atlas",
                                 source_priority={"approved-ledger": 0}),
        "qualification": "Synthetic source policy; source identity must be verified upstream.",
    }, indent=2))


if __name__ == "__main__":
    main()
