import fitz
import numpy as np
from pathlib import Path


def pdf_para_npy(pdf_path: Path, pasta_saida: Path, dpi: int = 100) -> None:
    doc = fitz.open(pdf_path)

    try:
        page = doc[0]

        escala = dpi / 72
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

        # Garante que a pasta de saída exista
        pasta_saida.mkdir(parents=True, exist_ok=True)

        # Salva o NPY dentro da pasta de saída
        npy_path = pasta_saida / f"{pdf_path.stem}.npy"

        np.save(npy_path, imagem)

        print(f"Convertido: {pdf_path.name} -> {npy_path}")


    finally:
        doc.close()


def converter_pasta(pasta: str = ".") -> None:
    pasta = Path(pasta)

    # Cria uma subpasta chamada "npy" dentro da pasta dos PDFs
    pasta_saida = pasta / "npy"
    pasta_saida.mkdir(parents=True, exist_ok=True)

    pdfs = list(pasta.glob("*.pdf"))

    if not pdfs:
        print("Nenhum PDF encontrado.")
        return

    for pdf_path in pdfs:
        pdf_para_npy(pdf_path, pasta_saida)


if __name__ == "__main__":
    converter_pasta(
        r"C:\Users\Usuário 1\Documents\LEITOR DE FATURAS LOCAL\Faturas\ENERGISA"
    )