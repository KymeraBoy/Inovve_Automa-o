import pymupdf
import sys
import os
from datetime import datetime


# ============================================================
#  CONFIGURAÇÕES
# ============================================================

LARGURA_PAGINA_PADRAO = 595


# ============================================================
#  FUNÇÕES AUXILIARES
# ============================================================

def decodificar_flags(flags):
    """Traduz as flags de formatação de um span em texto legível."""
    marcas = []
    if flags & 2**0:
        marcas.append("sobrescrito")
    if flags & 2**1:
        marcas.append("itálico")
    if flags & 2**2:
        marcas.append("serifada")
    if flags & 2**3:
        marcas.append("monoespaçada")
    if flags & 2**4:
        marcas.append("negrito")
    return ", ".join(marcas) if marcas else "normal"


def fmt_bbox(bbox):
    return f"({bbox[0]:.1f}, {bbox[1]:.1f}, {bbox[2]:.1f}, {bbox[3]:.1f})"


def fmt_cor(cor_int):
    return f"#{cor_int:06x}"


def texto_do_bloco(bloco):
    if bloco.get("type") != 0:
        return ""
    partes = []
    for linha in bloco.get("lines", []):
        texto_linha = "".join(span["text"] for span in linha.get("spans", []))
        partes.append(texto_linha)
    return "\n".join(partes)


def contagem_spans(bloco):
    if bloco.get("type") != 0:
        return 0
    return sum(len(linha.get("spans", [])) for linha in bloco.get("lines", []))


# ============================================================
#  MAPA VISUAL DA PÁGINA
# ============================================================

def gerar_mapa_pagina(pagina, blocos, largura_mapa=70, altura_mapa=30):
    rect = pagina.rect
    largura_pag = rect.width or LARGURA_PAGINA_PADRAO
    altura_pag = rect.height or LARGURA_PAGINA_PADRAO

    grade = [[" " for _ in range(largura_mapa)] for _ in range(altura_mapa)]

    for i, bloco in enumerate(blocos):
        if bloco.get("type") != 0:
            continue
        bx0, by0, bx1, by1 = bloco["bbox"]

        gx0 = max(0, min(largura_mapa - 1, int(bx0 / largura_pag * largura_mapa)))
        gx1 = max(0, min(largura_mapa - 1, int(bx1 / largura_pag * largura_mapa)))
        gy0 = max(0, min(altura_mapa - 1, int(by0 / altura_pag * altura_mapa)))
        gy1 = max(0, min(altura_mapa - 1, int(by1 / altura_pag * altura_mapa)))

        if gx1 == gx0:
            gx1 = min(largura_mapa - 1, gx0 + 1)
        if gy1 == gy0:
            gy1 = min(altura_mapa - 1, gy0 + 1)

        if i < 10:
            char = str(i)
        elif i < 36:
            char = chr(ord("A") + i - 10)
        else:
            char = "*"

        for gy in range(gy0, gy1 + 1):
            for gx in range(gx0, gx1 + 1):
                grade[gy][gx] = char

    linhas = ["  ┌" + "─" * largura_mapa + "┐"]
    for linha in grade:
        linhas.append(f"  │{''.join(linha)}│")
    linhas.append("  └" + "─" * largura_mapa + "┘")

    return "\n".join(linhas)


# ============================================================
#  INSPEÇÃO DE BLOCOS
# ============================================================

