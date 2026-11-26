from pathlib import Path
import numpy as np
from pypdf import PdfReader


# Pasta onde este script está localizado
pasta = Path(__file__).resolve().parent

# Encontra todos os PDFs da pasta
pdfs = list(pasta.glob("*.pdf"))

if not pdfs:
    print("Nenhum arquivo PDF encontrado.")
    exit()

for pdf in pdfs:
    try:
        print(f"Convertendo: {pdf.name}")

        # Abre o PDF
        reader = PdfReader(str(pdf))

        # Extrai o texto de cada página
        paginas = []

        for pagina in reader.pages:
            texto = pagina.extract_text() or ""
            paginas.append(texto)

        # Nome do arquivo .npy
        arquivo_saida = pasta / f"{pdf.stem}.npy"

        # Salva como array NumPy
        np.save(arquivo_saida, np.array(paginas, dtype=object))

        print(f"Salvo em: {arquivo_saida}")

    except Exception as e:
        print(f"Erro ao converter {pdf.name}: {e}")

print("\nConversão concluída!")