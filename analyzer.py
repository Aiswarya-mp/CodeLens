import ast



import re











PYTHON_BUILTINS = {



    "abs", "all", "any", "ascii", "bin", "bool", "breakpoint",



    "bytearray", "bytes", "callable", "chr", "classmethod", "compile",



    "complex", "delattr", "dict", "dir", "divmod", "enumerate", "eval",



    "exec", "filter", "float", "format", "frozenset", "getattr", "globals",



    "hasattr", "hash", "help", "hex", "id", "input", "int", "isinstance",



    "issubclass", "iter", "len", "list", "locals", "map", "max", "memoryview",



    "min", "next", "object", "oct", "open", "ord", "pow", "print", "property",



    "range", "repr", "reversed", "round", "set", "setattr", "slice", "sorted",



    "staticmethod", "str", "sum", "super", "tuple", "type", "vars", "zip"



}











SEVERITY_POINTS = {



    "high": 25,



    "medium": 12,



    "low": 5



}











CATEGORY_WEIGHTS = {



    "Logic": 1.6,



    "Runtime Risk": 1.5,



    "Exception Handling": 1.3,



    "Functions": 1.0,



    "OOP": 1.0,



    "Best Practices": 0.8,



    "Naming": 0.5,



    "Documentation": 0.4,



    "Readability": 0.5,



    "Conditions": 0.7,



    "Loops": 0.8,



    "Collections": 0.6,



    "Lists": 0.6,



    "Sets": 0.6,



    "Dictionaries": 0.6,



    "Strings": 0.4,



    "Slicing": 0.6,



    "Data Types": 0.4



}











def to_snake_case(name):



    result = ""







    for char in name:



        if char.isupper():



            result += "_" + char.lower()



        else:



            result += char







    return result.strip("_")











def to_pascal_case(name):



    parts = name.split("_")







    return "".join(



        part[:1].upper() + part[1:]



        for part in parts



        if part



    )











def is_dunder(name):



    return (



        name.startswith("__")



        and name.endswith("__")



        and len(name) > 4



    )











def add_issue(



    issues,



    category,



    title,



    line,



    message,



    why,



    how,



    example=None,



    severity="medium",



    before=None,



    after=None



):







    issue = {



        "category": category,



        "title": title,



        "line": line,



        "message": message,



        "why": why,



        "how": how,



        "example": example,



        "severity": severity



    }







    if before is not None:



        issue["before"] = before







    if after is not None:



        issue["after"] = after







    issues.append(issue)







def attach_parents(tree):



    for parent in ast.walk(tree):



        for child in ast.iter_child_nodes(parent):



            child.parent = parent











def is_true(node):



    return isinstance(node, ast.Constant) and node.value is True











def is_false(node):



    return isinstance(node, ast.Constant) and node.value is False











def is_none(node):



    return isinstance(node, ast.Constant) and node.value is None











def is_zero(node):



    return isinstance(node, ast.Constant) and node.value == 0











def get_constant(node):



    if isinstance(node, ast.Constant):



        return node.value







    return None











def is_constant(node):



    return isinstance(node, ast.Constant)











def get_compare_info(node):







    if not isinstance(node, ast.Compare):



        return None







    if len(node.ops) != 1:



        return None







    if len(node.comparators) != 1:



        return None







    if not isinstance(node.left, ast.Name):



        return None







    value = get_constant(node.comparators[0])







    if not isinstance(value, (int, float)):



        return None







    operator = node.ops[0]







    if isinstance(operator, ast.Gt):



        return node.left.id, ">", value







    if isinstance(operator, ast.GtE):



        return node.left.id, ">=", value







    if isinstance(operator, ast.Lt):



        return node.left.id, "<", value







    if isinstance(operator, ast.LtE):



        return node.left.id, "<=", value







    if isinstance(operator, ast.Eq):



        return node.left.id, "==", value







    if isinstance(operator, ast.NotEq):



        return node.left.id, "!=", value







    return None











def conditions_contradict(first, second):







    first_info = get_compare_info(first)



    second_info = get_compare_info(second)







    if not first_info or not second_info:



        return False







    var1, op1, value1 = first_info



    var2, op2, value2 = second_info







    if var1 != var2:



        return False







    if op1 in (">", ">=") and op2 in ("<", "<="):



        return value1 >= value2







    if op2 in (">", ">=") and op1 in ("<", "<="):



        return value2 >= value1







    if op1 == "==" and op2 == "!=":



        return value1 == value2







    if op2 == "==" and op1 == "!=":



        return value1 == value2







    if op1 == "==" and op2 in (">", ">="):



        return value1 <= value2 if op2 == ">" else value1 < value2







    if op2 == "==" and op1 in (">", ">="):



        return value2 <= value1 if op1 == ">" else value2 < value1







    if op1 == "==" and op2 in ("<", "<="):



        return value1 >= value2 if op2 == "<" else value1 > value2







    if op2 == "==" and op1 in ("<", "<="):



        return value2 >= value1 if op1 == "<" else value2 > value1







    return False











def condition_is_constant(node):







    if isinstance(node, ast.Constant):



        return True, bool(node.value)







    if isinstance(node, ast.Compare):







        try:



            left = get_constant(node.left)







            if left is None and not is_none(node.left):



                return False, None







            result = True







            for operator, comparator in zip(



                node.ops,



                node.comparators



            ):







                right = get_constant(comparator)







                if right is None and not is_none(comparator):



                    return False, None







                if isinstance(operator, ast.Eq):



                    result = left == right







                elif isinstance(operator, ast.NotEq):



                    result = left != right







                elif isinstance(operator, ast.Gt):



                    result = left > right







                elif isinstance(operator, ast.GtE):



                    result = left >= right







                elif isinstance(operator, ast.Lt):



                    result = left < right







                elif isinstance(operator, ast.LtE):



                    result = left <= right







                else:



                    return False, None







                if not result:



                    return True, False







                left = right







            return True, result







        except Exception:



            return False, None







    return False, None











