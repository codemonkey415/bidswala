"""Project scanning and rule-based filtering/scoring."""
from models import Project, BidRules


def score_project(project: Project, rules: BidRules) -> int:
    """Return a 0-100 match score. 0 means disqualified."""
    title_lower = project.title.lower()
    desc_lower = project.desc.lower()
    skills_lower = [s.lower() for s in project.skills]
    combined = title_lower + " " + desc_lower + " " + " ".join(skills_lower)

    # Hard exclusions
    for kw in rules.excluded_keywords:
        if kw.lower() in combined:
            return 0

    if project.min_budget < rules.min_budget:
        return 0

    if project.project_type.value not in rules.project_types:
        return 0

    # Scoring
    score = 50  # base

    # Keyword matches
    matched = sum(1 for kw in rules.required_keywords if kw.lower() in combined)
    score += min(30, matched * 10)

    # Verified client
    if project.verified:
        score += 10

    # Budget range bonus
    mid = (project.min_budget + project.max_budget) / 2
    if mid >= 1000:
        score += 10
    elif mid >= 500:
        score += 5

    # Fewer bids = less competition
    if project.bid_count < 10:
        score += 5
    elif project.bid_count > 40:
        score -= 10

    return max(0, min(100, score))


def filter_projects(projects: list[Project], rules: BidRules) -> list[Project]:
    result = []
    for p in projects:
        s = score_project(p, rules)
        p.score = s
        if s > 0:
            result.append(p)
    return sorted(result, key=lambda p: p.score, reverse=True)


def apply_rules(projects: list[Project], rules: BidRules) -> tuple[list[Project], list[Project]]:
    """Return (matched, skipped) lists, both with scores set."""
    matched, skipped = [], []
    for p in projects:
        s = score_project(p, rules)
        p.score = s
        if s >= rules.min_client_score:
            matched.append(p)
        else:
            skipped.append(p)
    matched.sort(key=lambda p: p.score, reverse=True)
    return matched, skipped
