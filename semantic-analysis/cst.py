import sys
import tree_sitter_python as tspython
from tree_sitter import Language, Parser

NAMA_FILE = "simple_order_management.py"   

parser = Parser(Language(tspython.language()))
code = open(NAMA_FILE, "rb").read()
tree = parser.parse(code)

def walk(cursor, depth=0):
    node = cursor.node
    field = cursor.field_name
    prefix = f"{field}: " if field else ""
    label = node.type if node.is_named else f'"{node.type}"'
    r, c = node.start_point
    print("  " * depth + f"{prefix}{label} [{r+1}:{c}]")
    if cursor.goto_first_child():
        while True:
            walk(cursor, depth + 1)
            if not cursor.goto_next_sibling():
                break
        cursor.goto_parent()

print("Ada error sintaks?", tree.root_node.has_error)

with open("hasil_cst_lengkap.txt", "w", encoding="utf-8") as f:
    sys.stdout = f
    walk(tree.walk())