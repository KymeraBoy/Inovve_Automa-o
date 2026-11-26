import re
import sys
from datetime import datetime
from pathlib import Path
import pdfplumber
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

try:
    from tqdm import tqdm
    TEM_TQDM = True
except ImportError:
    TEM_TQDM = False


def exibir_progresso_simples(atual, total, nome_arquivo=""):
    """Barra de progresso nativa no terminal caso a biblioteca tqdm não esteja instalada."""
    largura = 35
    proporcao = atual / total if total > 0 else 1
    preenchido = int(largura * proporcao)
    barra = "█" * preenchido + "░" * (largura - preenchido)
    percentual = proporcao * 100
    nome_curto = (nome_arquivo[:28] + "...") if len(nome_arquivo) > 31 else nome_arquivo.ljust(31)
    sys.stdout.write(f"\rProcessando: |{barra}| {percentual:6.2f}% ({atual}/{total}) - {nome_curto}")
    sys.stdout.flush()
    if atual == total:
        print()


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


def converter_consumo_float(valor_str):
    """Converte string numérica no padrão brasileiro (ex: '1.773,00') para float."""
    if not valor_str or "NÃO" in valor_str:
        return None
    try:
        limpo = valor_str.replace(".", "").replace(",", ".")
        return float(limpo)
    except ValueError:
        return None


def chave_ordenacao_mes(mes_str):
    """Retorna um objeto datetime para ordenar corretamente strings 'MM/AAAA'."""
    try:
        return datetime.strptime(mes_str.strip(), "%m/%Y")
    except ValueError:
        return datetime.max


def extrair_dados_pagina(page):
    """
    Extrai as unidades consumidoras de baixa tensão de uma página,
    suportando tanto o modelo antigo (Instalação) quanto o novo (Unidade Consumidora).
    """
    words = page.extract_words(keep_blank_chars=False, use_text_flow=False)
    if not words:
        return [], 0

    linhas = agrupar_palavras_por_linha(words)

    # Captura a referência global da fatura (caso exista no topo da página)
    referencia_global = "NÃO ENCONTRADA"
    for linha in linhas[:10]:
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

    ancoras_tensao.sort(key=lambda w: w["top"])
    unidades_bt = []

    for idx, ancora in enumerate(ancoras_tensao):
        y_tensao = ancora["top"]
        x_tensao = ancora["x0"]

        y_inicio = (ancoras_tensao[idx - 1]["top"] + 70) if idx > 0 else 0
        y_fim = (ancoras_tensao[idx + 1]["top"] - 40) if idx + 1 < total_ucs_pagina else page.height

        # 1. Identificar o valor da Tensão
        tensao_valor = ""
        for w in words:
            if 2 <= (w["top"] - y_tensao) <= 18 and abs(w["x0"] - x_tensao) <= 25:
                tensao_valor = w["text"].strip()
                break

        if not eh_baixa_tensao(tensao_valor):
            continue

        # 2. Filtrar linhas pertencentes ao bloco desta UC
        linhas_bloco = [l for l in linhas if y_inicio <= l["top"] <= y_fim]

        identificador_uc = "NÃO ENCONTRADO"
        referencia = referencia_global
        consumo_faturado = "NÃO ENCONTRADO"

        for linha in linhas_bloco:
            txt = linha["texto"]

            # Busca ID: Instalação (modelo antigo) ou Unidade Consumidora (modelo novo)
            m_inst = re.search(r"Instala[çc][ãa]o:\s*(\d+)", txt, re.IGNORECASE)
            if m_inst:
                identificador_uc = m_inst.group(1)
            else:
                m_uc = re.search(r"UNIDADE\s+CONSUMIDORA:\s*([\d.\-]+)", txt, re.IGNORECASE)
                if m_uc:
                    identificador_uc = m_uc.group(1)

            # Busca Mês de Referência específico do bloco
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
            "identificador": identificador_uc,
            "referencia": referencia,
            "consumo_faturado": consumo_faturado,
            "consumo_num": converter_consumo_float(consumo_faturado),
            "tensao": tensao_valor,
        })

    return unidades_bt, total_ucs_pagina


