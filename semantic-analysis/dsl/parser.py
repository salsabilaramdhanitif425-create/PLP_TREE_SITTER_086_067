
from pathlib import Path
from lark import Lark

BASE_DIR = Path(__file__).resolve().parent.parent

grammar_path = BASE_DIR / "dsl" / "grammar.lark"
rules_path = BASE_DIR / "rules" / "numeric_check.dsl"

parser = Lark.open(
    str(grammar_path),
    parser="lalr"
)


def parse_dsl():
    """Membaca dan mem-parsing aturan dari file DSL."""

    with open(rules_path, "r", encoding="utf-8") as file:
        code = file.read()

    tree = parser.parse(code)
    return tree


if __name__ == "__main__":
    try:
        tree = parse_dsl()

        print("Parsing DSL berhasil!")
        print("\n=== HASIL PARSE TREE ===")
        print(tree.pretty())

    except Exception as e:
        print("Parsing DSL gagal!")
        print(e)