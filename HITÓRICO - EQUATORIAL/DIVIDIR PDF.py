import fitz  # PyMuPDF
import os
import sys

# --- Diretório base: pasta onde o script está salvo ---
if getattr(sys, 'frozen', False):
    DIRETORIO_BASE = os.path.dirname(sys.executable)
else:
    DIRETORIO_BASE = os.path.dirname(os.path.abspath(__file__))

def dividir_pdfs():
    print(f"[INFO] Procurando PDFs em: {DIRETORIO_BASE}")

    todos_arquivos = os.listdir(DIRETORIO_BASE)
    arquivos_pdf = [f for f in todos_arquivos if f.lower().endswith('.pdf')]

    if not arquivos_pdf:
        print("[AVISO] Nenhum PDF encontrado nessa pasta.")
        print("[DEBUG] Arquivos vistos:", todos_arquivos)
        return

    # Subpasta de saída para não misturar com os originais
    pasta_saida = os.path.join(DIRETORIO_BASE, "paginas_separadas")
    os.makedirs(pasta_saida, exist_ok=True)

    print(f"[INFO] {len(arquivos_pdf)} PDF(s) encontrado(s).")
    print(f"[INFO] Saída em: {pasta_saida}\n")

    for nome_arquivo in arquivos_pdf:
        caminho_entrada = os.path.join(DIRETORIO_BASE, nome_arquivo)
        nome_base = os.path.splitext(nome_arquivo)[0]
        print(f"Processando: {nome_arquivo}")

        try:
            doc_origem = fitz.open(caminho_entrada)
            total_paginas = len(doc_origem)

            # Define quantos dígitos usar no nome (ex.: 3 -> 001, 002...)
            largura = len(str(total_paginas))

            for num_pagina in range(total_paginas):
                # Cria um novo documento e copia apenas essa página
                novo_doc = fitz.open()
                novo_doc.insert_pdf(doc_origem, from_page=num_pagina, to_page=num_pagina)

                nome_saida = f"{nome_base}_pag_{num_pagina + 1:0{largura}d}.pdf"
                caminho_saida = os.path.join(pasta_saida, nome_saida)

                # Evita sobrescrever se já existir
                if os.path.exists(caminho_saida):
                    base, ext = os.path.splitext(nome_saida)
                    contador = 1
                    while os.path.exists(caminho_saida):
                        caminho_saida = os.path.join(pasta_saida, f"{base}_{contador}{ext}")
                        contador += 1

                novo_doc.save(caminho_saida)
                novo_doc.close()

            doc_origem.close()
            print(f"  -> {total_paginas} página(s) extraída(s)")

        except Exception as e:
            print(f"  -> Erro: {e}")

    print("\n[INFO] Concluído.")

if __name__ == "__main__":
    dividir_pdfs()
    input("\nPressione Enter para sair...")