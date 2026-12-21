from datetime import datetime, timedelta,timedelta 
import secrets

import ast
import io
import contextlib
import sys

from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from dotenv import load_dotenv

from authlib.integrations.flask_client import OAuth
import os

from db import connection
from analyzer import  analyze_code

from history import (
    save_submission,
    get_previous_submission,
    get_submission_categories,
    get_submission_issues,
    get_submission_history,
    get_submission
)

from comparison import build_evolution_report

from improver import generate_suggested_code

from werkzeug.security import generate_password_hash, check_password_hash

load_dotenv()

app=Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY")

app.permanent_session_lifetime=timedelta(days=30)

oauth = OAuth(app)

google=oauth.register(
    name="google",
    client_id=os.getenv("GOOGLE_CLIENT_ID"),
    client_secret=os.getenv("GOOGLE_CLIENT_SECRET"),
    server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
    client_kwargs={
        "scope": "openid email profile"
    }
)

@app.route("/login",methods=["GET","POST"])
def login_page():
    if request.method=="POST":
        email=request.form["email"]
        password=request.form["password"]
        cursor=connection.cursor()
        sql="SELECT id,name,email,password_hash FROM users WHERE email=%s"
        cursor.execute(sql, (email,))
        user = cursor.fetchone()

        if user and check_password_hash(user[3], password):

            remember=request.form.get("remember")


            session["user_id"] = user[0]
            session["user_name"] = user[1]

            if remember:
                session.permanent = True
            else:
                session.permanent = False


            return redirect(url_for("dashboard"))
        
        return "Invalid email or password"

    return render_template("login.html")

@app.route("/login/google")
def google_login():
    redirect_uri = "http://127.0.0.1:5000/auth/callback"
    return google.authorize_redirect(redirect_uri)

@app.route("/register",methods=["GET","POST"])
def register_page():
    if request.method=="POST":
        name=request.form["name"]
        email=request.form["email"]
        password=request.form["password"]

        cursor=connection.cursor()
        sql="INSERT INTO users (name,email,password_hash) VALUES (%s,%s,%s)"
        password_hash = generate_password_hash(password)
        values = (name, email, password_hash)
        
        cursor.execute(sql, values)
        connection.commit()

        return redirect(url_for("login_page"))

        print("Name:",name)
        print("Email:",email)
        print("Password:",password)
        
    return render_template("register.html")

@app.route("/auth/callback")
def auth_callback():
    token = google.authorize_access_token()
    user_info = token["userinfo"]
    google_id=user_info["sub"]
    name=user_info["name"]
    email=user_info["email"]

    cursor=connection.cursor()

    sql="SELECT id,name FROM users WHERE google_id=%s OR email=%s"
    cursor.execute(sql, (google_id,email))
    user = cursor.fetchone()

    if user:
        user_id = user[0]
        user_name = user[1]

        session["user_id"] = user_id
        session["user_name"] = user_name

        return redirect(url_for("dashboard"))
    else:
        sql="""INSERT INTO users (name,email,google_id) VALUES (%s,%s,%s)"""
        cursor.execute(sql, (name,email,google_id))
        connection.commit()

        user_id = cursor.lastrowid
        user_name = name

        session["user_id"] = user_id
        session["user_name"] = user_name

        return redirect(url_for("dashboard"))

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login_page"))

@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        email = request.form["email"]

        cursor = connection.cursor()
        sql = "SELECT id, name FROM users WHERE email=%s"
        cursor.execute(sql, (email,))
        user = cursor.fetchone()

        if not user:
            return "No account found with this email."

        reset_token=secrets.token_urlsafe(32)
        expiry=datetime.now()+timedelta(minutes=15)
        sql="""UPDATE users SET reset_token=%s, reset_token_expiry=%s WHERE id=%s"""
        cursor.execute(sql, (reset_token, expiry, user[0]))
        connection.commit()
        print("RESET TOKEN:", reset_token)

    return render_template("forgot_password.html")
    
@app.route("/analyze", methods=["GET", "POST"])
def analyze():

    if "user_id" not in session:
        return redirect(url_for("login_page"))

    if request.method == "GET":
        return render_template("analyze.html")

    if request.is_json:

        data = request.get_json()

        code = data.get("code", "")

    else:

        code = request.form.get("code", "")

    if not code.strip():

        return jsonify({
            "success": False,
            "error": {
                "category": "Input Error",
                "title": "No code submitted",
                "line": 0,
                "message": "Please enter Python code before analyzing.",
                "why": "The analyzer needs Python code to inspect.",
                "how": "Enter your Python code and click Analyze Code."
            }
        })

    result = analyze_code(code)

    if not result["success"]:
        return jsonify(result)

    previous_submission = get_previous_submission(
        session["user_id"]
    )

    submission_id, version_number = save_submission(
        session["user_id"],
        code,
        result["score"],
        result["issues"],
        result["category_scores"]
    )

    evolution = None

    if previous_submission:

        previous_categories_rows = get_submission_categories(
            previous_submission["id"]
        )

        previous_issues = get_submission_issues(
            previous_submission["id"]
        )

        previous_categories = {
            row["category"]: row["score"]
            for row in previous_categories_rows
        }

        evolution = build_evolution_report(
            previous_submission,
            {
                "score": result["score"]
            },
            previous_issues,
            result["issues"],
            previous_categories,
            result["category_scores"]
        )

    return jsonify({
        "success": True,
        "score": result["score"],
        "issues": result["issues"],
        "category_scores": result["category_scores"],
        "submission_id": submission_id,
        "version_number": version_number,
        "evolution": evolution
    })