def is_normal_accumulator(node, name):







    if not isinstance(node, ast.Assign):



        return False







    if len(node.targets) != 1:



        return False







    target = node.targets[0]







    if not isinstance(target, ast.Name):



        return False







    if target.id != name:



        return False







    if not isinstance(node.value, ast.BinOp):



        return False







    if (



        isinstance(node.value.left, ast.Name)



        and node.value.left.id == name



    ):



        return True







    if (



        isinstance(node.value.right, ast.Name)



        and node.value.right.id == name



    ):



        return True







    return False











def find_scope(node):







    current = getattr(node, "parent", None)







    while current:







        if isinstance(



            current,



            (



                ast.FunctionDef,



                ast.AsyncFunctionDef,



                ast.ClassDef



            )



        ):



            return current







        current = getattr(current, "parent", None)







    return None











def analyze_naming(tree, issues):







    reported_variables = set()







    for node in ast.walk(tree):







        if isinstance(node, ast.ClassDef):







            if not re.fullmatch(



                r"[A-Z][A-Za-z0-9]*",



                node.name



            ):







                improved = to_pascal_case(node.name)







                add_issue(



                    issues,



                    "Naming",



                    "Class naming could be improved",



                    node.lineno,



                    f"Class '{node.name}' does not follow PascalCase naming.",



                    "Python classes normally use PascalCase.",



                    f"Rename '{node.name}' using PascalCase.",



                    example="class StudentDetails:",



                    before=node.name,



                    after=improved,



                    severity="low"



                )







        elif isinstance(node, ast.FunctionDef):







            if not is_dunder(node.name):







                if not re.fullmatch(



                    r"[a-z_][a-z0-9_]*",



                    node.name



                ):







                    improved = to_snake_case(node.name)







                    add_issue(



                        issues,



                        "Naming",



                        "Function naming could be improved",



                        node.lineno,



                        f"Function '{node.name}' does not follow snake_case naming.",



                        "Python functions normally use snake_case.",



                        f"Rename '{node.name}' using snake_case.",



                        example="calculate_total()",



                        before=node.name,



                        after=improved,



                        severity="low"



                    )







            arguments = (



                node.args.posonlyargs



                + node.args.args



                + node.args.kwonlyargs



            )







            for argument in arguments:







                if is_dunder(argument.arg):



                    continue







                if not re.fullmatch(



                    r"[a-z_][a-z0-9_]*",



                    argument.arg



                ):







                    improved = to_snake_case(argument.arg)







                    add_issue(



                        issues,



                        "Naming",



                        "Parameter naming could be improved",



                        argument.lineno,



                        f"Parameter '{argument.arg}' does not follow snake_case naming.",



                        "Consistent parameter names improve readability.",



                        f"Rename '{argument.arg}' using snake_case.",



                        example="student_name",



                        before=argument.arg,



                        after=improved,



                        severity="low"



                    )







        elif isinstance(node, ast.Name):







            if not isinstance(node.ctx, ast.Store):



                continue







            if node.id in reported_variables:



                continue







            reported_variables.add(node.id)







            if (



                len(node.id) > 1



                and not re.fullmatch(



                    r"[a-z_][a-z0-9_]*",



                    node.id



                )



            ):







                improved = to_snake_case(node.id)







                if improved != node.id:







                    add_issue(



                        issues,



                        "Naming",



                        "Variable naming could be improved",



                        node.lineno,



                        f"Variable '{node.id}' does not follow snake_case naming.",



                        "Python variables normally use snake_case.",



                        f"Rename '{node.id}' using snake_case.",



                        example="total_amount = 100",



                        before=node.id,



                        after=improved,



                        severity="low"



                    )







            if node.id in PYTHON_BUILTINS:







                add_issue(



                    issues,



                    "Best Practices",



                    "Built-in name is being shadowed",



                    node.lineno,



                    f"Variable '{node.id}' uses a Python built-in name.",



                    "Shadowing built-in names can make the original built-in unavailable.",



                    f"Choose another variable name instead of '{node.id}'.",



                    example="numbers = []",



                    severity="medium"



                )











def analyze_assignments(tree, issues):







    scopes = {}







    for node in ast.walk(tree):







        if not isinstance(node, ast.Assign):



            continue







        scope = find_scope(node)







        scope_key = id(scope)







        if scope_key not in scopes:



            scopes[scope_key] = {}







        for target in node.targets:







            if not isinstance(target, ast.Name):



                continue







            name = target.id







            if name not in scopes[scope_key]:



                scopes[scope_key][name] = []







            scopes[scope_key][name].append(node)







    for variables in scopes.values():







        for name, assignments in variables.items():







            if len(assignments) < 2:



                continue







            for assignment in assignments[1:]:







                if is_normal_accumulator(



                    assignment,



                    name



                ):



                    continue







                if isinstance(



                    assignment.parent,



                    (ast.For, ast.While)



                ):



                    continue







                add_issue(



                    issues,



                    "Logic",



                    "Variable value is reassigned",



                    assignment.lineno,



                    f"Variable '{name}' is assigned again in the same scope.",



                    "An earlier value may be replaced before it is used.",



                    "Check whether the reassignment is intentional.",



                    example=(



                        f"{name} = old_value\n"



                        f"{name} = new_value"



                    ),



                    severity="low"



                )











