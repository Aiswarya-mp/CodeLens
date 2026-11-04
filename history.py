from db import connection


def get_next_version(user_id):

    cursor = connection.cursor()

    sql = """
        SELECT COALESCE(MAX(version_number), 0)
        FROM code_submissions
        WHERE user_id = %s
    """

    cursor.execute(sql, (user_id,))

    result = cursor.fetchone()

    cursor.close()

    return result[0] + 1


def save_submission(
    user_id,
    code,
    score,
    issues,
    category_scores
):

    version_number = get_next_version(user_id)

    cursor = connection.cursor()

    sql = """
        INSERT INTO code_submissions
        (
            user_id,
            version_number,
            code,
            score,
            issue_count
        )
        VALUES (%s, %s, %s, %s, %s)
    """

    cursor.execute(
        sql,
        (
            user_id,
            version_number,
            code,
            score,
            len(issues)
        )
    )

    submission_id = cursor.lastrowid

    category_sql = """
        INSERT INTO submission_category_scores
        (
            submission_id,
            category,
            score
        )
        VALUES (%s, %s, %s)
    """

    for category, category_score in category_scores.items():

        cursor.execute(
            category_sql,
            (
                submission_id,
                category,
                category_score
            )
        )

    issue_sql = """
        INSERT INTO submission_issues
        (
            submission_id,
            category,
            title,
            line_number,
            message,
            why,
            how,
            example,
            severity
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    """

    for issue in issues:

        cursor.execute(
            issue_sql,
            (
                submission_id,
                issue.get("category"),
                issue.get("title"),
                issue.get("line"),
                issue.get("message"),
                issue.get("why"),
                issue.get("how"),
                issue.get("example"),
                issue.get("severity")
            )
        )

    connection.commit()

    cursor.close()

    return submission_id, version_number


def get_previous_submission(user_id):

    cursor = connection.cursor(dictionary=True)

    sql = """
        SELECT *
        FROM code_submissions
        WHERE user_id = %s
        ORDER BY version_number DESC
        LIMIT 1
    """

    cursor.execute(sql, (user_id,))

    result = cursor.fetchone()

    cursor.close()

    return result


def get_submission(user_id, submission_id):

    cursor = connection.cursor(dictionary=True)

    sql = """
        SELECT *
        FROM code_submissions
        WHERE id = %s
        AND user_id = %s
    """

    cursor.execute(
        sql,
        (
            submission_id,
            user_id
        )
    )

    result = cursor.fetchone()

    cursor.close()

    return result


def get_submission_categories(submission_id):

    cursor = connection.cursor(dictionary=True)

    sql = """
        SELECT category, score
        FROM submission_category_scores
        WHERE submission_id = %s
    """

    cursor.execute(
        sql,
        (submission_id,)
    )

    result = cursor.fetchall()

    cursor.close()

    return result


def get_submission_issues(submission_id):

    cursor = connection.cursor(dictionary=True)

    sql = """
        SELECT
            category,
            title,
            line_number,
            message,
            why,
            how,
            example,
            severity
        FROM submission_issues
        WHERE submission_id = %s
    """

    cursor.execute(
        sql,
        (submission_id,)
    )

    result = cursor.fetchall()

    cursor.close()

    return result


def get_submission_history(user_id):

    cursor = connection.cursor(dictionary=True)

    sql = """
        SELECT
            id,
            version_number,
            score,
            issue_count,
            created_at
        FROM code_submissions
        WHERE user_id = %s
        ORDER BY version_number DESC
    """

    cursor.execute(sql, (user_id,))

    result = cursor.fetchall()

    cursor.close()

    return result