@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect(url_for("login_page"))

    user_id = session["user_id"]

    cursor = connection.cursor(dictionary=True)

    # Dashboard statistics
    sql = """
        SELECT
            COUNT(*) AS reviews,
            AVG(score) AS avg_score,
            MAX(score) AS best_score
        FROM code_submissions
        WHERE user_id = %s
    """

    cursor.execute(sql, (user_id,))
    stats = cursor.fetchone()

    # Recent submissions
    sql = """
        SELECT
            id,
            version_number,
            score,
            created_at
        FROM code_submissions
        WHERE user_id = %s
        ORDER BY created_at DESC
        LIMIT 5
    """

    cursor.execute(sql, (user_id,))
    recent_rows = cursor.fetchall()

    recent = []

    for row in recent_rows:
        recent.append({
            "id": row["id"],
            "name": "Version " + str(row["version_number"]),
            "date": row["created_at"].strftime("%d %b %Y"),
            "score": row["score"]
        })

    # Full progress history
    sql = """
        SELECT
            id,
            version_number,
            score
        FROM code_submissions
        WHERE user_id = %s
        ORDER BY version_number ASC
    """

    cursor.execute(sql, (user_id,))
    progress_rows = cursor.fetchall()

    progress = []

    for row in progress_rows:
        progress.append({
            "version": row["version_number"],
            "score": row["score"]
        })

    # Code evolution / improvement summary
    evolution = None

    if len(progress_rows) >= 2:

        current_submission = progress_rows[-1]
        previous_submission = progress_rows[-2]

        current_id = current_submission["id"]
        previous_id = previous_submission["id"]

        current_issues = get_submission_issues(current_id)
        previous_issues = get_submission_issues(previous_id)

        current_category_rows = get_submission_categories(current_id)
        previous_category_rows = get_submission_categories(previous_id)

        current_categories = {
            row["category"]: row["score"]
            for row in current_category_rows
        }

        previous_categories = {
            row["category"]: row["score"]
            for row in previous_category_rows
        }

        evolution = build_evolution_report(
            previous_submission,
            current_submission,
            previous_issues,
            current_issues,
            previous_categories,
            current_categories
        )

    dashboard_data = {
        "reviews": stats["reviews"],
        "avg": float(stats["avg_score"]) if stats["avg_score"] is not None else None,
        "best": stats["best_score"],
        "recent": recent,
        "progress": progress,
        "evolution": evolution
    }

    cursor.close()

    return render_template(
        "dashboard.html",
        user_name=session["user_name"],
        dashboard_data=dashboard_data
    )
@app.route("/learn")
def learn():
    return render_template("learn.html")