def analyze_data_types(tree, issues):







    for node in ast.walk(tree):







        if not isinstance(node, ast.Call):



            continue







        if (



            isinstance(node.func, ast.Name)



            and node.func.id == "type"



            and node.args



        ):







            add_issue(



                issues,



                "Data Types",



                "Consider isinstance()",



                node.lineno,



                "The code uses type() for type checking.",



                "isinstance() is generally more flexible for type checking.",



                "Consider using isinstance(value, SomeType).",



                example="if isinstance(value, int):",



                severity="low"



            )











def analyze_collections(tree, issues):







    for node in ast.walk(tree):







        if isinstance(node, ast.Set):







            seen = set()







            for element in node.elts:







                if isinstance(element, ast.Constant):







                    value = repr(element.value)







                    if value in seen:







                        add_issue(



                            issues,



                            "Sets",



                            "Duplicate value in set literal",



                            node.lineno,



                            f"Value '{element.value}' appears more than once.",



                            "Sets automatically remove duplicate values.",



                            "Remove duplicate values from the set literal.",



                            example="{1, 2, 3}",



                            severity="low"



                        )







                    seen.add(value)







        elif isinstance(node, ast.Dict):







            seen = set()







            for key in node.keys:







                if isinstance(key, ast.Constant):







                    value = repr(key.value)







                    if value in seen:







                        add_issue(



                            issues,



                            "Dictionaries",



                            "Duplicate dictionary key",



                            node.lineno,



                            f"Key '{key.value}' appears more than once.",



                            "A later value replaces the earlier value.",



                            "Use unique dictionary keys.",



                            example='{"name": "Aishu", "age": 21}',



                            severity="medium"



                        )







                    seen.add(value)







        elif isinstance(node, ast.Subscript):







            if isinstance(node.slice, ast.Constant):







                index = node.slice.value







                if isinstance(index, int):







                    if isinstance(



                        node.value,



                        (ast.List, ast.Tuple)



                    ):







                        length = len(node.value.elts)







                        if (



                            index >= length



                            or index < -length



                        ):







                            add_issue(



                                issues,



                                "Runtime Risk",



                                "Index is outside collection range",



                                node.lineno,



                                "The index is outside the known collection range.",



                                "This can raise IndexError.",



                                "Use a valid index or check the collection length.",



                                example="numbers = [10, 20]\nprint(numbers[1])",



                                severity="high"



                            )







        elif isinstance(node, ast.Slice):







            if is_zero(node.step):







                add_issue(



                    issues,



                    "Runtime Risk",



                    "Slice step cannot be zero",



                    node.lineno,



                    "The slice step is zero.",



                    "A zero slice step raises ValueError.",



                    "Use a non-zero slice step.",



                    example="numbers[::2]",



                    severity="high"



                )







        elif isinstance(node, ast.Call):







            if isinstance(node.func, ast.Attribute):







                if node.func.attr == "remove":







                    add_issue(



                        issues,



                        "Runtime Risk",



                        "remove() may raise ValueError",



                        node.lineno,



                        "remove() raises ValueError when the value is absent.",



                        "An absent value can stop program execution.",



                        "Check membership or handle ValueError.",



                        example=(



                            "if value in numbers:\n"



                            "    numbers.remove(value)"



                        ),



                        severity="medium"



                    )











def analyze_functions(tree, issues):







    for node in ast.walk(tree):







        if not isinstance(node, ast.FunctionDef):



            continue







        if not is_dunder(node.name):







            if ast.get_docstring(node) is None:







                add_issue(



                    issues,



                    "Documentation",



                    "Missing function documentation",



                    node.lineno,



                    f"Function '{node.name}' does not have a docstring.",



                    "A docstring explains the purpose of a function.",



                    f"Add a short docstring inside '{node.name}'.",



                    example=(



                        f"def {node.name}(...):\n"



                        f'    """Explain the function."""'



                    ),



                    severity="low"



                )







        parameter_count = (



            len(node.args.posonlyargs)



            + len(node.args.args)



            + len(node.args.kwonlyargs)



        )







        if parameter_count > 5:







            add_issue(



                issues,



                "Functions",



                "Function has many parameters",



                node.lineno,



                f"Function '{node.name}' has {parameter_count} parameters.",



                "Many parameters can make a function difficult to understand.",



                "Consider grouping related values.",



                severity="medium"



            )







        for default in node.args.defaults:







            if isinstance(



                default,



                (ast.List, ast.Dict, ast.Set)



            ):







                add_issue(



                    issues,



                    "Functions",



                    "Mutable default argument",



                    node.lineno,



                    f"Function '{node.name}' uses a mutable default argument.",



                    "Mutable defaults can be shared between function calls.",



                    "Use None and create the collection inside the function.",



                    example=(



                        "def calculate(values=None):\n"



                        "    if values is None:\n"



                        "        values = []"



                    ),



                    severity="medium"



                )







        if len(node.body) > 40:







            add_issue(



                issues,



                "Functions",



                "Function may be too large",



                node.lineno,



                f"Function '{node.name}' contains many statements.",



                "Large functions can be difficult to maintain.",



                "Split the function into smaller functions.",



                severity="medium"



            )











