"""
gerar_gabaritos.py

Gera os arquivos .npy de gabaritos a partir de TODOS os PDFs localizados
na MESMA pasta em que este script está.

Os arquivos .npy são salvos em uma subpasta chamada "Gabaritos" criada
dentro da pasta do script.

Usa a MESMA função de pré-processamento (pdf_para_imagem_gray) utilizada
pela classificação em tempo de execução.

Uso:
    python gerar_gabaritos.py
"""

import sys
from pathlib import Path

import fitz          # PyMuPDF
import numpy as np


# ============================================================== #
# DEFINIÇÃO DE DIRETÓRIOS (BASEADOS NA LOCALIZAÇÃO DO SCRIPT)
# ============================================================== #
# Funciona tanto rodando como .py quanto empacotado como .exe (PyInstaller)
if getattr(sys, "frozen", False):
    DIRETORIO_SCRIPT = Path(sys.executable).resolve().parent
else:
    DIRETORIO_SCRIPT = Path(__file__).resolve().parent

# Pasta onde os PDFs de referência devem estar (a própria pasta do script)
PASTA_PDFS = DIRETORIO_SCRIPT

# Subpasta onde os .npy serão salvos
PASTA_GABARITOS = DIRETORIO_SCRIPT / "Gabaritos"


# ============================================================== #
# IMPORTAÇÃO DA FUNÇÃO DE PRÉ-PROCESSAMENTO
# ============================================================== #
def pdf_para_imagem_gray(doc: fitz.Document, dpi: int = 50) -> np.ndarray:

    page = doc[0]

    escala = dpi / 50
    matriz = fitz.Matrix(escala, escala)

    pix = page.get_pixmap(
        matrix=matriz,
        colorspace=fitz.csGRAY,
        alpha=False
    )

    imagem = np.frombuffer(
        pix.samples,
        dtype=np.uint8
    ).reshape(
        pix.height,
        pix.width
    )

    return imagem.copy()


# ============================================================== #
# GERAÇÃO DOS GABARITOS
# ============================================================== #
def gerar_gabaritos() -> None:
    """
    Percorre TODOS os PDFs da pasta do script, aplica o mesmo
    pré-processamento usado na classificação e salva cada um como
    um arquivo .npy na subpasta 'Gabaritos'.
    """
    # ---- Garante que a pasta de saída exista ----
    PASTA_GABARITOS.mkdir(parents=True, exist_ok=True)

    # ---- Coleta todos os PDFs da pasta do script ----
    pdfs = sorted(PASTA_PDFS.glob("*.pdf"))

    print("=" * 60)
    print("  Gerador de Gabaritos (.npy)")
    print("=" * 60)
    print(f"Pasta de origem (PDFs): {PASTA_PDFS}")
    print(f"Pasta de destino (.npy): {PASTA_GABARITOS}")
    print("-" * 60)

    if not pdfs:
        print("[Gab] Nenhum PDF encontrado na pasta do script.")
        print(f"[Gab] Coloque os PDFs de referência em: {PASTA_PDFS}")
        return

    print(f"[Gab] Encontrado(s) {len(pdfs)} PDF(s). Iniciando processamento...\n")

    total_ok = 0
    total_falhas = 0

    for idx, pdf_path in enumerate(pdfs, start=1):
        nome_saida = pdf_path.stem               # ex.: "modelo_energisa_v1"
        caminho_npy = PASTA_GABARITOS / f"{nome_saida}.npy"

        print(f"[Gab] ({idx}/{len(pdfs)}) Processando: {pdf_path.name}")

        try:
            # Abre o PDF de referência
            with fitz.open(pdf_path) as doc:
                # Aplica EXATAMENTE o mesmo pipeline de imagem da classificação
                imagem = pdf_para_imagem_gray(doc)

            # Salva como .npy (mesmo formato esperado por np.load na classificação)
            np.save(caminho_npy, imagem)

            print(f"[Gab]   → Salvo: {caminho_npy.relative_to(DIRETORIO_SCRIPT)}  "
                  f"(shape={imagem.shape}, dtype={imagem.dtype})\n")
            total_ok += 1

        except Exception as e:
            # Não interrompe o lote inteiro por causa de um PDF problemático
            print(f"[Gab]   !! Falha ao processar {pdf_path.name}: {e}\n", file=sys.stderr)
            total_falhas += 1

    # ---- Resumo final ----
    print("-" * 60)
    print(f"[Gab] Concluído. Sucesso: {total_ok} | Falhas: {total_falhas}")
    print(f"[Gab] Gabaritos disponíveis em: {PASTA_GABARITOS}")


# ============================================================== #
# PONTO DE ENTRADA
# ============================================================== #
if __name__ == "__main__":
    try:
        gerar_gabaritos()
    except Exception as e:
        print(f"\n[ERRO] {e}", file=sys.stderr)
        sys.exit(1)