import os
import glob
import pdfplumber

# --- CONFIGURAÇÕES ---
# Coordenada da caixa de texto (x0, top, x1, bottom)
COORDENADA = (136.6, 35.0, 237.5, 39.0)

# Linha do conteúdo da caixa que será exibida (1 = primeira linha)
LINHA_ALVO = 1


# Nome do arquivo de saída
ARQUIVO_SAIDA = "conteudo_caixa.txt"

# --- FUNÇÕES ---
def obter_pasta_script():
    try:
        return os.path.dirname(os.path.abspath(__file__))
    except NameError:
        return os.getcwd()

def listar_pdfs(pasta):
    arquivos = sorted(glob.glob(os.path.join(pasta, "*.pdf")))
    if not arquivos:
        arquivos = sorted(
            os.path.join(pasta, f)
            for f in os.listdir(pasta)
            if f.lower().endswith(".pdf")
        )
    return arquivos

def extrair_linha(page, bbox, linha_alvo):
    """Extrai apenas a linha desejada do texto contido na caixa."""
    try:
        cropped = page.crop(bbox)
        texto = cropped.extract_text()
        if not texto:
            return None
        linhas = [l.strip() for l in texto.split("\n") if l.strip()]
        if not linhas:
            return None
        if linha_alvo < 1 or linha_alvo > len(linhas):
            return f"[Linha {linha_alvo} não existe — total de linhas: {len(linhas)}]"
        return linhas[linha_alvo - 1]
    except Exception as e:
        return f"[Erro ao extrair: {e}]"

def main():
    pasta = obter_pasta_script()
    arquivos_pdf = listar_pdfs(pasta)

    if not arquivos_pdf:
        print("❌ Nenhum PDF encontrado na pasta do script.")
        return

    print(f"📁 Pasta: {pasta}")
    print(f"📄 PDFs encontrados: {len(arquivos_pdf)}")
    print(f"🎯 Linha alvo: {LINHA_ALVO}\n")

    resultados = []

    for caminho_pdf in arquivos_pdf:
        nome = os.path.basename(caminho_pdf)
        print(f"Processando: {nome}")
        try:
            with pdfplumber.open(caminho_pdf) as pdf:
                page = pdf.pages[0]
                linha = extrair_linha(page, COORDENADA, LINHA_ALVO)
                resultados.append((nome, linha if linha is not None else "[Caixa vazia]"))
        except Exception as e:
            resultados.append((nome, f"[Erro ao abrir PDF: {e}]"))

    # Salva o TXT
    caminho_saida = os.path.join(pasta, ARQUIVO_SAIDA)
    with open(caminho_saida, "w", encoding="utf-8") as f:
        for nome, linha in resultados:
            f.write(f"{nome}: {linha}\n")

    print(f"\n✅ Saída gerada: {caminho_saida}")

if __name__ == "__main__":
    main()