def analyze_conditions(tree, issues):







    for node in ast.walk(tree):







        if not isinstance(node, ast.If):



            continue







        known, result = condition_is_constant(node.test)







        if known:







            if result:







                add_issue(



                    issues,



                    "Logic",



                    "Condition is always true",



                    node.lineno,



                    "This condition is always true.",



                    "The if branch will always execute.",



                    "Check whether the condition is intentional.",



                    severity="medium"



                )







            else:







                add_issue(



                    issues,



                    "Logic",



                    "Condition is always false",



                    node.lineno,



                    "This condition is always false.",



                    "The if branch can never execute.",



                    "Remove the unreachable branch or correct the condition.",



                    severity="medium"



                )







        condition = node.test







        if isinstance(condition, ast.BoolOp):







            values = condition.values







            if isinstance(condition.op, ast.And):







                for value in values:







                    if is_false(value):







                        add_issue(



                            issues,



                            "Logic",



                            "Condition can never be true",



                            node.lineno,



                            "A False value appears inside an AND condition.",



                            "An AND expression containing False cannot be true.",



                            "Check whether the condition is intentional.",



                            severity="high"



                        )







                for i in range(len(values)):







                    for j in range(i + 1, len(values)):







                        if conditions_contradict(



                            values[i],



                            values[j]



                        ):







                            add_issue(



                                issues,



                                "Logic",



                                "Contradictory condition",



                                node.lineno,



                                "Two conditions cannot be true at the same time.",



                                "Contradictory conditions make the branch unreachable.",



                                "Check the comparison boundaries.",



                                example="if age > 50 and age < 20:",



                                severity="high"



                            )







            elif isinstance(condition.op, ast.Or):







                for value in values:







                    if is_true(value):







                        add_issue(



                            issues,



                            "Logic",



                            "Condition is always true",



                            node.lineno,



                            "A True value appears inside an OR condition.",



                            "An OR expression containing True always evaluates to True.",



                            "Remove the constant condition.",



                            severity="high"



                        )







        if isinstance(condition, ast.Compare):







            if len(condition.ops) == 1:







                operator = condition.ops[0]



                comparator = condition.comparators[0]







                if isinstance(



                    operator,



                    (ast.Eq, ast.NotEq)



                ):







                    if is_true(comparator) or is_false(comparator):







                        add_issue(



                            issues,



                            "Conditions",



                            "Boolean value compared explicitly",



                            node.lineno,



                            "A value is explicitly compared with True or False.",



                            "Direct boolean checks are usually clearer.",



                            "Use 'if value:' or 'if not value:' when appropriate.",



                            example="if is_valid:",



                            severity="low"



                        )







                    if is_none(comparator):







                        add_issue(



                            issues,



                            "Conditions",



                            "None should be checked with is",



                            node.lineno,



                            "The code compares a value with None using == or !=.",



                            "Python recommends using is None and is not None.",



                            "Use 'is None' or 'is not None'.",



                            example="if value is None:",



                            severity="low"



                        )











def analyze_if_chains(tree, issues):







    for node in ast.walk(tree):







        if not isinstance(node, ast.If):



            continue







        branches = [node]



        current = node







        while (



            current.orelse



            and len(current.orelse) == 1



            and isinstance(



                current.orelse[0],



                ast.If



            )



        ):







            current = current.orelse[0]



            branches.append(current)







        for index in range(len(branches) - 1):







            first = get_compare_info(



                branches[index].test



            )







            second = get_compare_info(



                branches[index + 1].test



            )







            if not first or not second:



                continue







            variable1, op1, value1 = first



            variable2, op2, value2 = second







            if variable1 != variable2:



                continue







            unreachable = False







            if (



                op1 in (">", ">=")



                and op2 in (">", ">=")



                and value1 <= value2



            ):



                unreachable = True







            if (



                op1 in ("<", "<=")



                and op2 in ("<", "<=")



                and value1 >= value2



            ):



                unreachable = True







            if unreachable:







                add_issue(



                    issues,



                    "Logic",



                    "Possibly unreachable condition",



                    branches[index + 1].lineno,



                    f"The earlier condition on '{variable1}' may capture this case first.",



                    "A broader earlier condition can prevent a later condition from executing.",



                    "Place the more specific condition before the broader condition.",



                    severity="high"



                )











def break_in_current_loop(nodes):







    for node in nodes:







        if isinstance(node, ast.Break):



            return True







        if isinstance(



            node,



            (



                ast.FunctionDef,



                ast.AsyncFunctionDef,



                ast.ClassDef



            )



        ):



            continue







        if isinstance(



            node,



            (ast.For, ast.While)



        ):



            continue







        if break_in_current_loop(



            list(ast.iter_child_nodes(node))



        ):



            return True







    return False











def analyze_loops(tree, issues):







    for node in ast.walk(tree):







        if isinstance(node, ast.For):







            iterator = node.iter







            if isinstance(iterator, ast.Call):







                if (



                    isinstance(iterator.func, ast.Name)



                    and iterator.func.id == "range"



                    and len(iterator.args) == 1



                    and isinstance(



                        iterator.args[0],



                        ast.Call



                    )



                    and isinstance(



                        iterator.args[0].func,



                        ast.Name



                    )



                    and iterator.args[0].func.id == "len"



                ):







                    add_issue(



                        issues,



                        "Loops",



                        "range(len()) pattern could be simplified",



                        node.lineno,



                        "The loop uses range(len(collection)).",



                        "Python can often iterate directly over collection elements.",



                        "Use 'for item in collection:' when the index is not required.",



                        example=(



                            "for number in numbers:\n"



                            "    print(number)"



                        ),



                        severity="low"



                    )







        elif isinstance(node, ast.While):







            if (



                is_true(node.test)



                and not break_in_current_loop(node.body)



            ):







                add_issue(



                    issues,



                    "Logic",



                    "Possible infinite loop",



                    node.lineno,



                    "The loop condition is always True and no break was found.",



                    "The loop may continue indefinitely.",



                    "Add a valid termination condition or break.",



                    example=(



                        "while condition:\n"



                        "    if done:\n"



                        "        break"



                    ),



                    severity="high"



                )











