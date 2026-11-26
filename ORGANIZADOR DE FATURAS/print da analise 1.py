import fitz  # PyMuPDF
import os
import glob

# Coordenadas alvo (x0, y0, x1, y1)
# MÊS DE REFERÊNCIA
# ALVO_X0 = 62.8
# ALVO_Y0 = 248.9
# ALVO_X1 = 270.2
# ALVO_Y1 = 258.8
# TOLERANCIA = 20.0
# PAGINA_ALVO = 1

# UNIDADE CONSUMIDORA
# ALVO_X0 = 236.6
# ALVO_Y0 = 188.8
# ALVO_X1 = 504.3
# ALVO_Y1 = 198.0
# TOLERANCIA = 10.0
# PAGINA_ALVO = 1

# MUNICÍPIO
ALVO_X0 = 48.5
ALVO_Y0 = 197.4
ALVO_X1 = 108.4
ALVO_Y1 =202.9
TOLERANCIA = 20.0
PAGINA_ALVO = 1









def dentro_da_tolerancia(x0, y0, x1, y1, tol):
    return (
        abs(x0 - ALVO_X0) <= tol and
        abs(y0 - ALVO_Y0) <= tol and
        abs(x1 - ALVO_X1) <= tol and
        abs(y1 - ALVO_Y1) <= tol
    )


def analisar_pdf(caminho_pdf):
    nome_pdf = os.path.basename(caminho_pdf)
    print("=" * 70)
    print(f"PDF: {nome_pdf}")

    try:
        doc = fitz.open(caminho_pdf)
    except Exception as e:
        print(f"  ERRO ao abrir: {e}")
        print("=" * 70)
        return

    if len(doc) < PAGINA_ALVO:
        print(f"  PDF tem apenas {len(doc)} página(s); página {PAGINA_ALVO} não existe.")
        print("=" * 70)
        doc.close()
        return

    pagina = doc[PAGINA_ALVO - 1]
    blocos = pagina.get_text("blocks")

    # Reconstitui o contador global exatamente como no script principal
    contador_global = 0
    encontradas = []

    for num_pagina, pag in enumerate(doc):
        for b in pag.get_text("blocks"):
            x0, y0, x1, y1, texto, num, tipo = b
            texto = texto.strip()
            if not texto:
                continue

            contador_global += 1

            # Só interessa a página 1
            if num_pagina + 1 != PAGINA_ALVO:
                continue

            nome_caixa = f"Caixa_P{num_pagina+1}_{contador_global:03d}"

            if dentro_da_tolerancia(x0, y0, x1, y1, TOLERANCIA):
                encontradas.append({
                    "nome": nome_caixa,
                    "x0": x0, "y0": y0, "x1": x1, "y1": y1,
                    "largura": x1 - x0,
                    "altura": y1 - y0,
                    "texto": texto,
                })

    if not encontradas:
        print(f"  NÃO há caixa de texto nas coordenadas alvo "
              f"({ALVO_X0}, {ALVO_Y0}, {ALVO_X1}, {ALVO_Y1}) ± {TOLERANCIA}.")
        print("  Caixas na página 1 (para referência):")
        for b in blocos:
            x0, y0, x1, y1, texto, num, tipo = b
            if texto.strip():
                print(f"    ({x0:.1f}, {y0:.1f}, {x1:.1f}, {y1:.1f}) "
                      f"h={y1-y0:.1f} w={x1-x0:.1f} | {texto.strip()[:60]!r}")
    else:
        print(f"  SIM — {len(encontradas)} caixa(s) encontrada(s) nas coordenadas alvo "
              f"(±{TOLERANCIA}):")
        for c in encontradas:
            print("-" * 70)
            print(f"  Nome:      {c['nome']}")
            print(f"  Coordenadas: ({c['x0']:.1f}, {c['y0']:.1f}, {c['x1']:.1f}, {c['y1']:.1f})")
            print(f"  Largura:   {c['largura']:.2f}")
            print(f"  Altura:    {c['altura']:.2f}")
            print(f"  Conteúdo:  {c['texto']!r}")

    doc.close()
    print("=" * 70)
    print()


def main():
    pasta_script = os.path.dirname(os.path.abspath(__file__))
    arquivos_pdf = glob.glob(os.path.join(pasta_script, "*.pdf"))

    if not arquivos_pdf:
        print("Nenhum PDF encontrado na pasta do script.")
        return

    print(f"Verificando coordenadas ({ALVO_X0}, {ALVO_Y0}, {ALVO_X1}, {ALVO_Y1}) "
          f"na página {PAGINA_ALVO} de {len(arquivos_pdf)} PDF(s)...")
    print(f"Tolerância: ±{TOLERANCIA}\n")

    for caminho_pdf in arquivos_pdf:
        analisar_pdf(caminho_pdf)


if __name__ == "__main__":
    main()