@app.route("/learn/explain", methods=["POST"])
def explain_code():
    code = request.json.get("code", "")

    if not code.strip():
        return jsonify({
            "success": False,
            "error": "Please enter Python code."
        })

    try:
        tree = ast.parse(code)
        lines = code.splitlines()

        explanations = []

        def get_value_description(node):
            """
            Gives a useful description of the expression
            on the right side of an assignment.
            """

            # List / tuple / set / dictionary
            if isinstance(node, ast.List):
                return "creates a list"

            if isinstance(node, ast.Tuple):
                return "creates a tuple"

            if isinstance(node, ast.Set):
                return "creates a set"

            if isinstance(node, ast.Dict):
                return "creates a dictionary"

            # Function call
            if isinstance(node, ast.Call):

                if isinstance(node.func, ast.Name):

                    function_name = node.func.id

                    if function_name == "sum":
                        return "adds all the values in the given collection"

                    if function_name == "len":
                        return "finds the number of items in the given collection"

                    if function_name == "print":
                        return "displays a value on the screen"

                    return f"calls the {function_name}() function"

                return "calls a function"

            # Arithmetic operation
            if isinstance(node, ast.BinOp):

                if isinstance(node.op, ast.Add):
                    return "performs addition"

                if isinstance(node.op, ast.Sub):
                    return "performs subtraction"

                if isinstance(node.op, ast.Mult):
                    return "performs multiplication"

                if isinstance(node.op, ast.Div):
                    return "performs division"

                if isinstance(node.op, ast.Mod):
                    return "calculates the remainder"

                if isinstance(node.op, ast.Pow):
                    return "raises a value to a power"

                return "performs an arithmetic operation"

            # Constant
            if isinstance(node, ast.Constant):

                if isinstance(node.value, str):
                    return "stores a string value"

                if isinstance(node.value, (int, float)):
                    return "stores a numeric value"

                if isinstance(node.value, bool):
                    return "stores a Boolean value"

                return "stores a value"

            # Variable
            if isinstance(node, ast.Name):
                return f"uses the value stored in {node.id}"

            return "evaluates an expression"

        def explain_assignment(node):

            target = node.targets[0]

            if isinstance(target, ast.Name):

                variable = target.id
                value = node.value

                # numbers = [10, 20, 30]
                if isinstance(value, ast.List):

                    return (
                        f"Creates a list named '{variable}' "
                        f"containing the values assigned to it."
                    )

                # total = sum(numbers)
                if (
                    isinstance(value, ast.Call)
                    and isinstance(value.func, ast.Name)
                ):

                    function_name = value.func.id

                    if function_name == "sum":

                        return (
                            f"Calls sum() to add all the values "
                            f"in 'numbers' and stores the result "
                            f"in '{variable}'."
                        )

                    if function_name == "len":

                        return (
                            f"Calls len() to find the number "
                            f"of items and stores the result "
                            f"in '{variable}'."
                        )

                    return (
                        f"Calls {function_name}() and stores "
                        f"the returned value in '{variable}'."
                    )

                # average = total / len(numbers)
                if isinstance(value, ast.BinOp):

                    if isinstance(value.op, ast.Div):

                        return (
                            f"Divides the value of 'total' by "
                            f"the number of items in 'numbers' "
                            f"and stores the result in "
                            f"'{variable}'."
                        )

                    if isinstance(value.op, ast.Add):

                        return (
                            f"Adds the values in the expression "
                            f"and stores the result in "
                            f"'{variable}'."
                        )

                    if isinstance(value.op, ast.Sub):

                        return (
                            f"Subtracts the values in the "
                            f"expression and stores the result "
                            f"in '{variable}'."
                        )

                    if isinstance(value.op, ast.Mult):

                        return (
                            f"Multiplies the values in the "
                            f"expression and stores the result "
                            f"in '{variable}'."
                        )

                description = get_value_description(value)

                return (
                    f"{description.capitalize()} and stores "
                    f"the result in '{variable}'."
                )

            return "Assigns a value to a variable."

        def explain_call(node):

            if isinstance(node.func, ast.Name):

                function_name = node.func.id

                if function_name == "print":

                    if node.args:

                        argument = node.args[0]

                        if isinstance(argument, ast.Name):

                            return (
                                f"Calls print() to display the "
                                f"value stored in '{argument.id}'."
                            )

                    return (
                        "Calls print() to display a value "
                        "on the screen."
                    )

                if function_name == "sum":

                    return (
                        "Calls sum() to add the values "
                        "in a collection."
                    )

                if function_name == "len":

                    return (
                        "Calls len() to determine the number "
                        "of items in a collection."
                    )

                return (
                    f"Calls the {function_name}() function."
                )

            return "Calls a function."

        # --------------------------------------------------
        # Generate ONE explanation for each source line
        # --------------------------------------------------

        processed_lines = set()

        for node in ast.walk(tree):

            if not hasattr(node, "lineno"):
                continue

            line_number = node.lineno

            # We only want ONE explanation per line.
            if line_number in processed_lines:
                continue

            line = lines[line_number - 1].strip()

            explanation = None

            # Assignment
            if isinstance(node, ast.Assign):

                explanation = explain_assignment(node)

            # If statement
            elif isinstance(node, ast.If):

                explanation = (
                    "Checks the condition and executes "
                    "the indented block if the condition "
                    "is true."
                )

            # For loop
            elif isinstance(node, ast.For):

                explanation = (
                    "Starts a for loop that repeats the "
                    "indented code for each item in the "
                    "sequence."
                )

            # While loop
            elif isinstance(node, ast.While):

                explanation = (
                    "Starts a while loop that repeatedly "
                    "executes the indented code while "
                    "the condition remains true."
                )

            # Function definition
            elif isinstance(node, ast.FunctionDef):

                parameters = [
                    arg.arg
                    for arg in node.args.args
                ]

                if parameters:

                    explanation = (
                        f"Defines a function named "
                        f"'{node.name}' that accepts "
                        f"{', '.join(parameters)}."
                    )

                else:

                    explanation = (
                        f"Defines a function named "
                        f"'{node.name}'."
                    )

            # Class
            elif isinstance(node, ast.ClassDef):

                explanation = (
                    f"Defines a class named "
                    f"'{node.name}', which acts as a "
                    f"blueprint for creating objects."
                )

            # Return
            elif isinstance(node, ast.Return):

                if node.value is not None:

                    explanation = (
                        "Returns the calculated value "
                        "from the current function."
                    )

                else:

                    explanation = (
                        "Returns control to the code "
                        "that called the function."
                    )

            # Import
            elif isinstance(node, ast.Import):

                modules = [
                    alias.name
                    for alias in node.names
                ]

                explanation = (
                    "Imports the "
                    + ", ".join(modules)
                    + " module"
                    + ("s." if len(modules) > 1 else ".")
                )

            # From import
            elif isinstance(node, ast.ImportFrom):

                imported = [
                    alias.name
                    for alias in node.names
                ]

                explanation = (
                    "Imports "
                    + ", ".join(imported)
                    + " from the "
                    + str(node.module)
                    + " module."
                )

            # Standalone function call
            elif isinstance(node, ast.Expr):

                if isinstance(node.value, ast.Call):

                    explanation = explain_call(
                        node.value
                    )

            if explanation:

                explanations.append({
                    "line": line_number,
                    "code": line,
                    "explanation": explanation
                })

                processed_lines.add(line_number)

        explanations.sort(
            key=lambda item: item["line"]
        )

        return jsonify({
            "success": True,
            "explanations": explanations
        })

    except SyntaxError as e:

        return jsonify({
            "success": False,
            "error": (
                f"Syntax error on line "
                f"{e.lineno}: {e.msg}"
            )
        })

    except Exception as e:

        return jsonify({
            "success": False,
            "error": (
                f"{type(e).__name__}: "
                f"{str(e)}"
            )
        })
