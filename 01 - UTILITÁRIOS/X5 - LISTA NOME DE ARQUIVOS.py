"""
Lista o nome de todos os arquivos da pasta onde este script está salvo
e grava a lista em um arquivo .txt (bloco de notas).

Uso:
    python listar_arquivos.py
"""

import os

# Pasta onde o próprio script está salvo
PASTA = os.path.dirname(os.path.abspath(__file__))

# Nome do arquivo de saída
SAIDA = os.path.join(PASTA, "lista_de_arquivos.txt")

def main():
    # Lista tudo (arquivos e subpastas), ordenado alfabeticamente
    itens = sorted(os.listdir(PASTA))

    with open(SAIDA, "w", encoding="utf-8") as f:
        f.write(f"Pasta: {PASTA}\n")
        f.write(f"Total de itens: {len(itens)}\n")
        f.write("=" * 60 + "\n\n")

        for i, nome in enumerate(itens, start=1):
            caminho = os.path.join(PASTA, nome)
            tipo = " [PASTA]" if os.path.isdir(caminho) else ""
            f.write(f"{i:3d}. {nome}{tipo}\n")

    print(f"Lista gerada em: {SAIDA}")
    print(f"{len(itens)} itens listados.")

if __name__ == "__main__":
    main()