def gerar_planilha_excel(registros_extraidos, caminho_xlsx):
    """
    Gera a planilha cruzando UC/Instalação (linhas) x Mês de Referência (colunas)
    com os valores de consumo faturado na interseção.
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Consumo_Faturado"

    ucs_unicas = sorted({
        r["identificador"]
        for r in registros_extraidos
        if r["identificador"] != "NÃO ENCONTRADO"
    })

    meses_unicos = sorted(
        {
            r["referencia"]
            for r in registros_extraidos
            if r["referencia"] != "NÃO ENCONTRADA"
        },
        key=chave_ordenacao_mes,
    )

    matriz_consumo = {}
    for r in registros_extraidos:
        uc = r["identificador"]
        mes = r["referencia"]
        val = r["consumo_num"]
        if uc in ucs_unicas and mes in meses_unicos and val is not None:
            matriz_consumo[(uc, mes)] = matriz_consumo.get((uc, mes), 0.0) + val

    fonte_cabecalho = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    fill_cabecalho = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    fill_zebra = PatternFill(start_color="F2F6FA", end_color="F2F6FA", fill_type="solid")
    borda_fina = Side(border_style="thin", color="D9D9D9")
    borda_celula = Border(left=borda_fina, right=borda_fina, top=borda_fina, bottom=borda_fina)

    celula_canto = ws.cell(row=1, column=1, value="UC / Instalação")
    celula_canto.font = fonte_cabecalho
    celula_canto.fill = fill_cabecalho
    celula_canto.alignment = Alignment(horizontal="center", vertical="center")
    celula_canto.border = borda_celula

    for col_idx, mes in enumerate(meses_unicos, start=2):
        cell = ws.cell(row=1, column=col_idx, value=mes)
        cell.font = fonte_cabecalho
        cell.fill = fill_cabecalho
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = borda_celula

    for row_idx, uc in enumerate(ucs_unicas, start=2):
        cell_uc = ws.cell(row=row_idx, column=1, value=uc)
        cell_uc.font = Font(name="Calibri", size=11, bold=True)
        cell_uc.alignment = Alignment(horizontal="left", vertical="center")
        cell_uc.border = borda_celula
        if row_idx % 2 == 1:
            cell_uc.fill = fill_zebra

        for col_idx, mes in enumerate(meses_unicos, start=2):
            valor = matriz_consumo.get((uc, mes))
            cell_val = ws.cell(row=row_idx, column=col_idx, value=valor)
            cell_val.font = Font(name="Calibri", size=11)
            cell_val.alignment = Alignment(horizontal="right", vertical="center")
            cell_val.border = borda_celula
            if valor is not None:
                cell_val.number_format = "#,##0.00"
            if row_idx % 2 == 1:
                cell_val.fill = fill_zebra

    ws.freeze_panes = "B2"
    ws.column_dimensions["A"].width = 24
    for col_idx in range(2, len(meses_unicos) + 2):
        col_letter = get_column_letter(col_idx)
        ws.column_dimensions[col_letter].width = 16

    wb.save(caminho_xlsx)


def processar_pasta_pdfs():
    pasta_atual = Path(__file__).resolve().parent
    arquivos_pdf = sorted(pasta_atual.glob("*.pdf"))
    total_pdfs = len(arquivos_pdf)

    if total_pdfs == 0:
        print("Nenhum arquivo PDF encontrado na pasta.")
        return

    arquivo_txt = pasta_atual / "resultado_extracao_faturas.txt"
    arquivo_xlsx = pasta_atual / "resumo_consumo_faturas.xlsx"

    registros_extraidos = []
    pdfs_sem_informacao = []
    pdfs_uma_uc = []

    print(f"Iniciando processamento de {total_pdfs} arquivo(s) PDF...\n")

    # Configura o iterador com tqdm se disponível, ou usa a barra nativa
    iterador_pdfs = (
        tqdm(arquivos_pdf, desc="Extraindo faturas", unit="pdf")
        if TEM_TQDM
        else arquivos_pdf
    )

    for idx, pdf_path in enumerate(iterador_pdfs, start=1):
        if TEM_TQDM:
            iterador_pdfs.set_postfix_str(pdf_path.name[:30])
        else:
            exibir_progresso_simples(idx - 1, total_pdfs, pdf_path.name)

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

    if not TEM_TQDM:
        exibir_progresso_simples(total_pdfs, total_pdfs, "Concluído!")

    # 1. Gravação do relatório final em TXT
    with open(arquivo_txt, "w", encoding="utf-8") as f:
        f.write("====================================================================\n")
        f.write("RELATÓRIO DE EXTRAÇÃO DE FATURAS (BAIXA TENSÃO)\n")
        f.write("====================================================================\n\n")

        f.write(f"Total de PDFs analisados na pasta: {total_pdfs}\n")
        f.write(f"Total de Unidades Consumidoras (Baixa Tensão) extraídas: {len(registros_extraidos)}\n\n")

        f.write("--------------------------------------------------------------------\n")
        f.write("1. DADOS EXTRAÍDOS (INSTALAÇÃO / CÓD. UC | REFERÊNCIA | CONSUMO)\n")
        f.write("--------------------------------------------------------------------\n")
        if registros_extraidos:
            for item in registros_extraidos:
                f.write(
                    f"Arquivo: {item['arquivo']} (Pág. {item['pagina']}) | "
                    f"Identificador (Inst./UC): {item['identificador']} | "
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

    # 2. Gravação da planilha consolidada em XLSX
    gerar_planilha_excel(registros_extraidos, arquivo_xlsx)

    print("\nProcessamento concluído!")
    print(f"- Relatório TXT: {arquivo_txt}")
    print(f"- Planilha XLSX: {arquivo_xlsx}")


if __name__ == "__main__":
    processar_pasta_pdfs()