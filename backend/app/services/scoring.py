from typing import List, Dict, Any

LEVEL_GREEN = "GREEN"
LEVEL_YELLOW = "YELLOW"
LEVEL_RED = "RED"

CVSS_RED_THRESHOLD = 7.0


def level_from_score(score: int) -> str:
    if score <= 33:
        return LEVEL_GREEN
    if score <= 66:
        return LEVEL_YELLOW
    return LEVEL_RED


def aggregate_scores(module_results: List[Dict[str, Any]]) -> Dict[str, Any]:
    # Override: any CVSS > 7 leads RED overall
    for mr in module_results:
        for f in mr.get("findings", []):
            cvss = f.get("cvss")
            if cvss and cvss > CVSS_RED_THRESHOLD:
                return {
                    "overall_score": 100,
                    "overall_level": LEVEL_RED,
                    "reasons": ["High severity vulnerability detected (CVSS > 7)"]
                }

    total = 0.0
    weights = 0.0
    for mr in module_results:
        w = float(mr.get("weight", 1.0))
        total += float(mr.get("score", 0)) * w
        weights += w
    overall = int(round(total / weights)) if weights > 0 else 0
    return {
        "overall_score": overall,
        "overall_level": level_from_score(overall),
        "reasons": ["Weighted aggregation across modules"]
    }
