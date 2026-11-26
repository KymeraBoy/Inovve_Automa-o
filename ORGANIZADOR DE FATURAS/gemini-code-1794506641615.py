import re
from pathlib import Path
import pdfplumber


def agrupar_palavras_por_linha(words, tolerancia_y=3.0):
    """Agrupa palavras extraídas do PDF em linhas horizontais com base na coordenada Y."""
    linhas = []
    for w in sorted(words, key=lambda item: (item["top"], item["x0"])):
        colocada = False
        for linha in linhas:
            if abs(linha["top"] - w["top"]) <= tolerancia_y:
                linha["words"].append(w)
                colocada = True
                break
        if not colocada:
            linhas.append({"top": w["top"], "words": [w]})

    for linha in linhas:
        linha["words"].sort(key=lambda item: item["x0"])
        linha["texto"] = " ".join(item["text"] for item in linha["words"])
    return linhas


def eh_baixa_tensao(tensao_str):
    """Verifica se a tensão pertence ao Grupo B (Baixa Tensão) e ignora A4/Grupo A."""
    t = tensao_str.strip().upper()
    if t.startswith("A"):  # Exclui A4, A3, etc.
        return False
    return t.startswith("B") or t in {"BT", "BAIXA"}


def extrair_dados_pagina(page):
    """
    Extrai as unidades consumidoras de baixa tensão de uma página,
    usando a palavra 'Tensão' como âncora espacial e buscando referências globais se necessário.
    """
    words = page.extract_words(keep_blank_chars=False, use_text_flow=False)
    if not words:
        return [], 0

    linhas = agrupar_palavras_por_linha(words)

    # Captura a referência global da fatura (caso exista no topo da página)
    referencia_global = "NÃO ENCONTRADA"
    for linha in linhas[:10]:  # Olha apenas nas primeiras linhas do topo
        m_ref = re.search(r"Refer[êe]ncia:\s*(\d{2}/\d{4})", linha["texto"], re.IGNORECASE)
        if m_ref:
            referencia_global = m_ref.group(1)
            break

    # Localiza todas as ocorrências da palavra 'Tensão' na página
    ancoras_tensao = [
        w for w in words if re.fullmatch(r"Tens[ãa]o:?", w["text"], re.IGNORECASE)
    ]
    total_ucs_pagina = len(ancoras_tensao)

    if total_ucs_pagina == 0:
        return [], 0

    # Ordena as âncoras de cima para baixo
    ancoras_tensao.sort(key=lambda w: w["top"])

    unidades_bt = []

    for idx, ancora in enumerate(ancoras_tensao):
        y_tensao = ancora["top"]
        x_tensao = ancora["x0"]

        # Define a janela vertical (Y) correspondente a esta Unidade Consumidora
        y_inicio = (ancoras_tensao[idx - 1]["top"] + 70) if idx > 0 else 0
        y_fim = (ancoras_tensao[idx + 1]["top"] - 40) if idx + 1 < total_ucs_pagina else page.height

        # 1. Identificar o valor da Tensão (logo abaixo do cabeçalho 'Tensão')
        tensao_valor = ""
        for w in words:
            if 2 <= (w["top"] - y_tensao) <= 18 and abs(w["x0"] - x_tensao) <= 25:
                tensao_valor = w["text"].strip()
                break

        # Filtra: ignora unidades A4 / Grupo A (mantém apenas Baixa Tensão)
        if not eh_baixa_tensao(tensao_valor):
            continue

        # 2. Filtrar linhas pertencentes ao bloco desta UC
        linhas_bloco = [l for l in linhas if y_inicio <= l["top"] <= y_fim]

        instalacao = "NÃO ENCONTRADA"
        referencia = referencia_global
        consumo_faturado = "NÃO ENCONTRADO"

        for linha in linhas_bloco:
            txt = linha["texto"]

            # Busca Instalação (ex: Instalação: 0007649010 ou 2000169274)
            m_inst = re.search(r"Instala[çc][ãa]o:\s*(\d+)", txt, re.IGNORECASE)
            if m_inst:
                instalacao = m_inst.group(1)

            # Busca Mês de Referência específico do bloco (se houver)
            m_ref = re.search(r"Refer[êe]ncia:\s*(\d{2}/\d{4})", txt, re.IGNORECASE)
            if m_ref:
                referencia = m_ref.group(1)

            # Busca Consumo Faturado na tabela "Valores Faturados"
            if re.search(r"\bConsumo\b", txt, re.IGNORECASE) and "Classe" not in txt:
                palavras_consumo = [
                    w for w in linha["words"] if re.fullmatch(r"Consumo", w["text"], re.IGNORECASE)
                ]
                if palavras_consumo:
                    x_cons = palavras_consumo[0]["x0"]
                    numeros_direita = [
                        w["text"]
                        for w in linha["words"]
                        if w["x0"] > x_cons and re.fullmatch(r"[\d.,]+", w["text"])
                    ]
                    if numeros_direita:
                        consumo_faturado = numeros_direita[0]

        unidades_bt.append({
            "instalacao": instalacao,
            "referencia": referencia,
            "consumo_faturado": consumo_faturado,
            "tensao": tensao_valor,
        })

    return unidades_bt, total_ucs_pagina