def get_return_kind(return_node):







    if return_node.value is None:



        return "None"







    if isinstance(



        return_node.value,



        ast.Constant



    ):



        return type(



            return_node.value.value



        ).__name__







    return "value"











def get_function_returns(function_node):







    returns = []







    def walk(nodes):







        for node in nodes:







            if isinstance(



                node,



                (



                    ast.FunctionDef,



                    ast.AsyncFunctionDef,



                    ast.ClassDef



                )



            ):



                continue







            if isinstance(node, ast.Return):



                returns.append(node)







            walk(list(ast.iter_child_nodes(node)))







    walk(function_node.body)







    return returns











def analyze_return_logic(tree, issues):







    for node in ast.walk(tree):







        if not isinstance(node, ast.FunctionDef):



            continue







        return_nodes = get_function_returns(node)







        if not return_nodes:



            continue







        return_types = {



            get_return_kind(item)



            for item in return_nodes



        }







        if len(return_types) > 1:







            add_issue(



                issues,



                "Logic",



                "Mixed return types",



                node.lineno,



                f"Function '{node.name}' returns different types.",



                "Mixed return types can make a function harder to use predictably.",



                "Consider returning a consistent type or clearly handling different cases.",



                example=(



                    "if valid:\n"



                    "    return 10\n"



                    "return None"



                ),



                severity="medium"



            )











def node_exception_types(node):



    exceptions = set()



    if isinstance(node, list):

        roots = node

    else:

        roots = [node]



    for root in roots:



        for child in ast.walk(root):



            if isinstance(child, ast.BinOp):



                if isinstance(

                    child.op,

                    (

                        ast.Div,

                        ast.Mod,

                        ast.FloorDiv

                    )

                ):

                    exceptions.add("ZeroDivisionError")



            if isinstance(child, ast.Call):



                if isinstance(child.func, ast.Name):



                    if child.func.id in {

                        "int",

                        "float"

                    }:

                        exceptions.add("ValueError")



                    if child.func.id == "open":

                        exceptions.add("FileNotFoundError")



                    if child.func.id == "next":

                        exceptions.add("StopIteration")



    return exceptions





def caught_exception_names(handler):







    if handler.type is None:



        return {"*"}







    if isinstance(



        handler.type,



        ast.Name



    ):



        return {handler.type.id}







    if isinstance(



        handler.type,



        ast.Tuple



    ):







        names = set()







        for item in handler.type.elts:







            if isinstance(



                item,



                ast.Name



            ):



                names.add(item.id)







        return names







    return set()











def analyze_try_blocks(tree, issues):







    for node in ast.walk(tree):







        if not isinstance(node, ast.Try):



            continue







        expected = node_exception_types(



            node.body



        )







        if not expected:



            continue







        caught = set()







        for handler in node.handlers:



            caught.update(



                caught_exception_names(handler)



            )







        if "*" in caught:



            continue







        if "Exception" in caught:



            continue







        for exception in expected:







            if exception not in caught:







                add_issue(



                    issues,



                    "Exception Handling",



                    "Expected exception may not be handled",



                    node.lineno,



                    f"This try block may raise {exception}, but that exception is not explicitly handled.",



                    "An unhandled runtime exception can terminate the program.",



                    f"Handle {exception} or allow it to propagate intentionally.",



                    example=f"except {exception}:",



                    severity="medium"



                )