def inspecionar_bloco(bloco, indice, pagina_rect):
    linhas_saida = []

    tipo = bloco.get("type")
    bbox = bloco["bbox"]

    if tipo == 0:
        n_linhas = len(bloco.get("lines", []))
        n_spans = contagem_spans(bloco)

        linhas_saida.append("┌" + "─" * 68)
        linhas_saida.append(f"│ BLOCO #{indice} [TEXTO]")
        linhas_saida.append(f"│ bbox = {fmt_bbox(bbox)}")
        linhas_saida.append(f"│ linhas = {n_linhas}  |  spans = {n_spans}")
        linhas_saida.append("├" + "─" * 68)

        for i, linha in enumerate(bloco.get("lines", [])):
            linhas_saida.append(
                f"│ LINHA {i}  bbox={fmt_bbox(linha['bbox'])}  "
                f"dir={tuple(round(d, 2) for d in linha.get('dir', (1, 0)))}"
            )
            for j, span in enumerate(linha.get("spans", [])):
                texto = span["text"]
                fonte = span["font"]
                tamanho = span["size"]
                flags = span["flags"]
                cor = span["color"]
                origem = span.get("origin", (0, 0))
                marcadores = decodificar_flags(flags)

                linhas_saida.append(f"│   SPAN {j}: \"{texto}\"")
                linhas_saida.append(f"│     fonte      = {fonte}")
                linhas_saida.append(f"│     tamanho    = {tamanho:.2f}pt")
                linhas_saida.append(f"│     formatação = {marcadores}")
                linhas_saida.append(f"│     cor        = {fmt_cor(cor)}")
                linhas_saida.append(f"│     bbox       = {fmt_bbox(span['bbox'])}")
                linhas_saida.append(f"│     origem     = ({origem[0]:.1f}, {origem[1]:.1f})")

        texto_completo = texto_do_bloco(bloco)
        linhas_saida.append("├" + "─" * 68)
        linhas_saida.append("│ TEXTO COMPLETO:")
        for linha_txt in texto_completo.split("\n"):
            linhas_saida.append(f"│   {linha_txt}")
        linhas_saida.append("└" + "─" * 68)

    elif tipo == 1:
        linhas_saida.append("┌" + "─" * 68)
        linhas_saida.append(f"│ BLOCO #{indice} [IMAGEM]")
        linhas_saida.append(f"│ bbox = {fmt_bbox(bbox)}")
        largura = bbox[2] - bbox[0]
        altura = bbox[3] - bbox[1]
        linhas_saida.append(f"│ dimensões = {largura:.1f} x {altura:.1f} pts")
        linhas_saida.append(f"│ resolução = {bloco.get('width', '?')} x {bloco.get('height', '?')} px")
        linhas_saida.append(f"│ bits por componente = {bloco.get('bpc', '?')}")
        linhas_saida.append(f"│ cores = {bloco.get('colorspace', '?')}")
        linhas_saida.append("└" + "─" * 68)

    else:
        linhas_saida.append(
            f"BLOCO #{indice} [tipo desconhecido={tipo}] bbox={fmt_bbox(bbox)}"
        )

    return "\n".join(linhas_saida)


# ============================================================
#  ANÁLISE POR PÁGINA
# ============================================================

def analisar_pagina(pagina, num_pag, arquivo, mostrar_mapa=True):
    rect = pagina.rect
    blocos = pagina.get_text("dict")["blocks"]

    n_texto = sum(1 for b in blocos if b.get("type") == 0)
    n_imagem = sum(1 for b in blocos if b.get("type") == 1)
    n_outros = len(blocos) - n_texto - n_imagem

    arquivo.write("\n")
    arquivo.write("=" * 70 + "\n")
    arquivo.write(f"📃 PÁGINA {num_pag}\n")
    arquivo.write("=" * 70 + "\n")
    arquivo.write(f"  Dimensões        : {rect.width:.1f} x {rect.height:.1f} pts\n")
    arquivo.write(f"  Rotação          : {pagina.rotation}°\n")
    arquivo.write(f"  Total de blocos  : {len(blocos)}\n")
    arquivo.write(f"    - Texto        : {n_texto}\n")
    arquivo.write(f"    - Imagem       : {n_imagem}\n")
    arquivo.write(f"    - Outros       : {n_outros}\n")
    arquivo.write(f"  Texto bruto      : {len(pagina.get_text())} caracteres\n")

    if mostrar_mapa and blocos:
        arquivo.write("\n")
        arquivo.write("  🗺️  MAPA VISUAL DA PÁGINA (cada caractere = 1 bloco)\n")
        arquivo.write("     Dígitos 0-9 = blocos #0 a #9 | Letras A-Z = blocos #10 a #35 | * = #36+\n")
        arquivo.write("\n")
        arquivo.write(gerar_mapa_pagina(pagina, blocos))
        arquivo.write("\n")

    arquivo.write("\n")
    arquivo.write("  🔍 DETALHAMENTO DE CADA BLOCO\n")
    arquivo.write("\n")

    for i, bloco in enumerate(blocos):
        arquivo.write(inspecionar_bloco(bloco, i, rect))
        arquivo.write("\n\n")