def processar_pasta_pdfs():
    pasta_atual = Path(__file__).resolve().parent
    arquivos_pdf = sorted(pasta_atual.glob("*.pdf"))
    arquivo_saida = pasta_atual / "resultado_extracao_faturas.txt"

    registros_extraidos = []
    pdfs_sem_informacao = []
    pdfs_uma_uc = []

    for pdf_path in arquivos_pdf:
        total_ucs_pdf = 0
        ucs_bt_pdf = []

        try:
            with pdfplumber.open(pdf_path) as pdf:
                for num_pag, page in enumerate(pdf.pages, start=1):
                    ucs_bt, qtd_tensao_pag = extrair_dados_pagina(page)
                    total_ucs_pdf += qtd_tensao_pag
                    for uc in ucs_bt:
                        uc["arquivo"] = pdf_path.name
                        uc["pagina"] = num_pag
                        ucs_bt_pdf.append(uc)
        except Exception as e:
            pdfs_sem_informacao.append(f"{pdf_path.name} (Erro ao ler: {e})")
            continue

        if total_ucs_pdf == 0 or len(ucs_bt_pdf) == 0:
            pdfs_sem_informacao.append(pdf_path.name)
        elif total_ucs_pdf == 1:
            pdfs_uma_uc.append(pdf_path.name)

        registros_extraidos.extend(ucs_bt_pdf)

    # Gravação do relatório final em TXT
    with open(arquivo_saida, "w", encoding="utf-8") as f:
        f.write("====================================================================\n")
        f.write("RELATÓRIO DE EXTRAÇÃO DE FATURAS (BAIXA TENSÃO)\n")
        f.write("====================================================================\n\n")

        f.write(f"Total de PDFs analisados na pasta: {len(arquivos_pdf)}\n")
        f.write(f"Total de Unidades Consumidoras (Baixa Tensão) extraídas: {len(registros_extraidos)}\n\n")

        f.write("--------------------------------------------------------------------\n")
        f.write("1. DADOS EXTRAÍDOS (INSTALAÇÃO | REFERÊNCIA | CONSUMO FATURADO)\n")
        f.write("--------------------------------------------------------------------\n")
        if registros_extraidos:
            for item in registros_extraidos:
                f.write(
                    f"Arquivo: {item['arquivo']} (Pág. {item['pagina']}) | "
                    f"Instalação: {item['instalacao']} | "
                    f"Mês Ref.: {item['referencia']} | "
                    f"Consumo Faturado: {item['consumo_faturado']} kWh "
                    f"(Tensão: {item['tensao']})\n"
                )
        else:
            f.write("Nenhuma unidade de baixa tensão encontrada nos arquivos.\n")

        f.write("\n--------------------------------------------------------------------\n")
        f.write("2. PDFs COM APENAS UMA UNIDADE CONSUMIDORA (1 ocorrência de 'Tensão')\n")
        f.write("--------------------------------------------------------------------\n")
        if pdfs_uma_uc:
            for nome in pdfs_uma_uc:
                f.write(f"- {nome}\n")
        else:
            f.write("Nenhum PDF com apenas uma unidade consumidora.\n")

        f.write("\n--------------------------------------------------------------------\n")
        f.write("3. PDFs SEM NENHUMA INFORMAÇÃO EXTRAÍDA\n")
        f.write("--------------------------------------------------------------------\n")
        if pdfs_sem_informacao:
            for nome in pdfs_sem_informacao:
                f.write(f"- {nome}\n")
        else:
            f.write("Todos os PDFs tiveram informações extraídas com sucesso.\n")

    print(f"Processamento concluído! Arquivo gerado em: {arquivo_saida}")


if __name__ == "__main__":
    processar_pasta_pdfs()