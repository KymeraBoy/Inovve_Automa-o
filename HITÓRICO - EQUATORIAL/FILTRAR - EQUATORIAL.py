import fitz  # PyMuPDF
import os

# --- Configuração ---
PASTA_SCRIPT = os.path.dirname(os.path.abspath(__file__))

# Coordenada única a ser verificada (x0, y0, x1, y1)
COORDENADA_ALVO = (136.6, 35.0, 237.5, 39.0)

def caixa_tem_conteudo(pagina, bbox):
    """Retorna True se a área especificada contiver texto não vazio."""
    try:
        # get_text com clip retorna apenas o texto dentro do retângulo
        texto = pagina.get_text("text", clip=fitz.Rect(bbox))
        return bool(texto and texto.strip())
    except Exception as e:
        print(f"    [Aviso] Erro ao ler caixa {bbox}: {e}")
        return False

def processar_pdfs():
    arquivos_pdf = [
        f for f in os.listdir(PASTA_SCRIPT)
        if f.lower().endswith(".pdf") and not f.lower().endswith("_filtrado.pdf")
    ]

    if not arquivos_pdf:
        print("Nenhum arquivo PDF encontrado no diretório atual.")
        return

    for nome_arquivo in arquivos_pdf:
        print(f"Processando: {nome_arquivo} ...")

        try:
            caminho_arquivo = os.path.join(PASTA_SCRIPT, nome_arquivo)
            doc = fitz.open(caminho_arquivo)
            paginas_para_remover = []

            for num_pagina in range(len(doc)):
                pagina = doc[num_pagina]

                if caixa_tem_conteudo(pagina, COORDENADA_ALVO):
                    paginas_para_remover.append(num_pagina)
                    print(f"  -> Página {num_pagina + 1} marcada para remoção (caixa com conteúdo)")

            if paginas_para_remover:
                # Remove de trás para frente para preservar os índices
                for idx in sorted(paginas_para_remover, reverse=True):
                    doc.delete_page(idx)

                nome_saida = f"{os.path.splitext(nome_arquivo)[0]}_filtrado.pdf"
                caminho_saida = os.path.join(PASTA_SCRIPT, nome_saida)
                doc.save(caminho_saida)
                print(f"  -> Salvo como: {nome_saida} (removidas {len(paginas_para_remover)} páginas)")
            else:
                print(f"  -> Nenhuma página com a caixa preenchida, ignorando.")

            doc.close()

        except Exception as e:
            print(f"  -> Erro ao processar {nome_arquivo}: {e}")

if __name__ == "__main__":
    processar_pdfs()