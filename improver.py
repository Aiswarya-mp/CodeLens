import ast



class CodeImprover(ast.NodeTransformer):

    def visit_ClassDef(self, node):
        """
        Convert class names to PascalCase.
        """

        if (
            not node.name.startswith("__")
            and "_" in node.name
        ):
            node.name = "".join(
                part.capitalize()
                for part in node.name.split("_")
                if part
            )

        self.generic_visit(node)
        return node

    def visit_FunctionDef(self, node):
        """
        Convert function names and parameter names
        to snake_case and replace mutable defaults.
        """

        # Function name
        if not node.name.startswith("__"):
            node.name = to_snake_case(node.name)

        # Parameter names
        for arg in node.args.args:
            if not arg.arg.startswith("__"):
                arg.arg = to_snake_case(arg.arg)

        # Replace mutable default arguments
        for index, default in enumerate(node.args.defaults):

            if is_mutable_default(default):

                # Find corresponding argument
                arg_index = (
                    len(node.args.args)
                    - len(node.args.defaults)
                    + index
                )

                if arg_index >= 0:
                    arg = node.args.args[arg_index]

                    # Replace default with None
                    node.args.defaults[index] = ast.Constant(
                        value=None
                    )

                    # Add:
                    #
                    # if argument is None:
                    #     argument = []
                    #
                    initialization = ast.If(
                        test=ast.Compare(
                            left=ast.Name(
                                id=arg.arg,
                                ctx=ast.Load()
                            ),
                            ops=[ast.Is()],
                            comparators=[
                                ast.Constant(value=None)
                            ]
                        ),
                        body=[
                            ast.Assign(
                                targets=[
                                    ast.Name(
                                        id=arg.arg,
                                        ctx=ast.Store()
                                    )
                                ],
                                value=ast.List(
                                    elts=[],
                                    ctx=ast.Load()
                                )
                            )
                        ],
                        orelse=[]
                    )

                    node.body.insert(0, initialization)

        self.generic_visit(node)
        return node

    def visit_arg(self, node):
        """
        Improve parameter names.
        """

        if not node.arg.startswith("__"):
            node.arg = to_snake_case(node.arg)

        return node

    def visit_Name(self, node):
        """
        Improve variable names.
        """

        if not node.id.startswith("__"):
            node.id = to_snake_case(node.id)

        return node

    def visit_Attribute(self, node):
        """
        Improve instance attribute names.
        """

        node.attr = to_snake_case(node.attr)

        self.generic_visit(node)

        return node

    def visit_For(self, node):
        """
        Convert:

            for i in range(len(numbers)):
                print(numbers[i])

        into:

            for number in numbers:
                print(number)

        only when the pattern is safe and simple.
        """

        self.generic_visit(node)

        if not isinstance(node.iter, ast.Call):
            return node

        call = node.iter

        if (
            isinstance(call.func, ast.Name)
            and call.func.id == "range"
            and len(call.args) == 1
        ):
            argument = call.args[0]

            if (
                isinstance(argument, ast.Call)
                and isinstance(argument.func, ast.Name)
                and argument.func.id == "len"
                and len(argument.args) == 1
                and isinstance(argument.args[0], ast.Name)
            ):
                collection_name = argument.args[0].id

                if isinstance(node.target, ast.Name):

                    index_name = node.target.id

                    replacement_name = singular_name(
                        collection_name
                    )

                    # Replace references such as numbers[i]
                    node.body = replace_index_access(
                        node.body,
                        index_name,
                        collection_name,
                        replacement_name
                    )

                    node.target = ast.Name(
                        id=replacement_name,
                        ctx=ast.Store()
                    )

                    node.iter = ast.Name(
                        id=collection_name,
                        ctx=ast.Load()
                    )

        return node

    def visit_Dict(self, node):
        """
        Remove duplicate constant dictionary keys.
        """

        seen = set()

        new_keys = []
        new_values = []

        for key, value in zip(node.keys, node.values):

            key_value = constant_value(key)

            if key_value is not None:

                if key_value in seen:
                    continue

                seen.add(key_value)

            new_keys.append(key)
            new_values.append(value)

        node.keys = new_keys
        node.values = new_values

        self.generic_visit(node)

        return node

    def visit_Set(self, node):
        """
        Remove duplicate constant values from set literals.
        """

        seen = set()
        new_elements = []

        for element in node.elts:

            value = constant_value(element)

            if value is not None:

                if value in seen:
                    continue

                seen.add(value)

            new_elements.append(element)

        node.elts = new_elements

        self.generic_visit(node)

        return node


# ---------------------------------------------------------
# HELPERS
# ---------------------------------------------------------

def to_snake_case(name):

    if not name:
        return name

    result = ""

    for char in name:

        if char.isupper():

            if result:
                result += "_"

            result += char.lower()

        else:
            result += char

    return result


def is_mutable_default(node):

    return isinstance(
        node,
        (
            ast.List,
            ast.Dict,
            ast.Set
        )
    )


def constant_value(node):

    if isinstance(node, ast.Constant):

        return node.value

    return None


def singular_name(name):

    if name.endswith("ies"):
        return name[:-3] + "y"

    if name.endswith("s") and not name.endswith("ss"):
        return name[:-1]

    return name + "_item"


def replace_index_access(
    statements,
    index_name,
    collection_name,
    replacement_name
):

    for statement in statements:

        for child in ast.walk(statement):

            if not isinstance(child, ast.Subscript):
                continue

            if not isinstance(child.value, ast.Name):
                continue

            if child.value.id != collection_name:
                continue

            slice_node = child.slice

            if (
                isinstance(slice_node, ast.Name)
                and slice_node.id == index_name
            ):
                child.__class__ = ast.Name
                child.id = replacement_name
                child.ctx = ast.Load()

    return statements


# ---------------------------------------------------------
# DOCSTRING HELPERS
# ---------------------------------------------------------

def add_missing_docstrings(tree):

    for node in ast.walk(tree):

        if isinstance(
            node,
            (
                ast.FunctionDef,
                ast.AsyncFunctionDef,
                ast.ClassDef
            )
        ):

            if not node.body:
                continue

            first = node.body[0]

            if (
                not isinstance(first, ast.Expr)
                or not isinstance(
                    first.value,
                    ast.Constant
                )
                or not isinstance(
                    first.value.value,
                    str
                )
            ):

                if isinstance(node, ast.ClassDef):

                    text = (
                        f"Represent the "
                        f"{to_readable_name(node.name)}."
                    )

                else:

                    text = (
                        f"Perform the "
                        f"{to_readable_name(node.name)} operation."
                    )

                node.body.insert(
                    0,
                    ast.Expr(
                        value=ast.Constant(
                            value=text
                        )
                    )
                )


def to_readable_name(name):

    return name.replace("_", " ")


# ---------------------------------------------------------
# MAIN FUNCTION
# ---------------------------------------------------------

def generate_suggested_code(code):

    try:

        tree = ast.parse(code)

        tree = CodeImprover().visit(tree)

        add_missing_docstrings(tree)

        ast.fix_missing_locations(tree)

        improved_code = ast.unparse(tree)

        return improved_code

    except Exception:

       

        return code