# ============================================================
#  RESUMO DE FONTES
# ============================================================

def resumo_fontes(doc, arquivo):
    fontes = {}
    total_spans = 0

    for pagina in doc:
        blocos = pagina.get_text("dict")["blocks"]
        for bloco in blocos:
            if bloco.get("type") != 0:
                continue
            for linha in bloco.get("lines", []):
                for span in linha.get("spans", []):
                    chave = (span["font"], round(span["size"], 1))
                    fontes[chave] = fontes.get(chave, 0) + 1
                    total_spans += 1

    arquivo.write("\n")
    arquivo.write("=" * 70 + "\n")
    arquivo.write("🔤 RESUMO DE FONTES USADAS NO DOCUMENTO\n")
    arquivo.write("=" * 70 + "\n")
    arquivo.write(f"  Total de spans no documento: {total_spans}\n")
    arquivo.write(f"  Combinações (fonte, tamanho): {len(fontes)}\n")
    arquivo.write("\n")
    arquivo.write("  Contagem por combinação (ordenado por frequência):\n")
    arquivo.write("\n")

    for (fonte, tamanho), contagem in sorted(fontes.items(), key=lambda x: -x[1]):
        arquivo.write(f"    {contagem:4d}x  {fonte:30s}  {tamanho:5.1f}pt\n")


# ============================================================
#  MAIN
# ============================================================

def main():
    if len(sys.argv) > 1:
        caminho = sys.argv[1]
    else:
        caminho = input("📎 Caminho do arquivo PDF: ").strip().strip('"').strip("'")

    if not os.path.isfile(caminho):
        print(f"❌ Arquivo não encontrado: {caminho}")
        return

    resp = input("🗺️  Gerar mapa visual das páginas? (s/n) [s]: ").strip().lower()
    mostrar_mapa = resp != "n"

    resp_pag = input("📄 Páginas a analisar (ex: 1,2,3 ou 'todas') [todas]: ").strip()

    doc = pymupdf.open(caminho)

    if not resp_pag or resp_pag.lower() == "todas":
        paginas = list(range(doc.page_count))
    else:
        try:
            paginas = [int(p.strip()) - 1 for p in resp_pag.split(",")]
        except ValueError:
            print("❌ Formato inválido de páginas. Analisando todas.")
            paginas = list(range(doc.page_count))

    base = os.path.splitext(os.path.basename(caminho))[0]
    nome_saida = f"{base}_analise.txt"
    # Salva no mesmo diretório do PDF
    diretorio = os.path.dirname(os.path.abspath(caminho))
    caminho_saida = os.path.join(diretorio, nome_saida)

    try:
        with open(caminho_saida, "w", encoding="utf-8") as saida:
            saida.write("=" * 70 + "\n")
            saida.write("ANÁLISE DETALHADA DE BLOCOS DE PDF\n")
            saida.write("=" * 70 + "\n")
            saida.write(f"Arquivo          : {caminho}\n")
            saida.write(f"Data da análise  : {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n")
            saida.write(f"Total de páginas : {doc.page_count}\n")
            saida.write(f"Páginas analisadas: {[p + 1 for p in paginas]}\n")

            meta = doc.metadata or {}
            saida.write("\nMetadados:\n")
            for chave in ["title", "author", "subject", "creator",
                          "producer", "format", "creationDate"]:
                valor = meta.get(chave)
                if valor:
                    saida.write(f"  {chave:15}: {valor}\n")

            for num_pag in paginas:
                if 0 <= num_pag < doc.page_count:
                    analisar_pagina(doc[num_pag], num_pag + 1, saida,
                                    mostrar_mapa=mostrar_mapa)

            resumo_fontes(doc, saida)

            saida.write("\n" + "=" * 70 + "\n")
            saida.write("✅ Análise concluída.\n")
            saida.write("=" * 70 + "\n")

    finally:
        doc.close()

    print(f"✅ Análise salva em: {caminho_saida}")


if __name__ == "__main__":
    main()