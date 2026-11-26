import fitz  # PyMuPDF
import pandas as pd
import os
import glob

def extrair_conteudo_pdf(caminho_pdf):
    """
    Extrai blocos de texto e desenhos do PDF.
    Retorna (lista_de_blocos, lista_de_desenhos, resumo).
    """
    blocos_dados = []
    desenhos_dados = []
    resumo = {
        "PDF": os.path.basename(caminho_pdf),
        "Páginas": 0,
        "Widgets": 0,
        "Anotações": 0,
        "Imagens": 0,
        "Desenhos": 0,
        "Blocos de texto": 0,
        "Chars de texto": 0,
    }

    try:
        doc = fitz.open(caminho_pdf)
    except Exception as e:
        print(f"  ERRO ao abrir {caminho_pdf}: {e}")
        return [], [], resumo

    resumo["Páginas"] = len(doc)

    for num_pagina, pagina in enumerate(doc):
        # --- Contadores do diagnóstico ---
        widgets = list(pagina.widgets())
        annots = list(pagina.annots())
        imagens = pagina.get_images(full=True)
        desenhos = pagina.get_drawings()
        texto_pagina = pagina.get_text("text")

        resumo["Widgets"] += len(widgets)
        resumo["Anotações"] += len(annots)
        resumo["Imagens"] += len(imagens)
        resumo["Desenhos"] += len(desenhos)
        resumo["Chars de texto"] += len(texto_pagina)

        # --- Blocos de texto ---
        blocos = pagina.get_text("blocks")
        # blocks: (x0, y0, x1, y1, texto, num_bloco, tipo_bloco)
        for b in blocos:
            x0, y0, x1, y1, texto, num, tipo = b
            texto = texto.strip()
            if not texto:
                continue

            bloco_idx = len(blocos_dados) + 1
            blocos_dados.append({
                "Nome da Caixa": f"Caixa_P{num_pagina+1}_{bloco_idx:03d}",
                "Conteúdo": texto,
                "Página": num_pagina + 1,
                "Coordenadas": f"({x0:.1f}, {y0:.1f}, {x1:.1f}, {y1:.1f})",
                "Largura": round(x1 - x0, 1),
                "Altura": round(y1 - y0, 1),
                "Tipo do Bloco": "Texto" if tipo == 0 else f"Tipo {tipo}",
            })

        resumo["Blocos de texto"] += sum(1 for b in blocos if b[4].strip())

        # --- Desenhos / retângulos (informação complementar) ---
        for i, d in enumerate(desenhos):
            r = d["rect"]
            fill = d.get("fill")
            color = d.get("color")
            tipo_d = d.get("type", "")

            # Classifica o desenho para o relatório
            if r.height < 1.0 or r.width < 1.0:
                classificacao = "Linha/Borda"
            elif fill == (1.0, 1.0, 1.0):
                classificacao = "Máscara branca (whiteout)"
            else:
                classificacao = "Retângulo/Forma"

            desenhos_dados.append({
                "PDF": os.path.basename(caminho_pdf),
                "Página": num_pagina + 1,
                "Desenho #": i + 1,
                "Classificação": classificacao,
                "Coordenadas": f"({r.x0:.1f}, {r.y0:.1f}, {r.x1:.1f}, {r.y1:.1f})",
                "Largura": round(r.width, 1),
                "Altura": round(r.height, 1),
                "Fill": str(fill) if fill else "",
                "Cor": str(color) if color else "",
                "Tipo draw": tipo_d,
            })

    doc.close()
    return blocos_dados, desenhos_dados, resumo


def main():
    pasta_script = os.path.dirname(os.path.abspath(__file__))
    print(f"Pasta do script: {pasta_script}")

    arquivos_pdf = glob.glob(os.path.join(pasta_script, "*.pdf"))
    if not arquivos_pdf:
        print("Nenhum PDF encontrado na pasta do script.")
        return

    print(f"Encontrados {len(arquivos_pdf)} PDF(s). Processando...\n")

    nome_arquivo_saida = os.path.join(pasta_script, "analise_conteudo_pdfs.xlsx")

    resumos = []
    todos_desenhos = []

    with pd.ExcelWriter(nome_arquivo_saida, engine='openpyxl') as writer:
        # Aba de resumo virá primeiro (mas escrevemos depois para ordenar)
        for caminho_pdf in arquivos_pdf:
            nome_pdf = os.path.basename(caminho_pdf)
            print(f"Processando: {nome_pdf}...")

            blocos, desenhos, resumo = extrair_conteudo_pdf(caminho_pdf)
            resumos.append(resumo)
            todos_desenhos.extend(desenhos)

            if blocos:
                df = pd.DataFrame(blocos)
                colunas = ["Nome da Caixa", "Conteúdo", "Página",
                           "Coordenadas", "Largura", "Altura", "Tipo do Bloco"]
                df = df.reindex(columns=colunas)

                nome_aba = nome_pdf[:31].replace('.', '_').replace('[', '').replace(']', '')
                df.to_excel(writer, sheet_name=nome_aba, index=False)
                print(f"  -> Aba '{nome_aba}': {len(blocos)} blocos de texto, "
                      f"{len(desenhos)} desenhos.")
            else:
                print(f"  -> Nenhum bloco de texto encontrado em {nome_pdf}.")

        # Aba de desenhos consolidados (todas as páginas, todos os PDFs)
        if todos_desenhos:
            df_des = pd.DataFrame(todos_desenhos)
            df_des.to_excel(writer, sheet_name="Resumo_Desenhos", index=False)
            print(f"  -> Aba 'Resumo_Desenhos': {len(todos_desenhos)} desenhos.")

        # Aba de resumo geral
        df_res = pd.DataFrame(resumos)
        colunas_res = ["PDF", "Páginas", "Widgets", "Anotações",
                       "Imagens", "Desenhos", "Blocos de texto", "Chars de texto"]
        df_res = df_res.reindex(columns=colunas_res)
        df_res.to_excel(writer, sheet_name="Resumo_Geral", index=False)
        print(f"  -> Aba 'Resumo_Geral' criada.")

    print(f"\nProcessamento concluído! Planilha salva em: {nome_arquivo_saida}")


if __name__ == "__main__":
    main()