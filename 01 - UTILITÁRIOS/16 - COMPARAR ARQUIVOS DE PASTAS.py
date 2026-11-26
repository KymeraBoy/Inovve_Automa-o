"""
Script para comparar duas pastas e mover arquivos únicos.

- Arquivos que existem apenas na pasta A -> movidos para A/_unicos
- Arquivos que existem apenas na pasta B -> movidos para B/_unicos
- Arquivos com o mesmo nome em ambas as pastas permanecem onde estão.
"""

import os
import shutil
from pathlib import Path


def comparar_e_mover(pasta_a: str, pasta_b: str, subpasta: str = "_unicos") -> None:
    pasta_a = Path(pasta_a)
    pasta_b = Path(pasta_b)

    if not pasta_a.is_dir():
        raise NotADirectoryError(f"Pasta inválida: {pasta_a}")
    if not pasta_b.is_dir():
        raise NotADirectoryError(f"Pasta inválida: {pasta_b}")

    # Coleta apenas arquivos (ignora subpastas) pelo nome
    nomes_a = {f.name for f in pasta_a.iterdir() if f.is_file()}
    nomes_b = {f.name for f in pasta_b.iterdir() if f.is_file()}

    unicos_a = nomes_a - nomes_b
    unicos_b = nomes_b - nomes_a

    # Cria subpastas de destino apenas se houver arquivos para mover
    destino_a = pasta_a / subpasta
    destino_b = pasta_b / subpasta

    if unicos_a:
        destino_a.mkdir(exist_ok=True)
    if unicos_b:
        destino_b.mkdir(exist_ok=True)

    movidos_a = 0
    movidos_b = 0

    for nome in sorted(unicos_a):
        origem = pasta_a / nome
        try:
            shutil.move(str(origem), str(destino_a / nome))
            movidos_a += 1
            print(f"[A -> {subpasta}] {nome}")
        except Exception as e:
            print(f"ERRO ao mover '{nome}' da pasta A: {e}")

    for nome in sorted(unicos_b):
        origem = pasta_b / nome
        try:
            shutil.move(str(origem), str(destino_b / nome))
            movidos_b += 1
            print(f"[B -> {subpasta}] {nome}")
        except Exception as e:
            print(f"ERRO ao mover '{nome}' da pasta B: {e}")

    print("\n--- Resumo ---")
    print(f"Arquivos únicos em A ({pasta_a}): {len(unicos_a)} (movidos: {movidos_a})")
    print(f"Arquivos únicos em B ({pasta_b}): {len(unicos_b)} (movidos: {movidos_b})")


if __name__ == "__main__":
    pasta_a = input("Caminho da PRIMEIRA pasta: ").strip().strip('"')
    pasta_b = input("Caminho da SEGUNDA pasta: ").strip().strip('"')

    comparar_e_mover(pasta_a, pasta_b)
    input("\nPressione ENTER para sair...")