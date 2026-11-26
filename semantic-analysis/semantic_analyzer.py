import tree_sitter_python as tspython
from tree_sitter import Language, Parser

# 1. Inisialisasi Tree-sitter Python
PY_LANGUAGE = Language(tspython.language())
parser = Parser(PY_LANGUAGE)

with open("simple_order_management.py", "rb") as f:
    source_code = f.read()

tree = parser.parse(source_code)

# 2. Struktur Symbol Table sederhana untuk melacak Class, Attribute, Function, & Scope
classes = {}          # {nama_class: {"attributes": set(), "methods": {nama_method: {"params": dict, "return": str}}}}
global_functions = {} # {nama_func: {"params": dict, "return": str}}
errors = []

def get_text(node):
    return source_code[node.start_byte:node.end_byte].decode("utf-8")

# Tahap 1: Kumpulkan definisi Class, Atribut, Method, dan Fungsi Global (Symbol Table)
def collect_symbols(node):
    if node.type == "class_definition":
        class_name = get_text(node.child_by_field_name("name"))
        classes[class_name] = {"attributes": set(), "methods": {}}
        body = node.child_by_field_name("body")
        for stmt in body.children:
            if stmt.type == "function_definition":
                method_name = get_text(stmt.child_by_field_name("name"))
                ret_node = stmt.child_by_field_name("return_type")
                ret_type = get_text(ret_node) if ret_node else None
                
                # Ambil parameter & anotasi tipenya
                params = {}
                param_list = stmt.child_by_field_name("parameters")
                for p in param_list.children:
                    if p.type == "typed_parameter":
                        p_name = get_text(p.children[0])
                        p_type = get_text(p.child_by_field_name("type"))
                        params[p_name] = p_type
                
                classes[class_name]["methods"][method_name] = {
                    "params": params,
                    "return": ret_type
                }
                
                # Jika __init__, catat semua self.<attr> sebagai atribut resmi class
                if method_name == "__init__":
                    m_body = stmt.child_by_field_name("body")
                    for m_stmt in m_body.walk().node.children:
                        text = get_text(m_stmt)
                        if "self." in text and "=" in text:
                            attr = text.split("self.")[1].split("=")[0].strip()
                            classes[class_name]["attributes"].add(attr)

    elif node.type == "function_definition" and node.parent.type == "module":
        func_name = get_text(node.child_by_field_name("name"))
        ret_node = node.child_by_field_name("return_type")
        ret_type = get_text(ret_node) if ret_node else None
        params = {}
        param_list = node.child_by_field_name("parameters")
        for p in param_list.children:
            if p.type == "typed_parameter":
                p_name = get_text(p.children[0])
                p_type = get_text(p.child_by_field_name("type"))
                params[p_name] = p_type
        global_functions[func_name] = {"params": params, "return": ret_type}

    for child in node.children:
        collect_symbols(child)

