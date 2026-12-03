
from lark import Lark, Tree, Token

# Membaca grammar dari file numeric_dsl.lark
parser = Lark.open("numeric_dsl.lark", parser="lalr")

# Menentukan tipe hasil operasi aritmetika
def get_result_type(left_type, right_type, operator):

    # Pembagian selalu menghasilkan float
    if operator == "/":
        return "float"

    # Jika salah satu operand float, hasilnya float
    if left_type == "float" or right_type == "float":
        return "float"

    # Jika keduanya int, hasilnya int
    return "int"


# Memeriksa kecocokan tipe variabel dengan hasil ekspresi
def check_assignment(target_type, result_type):

    # Jika tipe sama, penugasan diperbolehkan
    if target_type == result_type:
        return True

    # int boleh dimasukkan ke float
    if target_type == "float" and result_type == "int":
        return True

    # Selain kondisi tersebut, penugasan ditolak
    return False


# Menentukan tipe data dari sebuah ekspresi
def infer_expression_type(node, symbol_table):

    # Jika node berupa angka
    if isinstance(node, Tree) and node.data == "number":
        value = str(node.children[0])

        # Angka desimal bertipe float
        if "." in value:
            return "float"

        # Angka tanpa desimal bertipe int
        return "int"

    # Jika node berupa identifier
    if isinstance(node, Tree) and node.data == "variable":
        name = str(node.children[0])

        # Memeriksa apakah variabel sudah dideklarasikan
        if name not in symbol_table:
            raise ValueError(f"Identifier '{name}' belum dideklarasikan")

        # Mengambil tipe variabel dari symbol table
        return symbol_table[name]["type"]

    # Memeriksa ekspresi yang memiliki operator
    if isinstance(node, Tree):

        result_type = None
        operator = None

        for child in node.children:

            # Jika child berupa operator
            if isinstance(child, Token):
                operator = str(child)

            # Jika child berupa ekspresi atau operand
            elif isinstance(child, Tree):
                child_type = infer_expression_type(child, symbol_table)

                if result_type is None:
                    result_type = child_type
                else:
                    result_type = get_result_type(
                        result_type, child_type, operator
                    )

        return result_type

    raise ValueError("Ekspresi tidak dikenali")

# Contoh program DSL untuk Pengujian 3
code = """
a: int = 10
b: int = a + x
"""

# Melakukan parsing terhadap program DSL
tree = parser.parse(code)

# Membuat symbol table kosong
symbol_table = {}

print("=== HASIL PEMERIKSAAN TYPE CHECKER ===")

# Memeriksa setiap deklarasi variabel
for declaration in tree.children:

    # Melewati baris kosong
    if not isinstance(declaration, Tree):
        continue

    # Mengambil nama variabel dan tipe tujuannya
    name = str(declaration.children[0])
    target_type = str(declaration.children[1])

    # Mengambil ekspresi yang akan diperiksa
    expression = declaration.children[2]

    try:
        # Menentukan tipe hasil ekspresi
        result_type = infer_expression_type(
            expression, symbol_table
        )

        # Memeriksa kecocokan tipe data
        if check_assignment(target_type, result_type):

            print(
                f"{name}: {target_type} = VALID "
                f"(hasil ekspresi: {result_type})"
            )

            # Menyimpan variabel yang valid ke symbol table
            symbol_table[name] = {
                "type": target_type
            }

        else:
            print(
                f"{name}: {target_type} = TYPE ERROR "
                f"(hasil ekspresi: {result_type})"
            )

    except ValueError as error:
        print(f"{name}: ERROR - {error}")