@app.route("/learn/simulate", methods=["POST"])
def simulate_code():
    code = request.json.get("code", "")

    if not code.strip():
        return jsonify({
            "success": False,
            "error": "Please enter Python code."
        })

    try:
        ast.parse(code)

        lines = code.splitlines()
        steps = []
        output = io.StringIO()
        source_filename = "<codelens>"
        previous_line = None

        def snapshot(local_variables):
            result = {}

            for name, value in local_variables.items():
                if name.startswith("__"):
                    continue

                try:
                    result[name] = repr(value)
                except Exception:
                    result[name] = "<unavailable>"

            return result

        def add_step(line_number, local_variables):
            if line_number is None or not (1 <= line_number <= len(lines)):
                return

            step = {
                "line": line_number,
                "code": lines[line_number - 1].strip(),
                "variables": snapshot(local_variables)
            }

            if steps:
                last = steps[-1]

                if (
                    last["line"] == step["line"]
                    and last["variables"] == step["variables"]
                ):
                    return

            steps.append(step)

        def tracer(frame, event, arg):
            nonlocal previous_line

            if frame.f_code.co_filename != source_filename:
                return tracer

            if event == "line":
                current_line = frame.f_lineno

                if previous_line is not None:
                    add_step(previous_line, frame.f_locals)

                previous_line = current_line
                return tracer

            if event == "return":
                if previous_line is not None:
                    add_step(previous_line, frame.f_locals)

                return tracer

            return tracer

        sys.settrace(tracer)

        try:
            with contextlib.redirect_stdout(output):
                exec(
                    compile(code, source_filename, "exec"),
                    {
                        "__name__": "__main__",
                        "__builtins__": __builtins__
                    },
                    {}
                )
        finally:
            sys.settrace(None)

        return jsonify({
            "success": True,
            "steps": steps,
            "output": output.getvalue()
        })

    except SyntaxError as e:
        return jsonify({
            "success": False,
            "error": f"Syntax error on line {e.lineno}: {e.msg}"
        })

    except Exception as e:
        return jsonify({
            "success": False,
            "error": f"{type(e).__name__}: {str(e)}"
        })
    
@app.route("/history")
def history():
    if "user_id" not in session:
        return redirect(url_for("login_page"))

    user_id = session["user_id"]

    submissions = get_submission_history(user_id)

    return render_template(
        "history.html",
        submissions=submissions
    )

@app.route("/history/<int:submission_id>")
def history_detail(submission_id):

    if "user_id" not in session:
        return redirect(url_for("login_page"))

    user_id = session["user_id"]

    submission = get_submission(
        user_id,
        submission_id
    )

    if not submission:
        return "Review not found", 404

    issues = get_submission_issues(
        submission_id
    )

    suggested_code = generate_suggested_code(
        submission["code"]
    )

    return render_template(
        "history_detail.html",
        submission=submission,
        issues=issues,
        suggested_code=suggested_code
    )

@app.route("/")
def home():
    return render_template("home.html")

if __name__=="__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)  



 