def analyze_exceptions(tree, issues):



    for node in ast.walk(tree):



        if isinstance(node, ast.ExceptHandler):



            if node.type is None:



                add_issue(

                    issues,

                    "Exception Handling",

                    "Bare except detected",

                    node.lineno,

                    "The code catches all exceptions.",

                    "Bare except can hide unexpected programming errors.",

                    "Catch a specific exception type.",

                    example="except ValueError:",

                    severity="medium"

                )



            elif isinstance(

                node.type,

                ast.Name

            ):



                if node.type.id == "Exception":



                    add_issue(

                        issues,

                        "Exception Handling",

                        "Broad exception handling",

                        node.lineno,

                        "The code catches the broad Exception class.",

                        "Broad exception handling can hide errors.",

                        "Catch only expected exception types.",

                        severity="medium"

                    )



        elif isinstance(node, ast.BinOp):



            if isinstance(

                node.op,

                (

                    ast.Div,

                    ast.Mod,

                    ast.FloorDiv

                )

            ):



                if is_zero(node.right):



                    add_issue(

                        issues,

                        "Runtime Risk",

                        "Division by zero",

                        node.lineno,

                        "The denominator is explicitly zero.",

                        "This operation will raise ZeroDivisionError.",

                        "Use a non-zero denominator or handle the zero case.",

                        example=(

                            "if denominator != 0:\n"

                            "    result = numerator / denominator"

                        ),

                        severity="high"

                    )



                elif not is_constant(node.right):



                    safe_division = False



                    parent = getattr(

                        node,

                        "parent",

                        None

                    )



                    if isinstance(

                        parent,

                        ast.Return

                    ):



                        parent = getattr(

                            parent,

                            "parent",

                            None

                        )



                    if isinstance(

                        parent,

                        ast.If

                    ):



                        test = parent.test



                        if (

                            isinstance(

                                test,

                                ast.Compare

                            )

                            and len(test.ops) == 1

                            and len(test.comparators) == 1

                            and isinstance(

                                test.ops[0],

                                ast.Gt

                            )

                            and isinstance(

                                test.comparators[0],

                                ast.Constant

                            )

                            and test.comparators[0].value == 0

                            and isinstance(

                                test.left,

                                ast.Call

                            )

                            and isinstance(

                                test.left.func,

                                ast.Name

                            )

                            and test.left.func.id == "len"

                        ):



                            denominator = node.right



                            if (

                                isinstance(

                                    denominator,

                                    ast.Call

                                )

                                and isinstance(

                                    denominator.func,

                                    ast.Name

                                )

                                and denominator.func.id == "len"

                                and ast.dump(

                                    denominator.args[0]

                                ) == ast.dump(

                                    test.left.args[0]

                                )

                            ):



                                safe_division = True



                    if not safe_division:



                        add_issue(

                            issues,

                            "Runtime Risk",

                            "Possible division by zero",

                            node.lineno,

                            "The denominator could become zero at runtime.",

                            "Division by zero causes ZeroDivisionError.",

                            "Validate the denominator or handle ZeroDivisionError.",

                            example=(

                                "if denominator != 0:\n"

                                "    result = numerator / denominator"

                            ),

                            severity="medium"

                        )



        elif isinstance(node, ast.Call):



            if not isinstance(

                node.func,

                ast.Name

            ):



                continue



            function_name = node.func.id



            if function_name in {

                "int",

                "float"

            } and node.args:



                argument = node.args[0]



                safe = (

                    isinstance(

                        argument,

                        ast.Constant

                    )

                    and isinstance(

                        argument.value,

                        (

                            int,

                            float

                        )

                    )

                )



                if not safe:



                    add_issue(

                        issues,

                        "Runtime Risk",

                        "Possible conversion error",

                        node.lineno,

                        f"{function_name}() can raise ValueError for invalid input.",

                        "Unexpected input can stop program execution.",

                        f"Validate the input or handle ValueError around {function_name}().",

                        example=(

                            "try:\n"

                            "    number = int(value)\n"

                            "except ValueError:\n"

                            "    ..."

                        ),

                        severity="medium"

                    )



            elif function_name == "open":



                add_issue(

                    issues,

                    "Runtime Risk",

                    "File operation may fail",

                    node.lineno,

                    "open() can fail if the file cannot be accessed.",

                    "File operations can raise runtime exceptions.",

                    "Handle possible file errors.",

                    severity="medium"

                )



            elif function_name == "next":



                if len(node.args) < 2:



                    add_issue(

                        issues,

                        "Runtime Risk",

                        "next() may raise StopIteration",

                        node.lineno,

                        "next() can raise StopIteration when no value remains.",

                        "Unexpected StopIteration can stop execution.",

                        "Provide a default value or handle StopIteration.",

                        example="value = next(iterator, None)",

                        severity="medium"

                    )



            elif function_name in {

                "eval",

                "exec"

            }:



                add_issue(

                    issues,

                    "Best Practices",

                    "Dynamic code execution",

                    node.lineno,

                    f"{function_name}() executes code dynamically.",

                    "Dynamic execution can create security and maintainability risks.",

                    "Avoid dynamic execution unless necessary.",

                    severity="high"

                )



def analyze_oop(tree, issues):







    for node in ast.walk(tree):







        if not isinstance(



            node,



            ast.ClassDef



        ):



            continue







        if ast.get_docstring(node) is None:







            add_issue(



                issues,



                "Documentation",



                "Missing class documentation",



                node.lineno,



                f"Class '{node.name}' does not have a docstring.",



                "Class documentation explains the purpose of the class.",



                f"Add a short docstring inside '{node.name}'.",



                severity="low"



            )







        init_method = None







        for child in node.body:







            if (



                isinstance(



                    child,



                    ast.FunctionDef



                )



                and child.name == "__init__"



            ):







                init_method = child



                break







        if node.bases and init_method:







            has_super = False







            for child in ast.walk(init_method):







                if (



                    isinstance(child, ast.Call)



                    and isinstance(



                        child.func,



                        ast.Attribute



                    )



                    and child.func.attr == "__init__"



                    and isinstance(



                        child.func.value,



                        ast.Call



                    )



                    and isinstance(



                        child.func.value.func,



                        ast.Name



                    )



                    and child.func.value.func.id == "super"



                ):







                    has_super = True



                    break







            if not has_super:







                add_issue(



                    issues,



                    "OOP",



                    "Inherited initializer may need super()",



                    node.lineno,



                    f"Class '{node.name}' overrides __init__ while inheriting.",



                    "The parent class may require its initializer.",



                    "Consider super().__init__() when required.",



                    severity="medium"



                )











def analyze_best_practices(tree, issues):







    for node in ast.walk(tree):







        if isinstance(



            node,



            ast.ImportFrom



        ):







            if any(



                alias.name == "*"



                for alias in node.names



            ):







                add_issue(



                    issues,



                    "Best Practices",



                    "Wildcard import",



                    node.lineno,



                    "The code uses a wildcard import.",



                    "Wildcard imports make names harder to trace.",



                    "Import only the required names.",



                    example="from math import sqrt",



                    severity="medium"



                )







        elif isinstance(



            node,



            ast.Global



        ):







            add_issue(



                issues,



                "Best Practices",



                "Global variable usage",



                node.lineno,



                "The function modifies a global variable.",



                "Global state can make programs harder to maintain.",



                "Prefer parameters and return values when possible.",



                severity="medium"



            )











def analyze_readability(tree, code, issues):







    for line_number, line in enumerate(



        code.splitlines(),



        start=1



    ):







        if len(line) > 100:







            add_issue(



                issues,



                "Readability",



                "Long line",



                line_number,



                "This line contains more than 100 characters.",



                "Long lines can reduce readability.",



                "Break the statement into smaller lines.",



                severity="low"



            )







    for node in ast.walk(tree):







        if not isinstance(



            node,



            (



                ast.If,



                ast.For,



                ast.While



            )



        ):



            continue







        depth = 0



        current = getattr(



            node,



            "parent",



            None



        )







        while current:







            if isinstance(



                current,



                (



                    ast.If,



                    ast.For,



                    ast.While



                )



            ):



                depth += 1







            current = getattr(



                current,



                "parent",



                None



            )







        if depth >= 4:







            add_issue(



                issues,



                "Readability",



                "Deep nesting",



                node.lineno,



                "This code is nested several levels deep.",



                "Deep nesting can make program flow difficult to understand.",



                "Simplify the conditions or extract logic into functions.",



                severity="medium"



            )











