"""Keyword strata on whyStopped. Used ONLY to draw the pilot sample.

The confirmatory stop-reason category comes from dual LLM classification
(see PREREGISTRATION.md section 3), not from these regexes.
"""
import re

BUSINESS_FUNDING = re.compile(
    r"business|commercial|strateg|portfolio|\bcorporate|merger|acqui(red|sition)"
    r"|company('s)? decision|sponsor('s)? decision|decision (of|by) (the )?sponsor|sponsor decided"
    r"|re-?prioriti[sz]|priorit(y|ies|i[sz]ation)|development (program|plan)"
    r"|financ|\bfund|budget|licens|marketing",
    re.I,
)
ENROLLMENT = re.compile(
    r"enrol|recruit|accru|slow (in)?take"
    r"|insufficient (number of )?(participants|patients|subjects)"
    r"|lack of (eligible )?(participants|patients|subjects)",
    re.I,
)
# Any mention of trial data, even "not related to safety", removes a trial from the pure strata.
DATA = re.compile(
    r"efficac|futil|safety|adverse|toxic|interim|monitoring (board|committee)|dsmb|\bdmc\b|idmc"
    r"|benefit|\brisk|result|endpoint|end point|analys|death|mortality|side effect|outcome"
    r"|objective|not met|fail|response|effect",
    re.I,
)


def stratum(why_stopped):
    text = (why_stopped or "").strip()
    if not text:
        return "MISSING"
    b, e, d = bool(BUSINESS_FUNDING.search(text)), bool(ENROLLMENT.search(text)), bool(DATA.search(text))
    if d:
        return "DATA_MENTION"
    if b and e:
        return "MIXED"
    if b:
        return "BUSINESS_FUNDING"
    if e:
        return "ENROLLMENT"
    return "OTHER"