# Tahap 2: Analisis Semantik (Scope, Attribute, dan Type Checking) pada CST
def analyze_semantics(node, current_class=None, current_func=None, local_vars=None):
    if local_vars is None:
        local_vars = {}

    if node.type == "class_definition":
        current_class = get_text(node.child_by_field_name("name"))

    elif node.type == "function_definition":
        current_func = get_text(node.child_by_field_name("name"))
        local_vars = {"self": current_class} if current_class else {}
        
        # Masukkan parameter fungsi ke local scope
        param_list = node.child_by_field_name("parameters")
        for p in param_list.children:
            if p.type == "typed_parameter":
                p_name = get_text(p.children[0])
                p_type = get_text(p.child_by_field_name("type"))
                local_vars[p_name] = p_type
            elif p.type == "identifier":
                local_vars[get_text(p)] = "Any"

    # Cek assignment variabel lokal (misal: total = 0, total = total - discount)
    elif node.type == "assignment":
        left = node.child_by_field_name("left")
        right = node.child_by_field_name("right")
        if left and left.type == "identifier":
            var_name = get_text(left)
            if right.type in ("integer", "float") or right.type == "binary_operator":
                local_vars[var_name] = "float"
            elif right.type == "string":                    local_vars[var_name] = "str"
            elif var_name not in local_vars:
                local_vars[var_name] = "Any"

    # Cek loop variable (misal: for order in self.orders / for product in products)
    elif node.type == "for_statement":
        left = node.child_by_field_name("left")
        right = node.child_by_field_name("right")
        if left and left.type == "identifier":
            var_name = get_text(left)
            right_text = get_text(right)
            if "orders" in right_text:
                local_vars[var_name] = "Order"
            elif "products" in right_text:
                local_vars[var_name] = "Product"

    # Cek Attribute Access (misal: order.id atau product.quantity)
    elif node.type == "attribute":
        obj_node = node.child_by_field_name("object")
        attr_node = node.child_by_field_name("attribute")
        if obj_node and attr_node:
            obj_name = get_text(obj_node)
            attr_name = get_text(attr_node)
            obj_type = local_vars.get(obj_name)
            if obj_type in classes:
                valid_attrs = classes[obj_type]["attributes"] | set(classes[obj_type]["methods"].keys())
                if attr_name not in valid_attrs:
                    errors.append(
                        f"[Line {node.start_point[0]+1}] AttributeError: Objek '{obj_name}' (tipe {obj_type}) "
                        f"tidak memiliki atribut '{attr_name}'."
                    )

    # Cek Undefined Variable di dalam Dictionary (misal: "status": order_status)
    elif node.type == "pair":
        val_node = node.child_by_field_name("value")
        if val_node and val_node.type == "identifier":
            val_name = get_text(val_node)
            if val_name not in local_vars and val_name not in classes and val_name not in global_functions:
                errors.append(
                    f"[Line {val_node.start_point[0]+1}] ScopeError (Undefined Variable): "
                    f"Variabel '{val_name}' tidak terdefinisi dalam scope '{current_func}'."
                )

    # Cek Argument Type Mismatch pada pemanggilan method (misal: order.calculate_tax("0.11"))
    elif node.type == "call":
        func_node = node.child_by_field_name("function")
        args_node = node.child_by_field_name("arguments")
        if func_node and func_node.type == "attribute":
            obj_name = get_text(func_node.child_by_field_name("object"))
            method_name = get_text(func_node.child_by_field_name("attribute"))
            obj_type = local_vars.get(obj_name)
            if obj_type in classes and method_name in classes[obj_type]["methods"]:
                expected_params = list(classes[obj_type]["methods"][method_name]["params"].items())
                actual_args = [c for c in args_node.children if c.type not in ("(", ")", ",")]
                for idx, arg in enumerate(actual_args):
                    if idx < len(expected_params):
                        p_name, expected_type = expected_params[idx]
                        actual_type = "str" if arg.type == "string" else ("float" if arg.type in ("integer", "float") else "Any")
                        if expected_type != "Any" and actual_type != "Any" and expected_type != actual_type:
                            errors.append(
                                f"[Line {arg.start_point[0]+1}] TypeError (Argument Mismatch): "
                                f"Method '{obj_type}.{method_name}()' mengharapkan '{p_name}: {expected_type}', "
                                f"tetapi menerima '{actual_type}' ({get_text(arg)})."
                            )

   # Cek Operasi Biner str + float/int (misal: "Total: " + total)
    elif node.type == "binary_operator":
        left = node.child_by_field_name("left")
        right = node.child_by_field_name("right")
        op_node = node.child_by_field_name("operator")
        if op_node and get_text(op_node) == "+" and left and right:
            left_type = "str" if left.type == "string" else local_vars.get(get_text(left), "Any")
            right_type = "str" if right.type == "string" else local_vars.get(get_text(right), "Any")
            if {left_type, right_type} == {"str", "float"}:
                errors.append(
                    f"[Line {node.start_point[0]+1}] TypeError (Unsupported Operand): "
                    f"Tidak dapat menggabungkan tipe '{left_type}' dan '{right_type}' menggunakan operator '+'."
                )

    # Cek Return Type Mismatch (misal: -> float tapi mengembalikan str)
    elif node.type == "return_statement" and current_func in global_functions:
        expected_ret = global_functions[current_func]["return"]
        if expected_ret and len(node.children) > 1:
            ret_expr = node.children[1]
            if ret_expr.type == "binary_operator" and ret_expr.child_by_field_name("left").type == "string":
                actual_ret = "str"
                if expected_ret != actual_ret:
                    errors.append(
                        f"[Line {node.start_point[0]+1}] TypeError (Return Type Mismatch): "
                        f"Fungsi '{current_func}()' mendeklarasikan return '-> {expected_ret}', tetapi mengembalikan '{actual_ret}'."
                    )

    for child in node.children:
        analyze_semantics(child, current_class, current_func, local_vars)

# Jalankan kedua tahap
collect_symbols(tree.root_node)
analyze_semantics(tree.root_node)

print("=== HASIL ANALISIS SEMANTIK DARI CST TREE-SITTER ===")
for i, err in enumerate(errors, 1):
    print(f"{i}. {err}")
