from pathlib import Path
import fitz  # PyMuPDF

# Pasta onde este script está
PASTA_ORIGEM = Path(__file__).resolve().parent

# Pasta de saída
PASTA_SAIDA = PASTA_ORIGEM / "pdfs_reduzidos"
PASTA_SAIDA.mkdir(exist_ok=True)

# Extensões aceitas
ARQUIVOS = sorted(PASTA_ORIGEM.glob("*.pdf"))


def reduzir_pdf(arquivo_entrada, arquivo_saida):
    doc_original = fitz.open(arquivo_entrada)
    doc_novo = fitz.open()

    for pagina_original in doc_original:
        # Mantém exatamente o tamanho da página
        rect = pagina_original.rect

        pagina_nova = doc_novo.new_page(
            width=rect.width,
            height=rect.height
        )

        # Extrai os blocos de texto
        blocos = pagina_original.get_text("dict")["blocks"]

        for bloco in blocos:
            # Ignora imagens e outros tipos de bloco
            if bloco.get("type") != 0:
                continue

            for linha in bloco.get("lines", []):
                for span in linha.get("spans", []):
                    texto = span.get("text", "")

                    if not texto.strip():
                        continue

                    bbox = span.get("bbox")
                    if not bbox:
                        continue

                    x0, y0, x1, y1 = bbox

                    # Informações originais da fonte
                    tamanho = span.get("size", 10)
                    fonte = span.get("font", "helv")
                    flags = span.get("flags", 0)
                    cor = span.get("color", 0)

                    # Tenta escolher uma fonte PDF básica.
                    # Isso evita incorporar arquivos de fonte grandes.
                    fonte_pdf = "helv"

                    if flags & 2:  # itálico
                        fonte_pdf = "heit"

                    if flags & 16:  # negrito
                        fonte_pdf = "hebo"

                    if (flags & 2) and (flags & 16):
                        fonte_pdf = "hebi"

                    # Converte cor inteira para RGB
                    r = ((cor >> 16) & 255) / 255
                    g = ((cor >> 8) & 255) / 255
                    b = (cor & 255) / 255

                    # Inserção pelo ponto inferior esquerdo.
                    # A posição vertical é ajustada usando o bbox.
                    pagina_nova.insert_text(
                        (x0, y1),
                        texto,
                        fontsize=tamanho,
                        fontname=fonte_pdf,
                        color=(r, g, b),
                        overlay=True,
                    )

    # Compactação do PDF
    doc_novo.save(
        arquivo_saida,
        garbage=4,
        deflate=True,
        clean=True,
    )

    doc_original.close()
    doc_novo.close()


def main():
    if not ARQUIVOS:
        print("Nenhum PDF encontrado na pasta.")
        return

    print(f"Encontrados {len(ARQUIVOS)} PDF(s).")
    print()

    for arquivo in ARQUIVOS:
        saida = PASTA_SAIDA / arquivo.name

        try:
            tamanho_original = arquivo.stat().st_size

            reduzir_pdf(arquivo, saida)

            tamanho_novo = saida.stat().st_size

            reducao = (
                (1 - tamanho_novo / tamanho_original) * 100
                if tamanho_original
                else 0
            )

            print(f"✓ {arquivo.name}")
            print(
                f"  {tamanho_original / 1024:.1f} KB → "
                f"{tamanho_novo / 1024:.1f} KB "
                f"({reducao:.1f}% menor)"
            )
            print()

        except Exception as e:
            print(f"✗ Erro em {arquivo.name}: {e}")

    print(f"Arquivos salvos em:")
    print(PASTA_SAIDA)


if __name__ == "__main__":
    main()