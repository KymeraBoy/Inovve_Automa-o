import fitz  # PyMuPDF
import os

# --- Configuração ---
PASTA_SCRIPT = os.path.dirname(os.path.abspath(__file__))
PASTA_FILTRADOS = os.path.join(PASTA_SCRIPT, "FILTRADOS")
TEXTO_ALVO = "INFORMAÇÕES IMPORTANTES"
# Coordenadas fornecidas (x0, y0, x1, y1)
COORDENADAS_ALVO = [
    (319.7, 17.3, 395.6, 24.2),
    (471.4, 17.3, 547.3, 24.2)
]
# Tolerância de erro para comparação de coordenadas (evitar problemas de precisão decimal)
TOLERANCIA = 2.0 

def coordenada_corresponde(rect_pagina, rect_alvo):
    """Verificar se as coordenadas do texto extraído correspondem à posição alvo"""
    return (abs(rect_pagina.x0 - rect_alvo[0]) < TOLERANCIA and
            abs(rect_pagina.y0 - rect_alvo[1]) < TOLERANCIA and
            abs(rect_pagina.x1 - rect_alvo[2]) < TOLERANCIA and
            abs(rect_pagina.y1 - rect_alvo[3]) < TOLERANCIA)

def processar_pdfs():
    # Obter todos os PDFs da pasta em que este script está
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

            # Percorrer cada página
            for num_pagina in range(len(doc)):
                pagina = doc[num_pagina]
                
                # Obter todos os blocos de texto da página
                # "dict" permite obter informações detalhadas de coordenadas
                blocos = pagina.get_text("dict")["blocks"]
                
                pagina_deve_ser_removida = False
                
                for bloco in blocos:
                    if bloco['type'] != 0:  # 0 indica bloco de texto
                        continue
                    
                    for linha in bloco["lines"]:
                        for span in linha["spans"]:
                            texto_extraido = span["text"].strip()
                            bbox = span["bbox"]  # Tupla (x0, y0, x1, y1)
                            
                            # 1. Primeiro verificar se o texto corresponde
                            if TEXTO_ALVO not in texto_extraido:
                                continue
                            
                            # 2. Verificar se as coordenadas correspondem a qualquer um dos alvos
                            for alvo in COORDENADAS_ALVO:
                                if coordenada_corresponde(fitz.Rect(bbox), alvo):
                                    pagina_deve_ser_removida = True
                                    break
                            if pagina_deve_ser_removida:
                                break
                        if pagina_deve_ser_removida:
                            break
                    if pagina_deve_ser_removida:
                        break
                
                if pagina_deve_ser_removida:
                    paginas_para_remover.append(num_pagina)
                    print(f"  -> Página {num_pagina + 1} marcada para remoção")

            # Se houver páginas para remover, gerar novo arquivo
            if paginas_para_remover:
                # Remover de trás para frente para não afetar os índices
                for idx in sorted(paginas_para_remover, reverse=True):
                    doc.delete_page(idx)
                
                nome_saida = f"{os.path.splitext(nome_arquivo)[0]}_filtrado.pdf"
                os.makedirs(PASTA_FILTRADOS, exist_ok=True)
                caminho_saida = os.path.join(PASTA_FILTRADOS, nome_saida)
                doc.save(caminho_saida)
                print(f"  -> Salvo como: {nome_saida} (removidas {len(paginas_para_remover)} páginas)")
            else:
                print(f"  -> Nenhuma página correspondente encontrada, ignorando.")

            doc.close()

        except Exception as e:
            print(f"  -> Erro ao processar {nome_arquivo}: {e}")

if __name__ == "__main__":
    processar_pdfs()