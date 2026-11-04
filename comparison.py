def issue_key(issue):

    return (
        issue.get("category"),
        issue.get("title"),
        issue.get("message")
    )


def compare_issues(previous_issues, current_issues):

    previous_map = {
        issue_key(issue): issue
        for issue in previous_issues
    }

    current_map = {
        issue_key(issue): issue
        for issue in current_issues
    }

    previous_keys = set(previous_map.keys())
    current_keys = set(current_map.keys())

    fixed = previous_keys - current_keys
    new = current_keys - previous_keys
    unchanged = previous_keys & current_keys

    return {
        "fixed": [
            previous_map[key]
            for key in fixed
        ],
        "new": [
            current_map[key]
            for key in new
        ],
        "unchanged": [
            current_map[key]
            for key in unchanged
        ]
    }


def compare_scores(previous_score, current_score):

    difference = current_score - previous_score

    if difference > 0:
        status = "improved"

    elif difference < 0:
        status = "decreased"

    else:
        status = "unchanged"

    return {
        "previous": previous_score,
        "current": current_score,
        "difference": difference,
        "status": status
    }


def compare_categories(
    previous_categories,
    current_categories
):

    categories = (
        set(previous_categories.keys())
        | set(current_categories.keys())
    )

    comparison = {}

    for category in categories:

        previous = previous_categories.get(
            category,
            100
        )

        current = current_categories.get(
            category,
            100
        )

        comparison[category] = {
            "previous": previous,
            "current": current,
            "difference": current - previous
        }

    return comparison


def build_evolution_report(
    previous_submission,
    current_submission,
    previous_issues,
    current_issues,
    previous_categories,
    current_categories
):

    score_comparison = compare_scores(
        previous_submission["score"],
        current_submission["score"]
    )

    issue_comparison = compare_issues(
        previous_issues,
        current_issues
    )

    category_comparison = compare_categories(
        previous_categories,
        current_categories
    )

    return {
        "score": score_comparison,
        "issues": issue_comparison,
        "categories": category_comparison,
        "fixed_count": len(
            issue_comparison["fixed"]
        ),
        "new_count": len(
            issue_comparison["new"]
        ),
        "unchanged_count": len(
            issue_comparison["unchanged"]
        )
    }