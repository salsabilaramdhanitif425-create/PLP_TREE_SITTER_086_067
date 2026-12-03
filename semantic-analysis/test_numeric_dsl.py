
from lark import Lark

# Membaca grammar dari file numeric_dsl.lark
parser = Lark.open(
    "numeric_dsl.lark",
    parser="lalr"
)

# Contoh program DSL
code = """
x: int = 10
y: float = 2.5
z: int = x + 5
"""

# Melakukan parsing
try:
    tree = parser.parse(code)
    print("Parsing berhasil!")
    print(tree.pretty())

except Exception as e:
    print("Parsing gagal!")
    print(e)