def analyze_logic_patterns(tree, issues):







    for node in ast.walk(tree):







        if isinstance(



            node,



            ast.BoolOp



        ):







            if isinstance(



                node.op,



                ast.Or



            ):







                if any(



                    is_true(value)



                    for value in node.values



                ):







                    add_issue(



                        issues,



                        "Logic",



                        "Condition is always true",



                        node.lineno,



                        "A True value appears inside an OR expression.",



                        "An OR expression containing True always evaluates to True.",



                        "Remove the constant condition.",



                        severity="high"



                    )







            elif isinstance(



                node.op,



                ast.And



            ):







                if any(



                    is_false(value)



                    for value in node.values



                ):







                    add_issue(



                        issues,



                        "Logic",



                        "Condition is always false",



                        node.lineno,



                        "A False value appears inside an AND expression.",



                        "An AND expression containing False always evaluates to False.",



                        "Remove the constant condition.",



                        severity="high"



                    )












def analyze_smart_logic(tree, issues):
    """Detect higher-confidence logical patterns using only the AST."""

    # Exact duplicate conditions in an if/elif chain.
    for node in ast.walk(tree):
        if not isinstance(node, ast.If):
            continue

        branches = [node]
        current = node
        while (
            current.orelse
            and len(current.orelse) == 1
            and isinstance(current.orelse[0], ast.If)
        ):
            current = current.orelse[0]
            branches.append(current)

        seen_conditions = set()
        for branch in branches:
            condition = ast.dump(branch.test)
            if condition in seen_conditions:
                add_issue(
                    issues,
                    "Logic",
                    "Duplicate elif condition",
                    branch.lineno,
                    "This elif condition is identical to an earlier condition in the same chain.",
                    "The earlier branch will match first, so this branch cannot execute for that condition.",
                    "Change the condition or reorder the branches so each branch handles a different case.",
                    example=(
                        "if age >= 18:\n"
                        "    return 'Adult'\n"
                        "elif age >= 18:\n"
                        "    return 'Senior'"
                    ),
                    severity="high"
                )
            seen_conditions.add(condition)

    # A variable initialized before a loop and overwritten inside the loop
    # without referring to its previous value is a common accumulator bug.
    for scope in ast.walk(tree):
        if not isinstance(scope, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef)):
            continue

        statements = scope.body
        for loop_index, loop in enumerate(statements):
            if not isinstance(loop, (ast.For, ast.While)):
                continue

            before_loop = statements[:loop_index]
            after_loop = statements[loop_index + 1:]
            initialized = set()

            for statement in before_loop:
                if isinstance(statement, ast.Assign):
                    for target in statement.targets:
                        if isinstance(target, ast.Name):
                            initialized.add(target.id)

            for assignment in ast.walk(loop):
                if not isinstance(assignment, ast.Assign):
                    continue
                if len(assignment.targets) != 1:
                    continue
                target = assignment.targets[0]
                if not isinstance(target, ast.Name) or target.id not in initialized:
                    continue

                name = target.id
                uses_previous_value = any(
                    isinstance(child, ast.Name)
                    and child.id == name
                    and isinstance(child.ctx, ast.Load)
                    for child in ast.walk(assignment.value)
                )
                if uses_previous_value:
                    continue

                used_after = any(
                    isinstance(child, ast.Name)
                    and child.id == name
                    and isinstance(child.ctx, ast.Load)
                    for statement in after_loop
                    for child in ast.walk(statement)
                )
                if not used_after:
                    continue

                add_issue(
                    issues,
                    "Logic",
                    "Variable may be overwritten inside loop",
                    assignment.lineno,
                    f"'{name}' is reassigned inside the loop without using its previous value.",
                    f"If '{name}' is intended to accumulate a result, each iteration replaces the previous value instead of building on it.",
                    f"Check whether this should use the previous value, for example '{name} += value'.",
                    example=(
                        "total = 0\n"
                        "for value in numbers:\n"
                        "    total += value"
                    ),
                    severity="medium"
                )

    # A value assigned only inside try may be missing when the try block
    # raises an exception and execution continues through the handler.
    for function in ast.walk(tree):
        if not isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue

        for node in ast.walk(function):
            if not isinstance(node, ast.Try):
                continue

            assigned_in_try = set()
            for child in ast.walk(node):
                if isinstance(child, ast.Assign):
                    for target in child.targets:
                        if isinstance(target, ast.Name):
                            assigned_in_try.add(target.id)

            if not assigned_in_try:
                continue

            handler_assigns = set()
            for handler in node.handlers:
                for child in ast.walk(handler):
                    if isinstance(child, ast.Assign):
                        for target in child.targets:
                            if isinstance(target, ast.Name):
                                handler_assigns.add(target.id)

            for name in sorted(assigned_in_try - handler_assigns):
                for following in function.body:
                    if following is node:
                        continue
                    if getattr(following, "lineno", 0) <= node.end_lineno:
                        continue
                    for child in ast.walk(following):
                        if (
                            isinstance(child, ast.Name)
                            and child.id == name
                            and isinstance(child.ctx, ast.Load)
                        ):
                            add_issue(
                                issues,
                                "Logic",
                                "Variable may be used before assignment",
                                child.lineno,
                                f"'{name}' is assigned inside try but is not assigned in the exception path.",
                                "If the try block fails before '{0}' is assigned, the later use may raise UnboundLocalError.".format(name),
                                "Give the variable a safe default before the try block or assign it in the exception path.",
                                severity="medium"
                            )
                            break

def remove_duplicate_issues(issues):







    unique = []



    seen = set()







    for issue in issues:







        key = (



            issue.get("category"),



            issue.get("title"),



            issue.get("line"),



            issue.get("message")



        )







        if key in seen:



            continue







        seen.add(key)



        unique.append(issue)







    return unique











def calculate_category_scores(issues):

    """

    Calculate the health score for every analysis category.



    HIGH   = 25 point deduction

    MEDIUM = 12 point deduction

    LOW    = 5 point deduction

    """



    categories = [

        "Logic",

        "Runtime Risk",

        "Exception Handling",

        "Functions",

        "OOP",

        "Best Practices",

        "Naming",

        "Documentation",

        "Readability",

        "Conditions",

        "Loops",

        "Collections"

    ]



    scores = {category: 100 for category in categories}



    for issue in issues:

        category = issue.get("category")



        if category not in scores:

            continue



        severity = str(

            issue.get("severity", "medium")

        ).lower()



        deduction = SEVERITY_POINTS.get(

            severity,

            SEVERITY_POINTS["medium"]

        )



        scores[category] -= deduction



    for category in scores:

        scores[category] = max(

            0,

            min(100, scores[category])

        )



    return scores





def calculate_score(issues):



    if not issues:

        return 100



    severity_points = {

        "high": 18,

        "medium": 8,

        "low": 2

    }



    category_weights = {

        "Logic": 1.5,

        "Runtime Risk": 1.5,

        "Exception Handling": 1.3,

        "Conditions": 1.2,

        "Loops": 1.1,

        "Functions": 1.0,

        "OOP": 1.0,

        "Collections": 0.9,

        "Best Practices": 0.8,

        "Naming": 0.7,

        "Documentation": 0.5,

        "Readability": 0.5

    }



    score = 100



    for issue in issues:



        category = issue.get(

            "category",

            "Best Practices"

        )



        severity = str(

            issue.get(

                "severity",

                "medium"

            )

        ).lower()



        points = severity_points.get(

            severity,

            8

        )



        weight = category_weights.get(

            category,

            0.8

        )



        score -= points * weight





    return max(

        20,

        min(

            100,

            round(score)

        )

    )



def analyze_code(code):







    issues = []







    try:







        tree = ast.parse(code)







    except SyntaxError as error:







        return {



            "success": False,



            "issues": [



                {



                    "category": "Syntax",



                    "title": "Syntax error",



                    "line": error.lineno or 0,



                    "message": error.msg,



                    "why": "Python cannot parse this code.",



                    "how": "Correct the syntax error and analyze again.",



                    "severity": "high"



                }



            ],



            "score": 0,



            "category_scores": {}



        }







    attach_parents(tree)







    analyze_naming(



        tree,



        issues



    )







    analyze_data_types(



        tree,



        issues



    )







    analyze_collections(



        tree,



        issues



    )







    analyze_functions(



        tree,



        issues



    )







    analyze_conditions(



        tree,



        issues



    )







    analyze_if_chains(



        tree,



        issues



    )







    analyze_loops(



        tree,



        issues



    )







    analyze_assignments(



        tree,



        issues



    )







    analyze_return_logic(



        tree,



        issues



    )







    analyze_exceptions(



        tree,



        issues



    )







    analyze_try_blocks(



        tree,



        issues



    )







    analyze_oop(



        tree,



        issues



    )







    analyze_best_practices(



        tree,



        issues



    )







    analyze_readability(



        tree,



        code,



        issues



    )







    analyze_logic_patterns(



        tree,



        issues



    )








    analyze_smart_logic(

        tree,

        issues

    )

    issues = remove_duplicate_issues(



        issues



    )







    score = calculate_score(



        issues



    )







    category_scores = calculate_category_scores(



        issues



    )







    return {



        "success": True,



        "issues": issues,



        "score": score,



        "category_scores": category_scores



    }











if __name__ == "__main__":







    code = """



class student_details:







    def __init__(self, studentName):



        self.studentName = studentName







    def calculateTotal(self, marks, bonus=[]):







        totalAmount = 0







        for mark in marks:



            totalAmount = totalAmount + mark







        if totalAmount > 100 and totalAmount < 50:



            print("Invalid")







        if totalAmount > 50:



            print("Pass")







        elif totalAmount > 80:



            print("Excellent")







        number = int(input("Enter number: "))







        try:



            result = totalAmount / number



        except ValueError:



            print("Invalid")







        return result











numbers = [10, 20, 30]







if numbers == True:



    print("Numbers")







if False:



    print("Never runs")







for i in range(len(numbers)):



    print(numbers[i])











myDictionary = {



    "name": "Aishu",



    "name": "Student"



}











mySet = {1, 2, 2, 3}











def calculateAverage(numbers=[]):







    if len(numbers) > 0:



        return sum(numbers) / len(numbers)







    return "No numbers"











while True:



    print("Running")



"""







    result = analyze_code(code)







    print("Overall Score:", result["score"])







    print("\nCategory Scores:")







    for category, score in result["category_scores"].items():



        print(f"{category}: {score}")







    print("\nIssues:")







    for issue in result["issues"]:







        print(



            f"[{issue['severity'].upper()}] "



            f"[{issue['category']}] "



            f"Line {issue['line']} - "



            f"{issue['title']}"



        )