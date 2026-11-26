import fitz  # PyMuPDF
import os
import glob
from functools import partial
import re

# =====================================================================
# FUNÇÃO PRINCIPAL DE EXTRAÇÃO
# =====================================================================
def obter_conteudo_caixa(pagina_pdf, coordenada, tolerancia):
    """
    Retorna o conteúdo da caixa de texto cujo retângulo está dentro da
    tolerância da coordenada informada.
    Se mais de uma caixa casar, retorna a de menor erro total.
    """
    alvo_x0, alvo_y0, alvo_x1, alvo_y1 = coordenada
    melhor_texto = None
    melhor_erro = None

    for b in pagina_pdf.get_text("blocks"):
        x0, y0, x1, y1, texto, num, tipo = b
        texto = texto.strip()
        if not texto:
            continue

        erros = (
            abs(x0 - alvo_x0),
            abs(y0 - alvo_y0),
            abs(x1 - alvo_x1),
            abs(y1 - alvo_y1),
        )

        if all(e <= tolerancia for e in erros):
            erro_total = sum(erros)
            if melhor_erro is None or erro_total < melhor_erro:
                melhor_erro = erro_total
                melhor_texto = texto

    return melhor_texto


# =====================================================================
# FUNÇÕES DE TRATAMENTO
# =====================================================================
# Mapeamento de mês por extenso (pt-BR) para número
MESES_PT = {
    "janeiro": 1,
    "fevereiro": 2,
    "março": 3,
    "marco": 3,      # variação sem acento
    "abril": 4,
    "maio": 5,
    "junho": 6,
    "julho": 7,
    "agosto": 8,
    "setembro": 9,
    "outubro": 10,
    "novembro": 11,
    "dezembro": 12,
}

def obter_linhas_uteis(conteudo_bruto):
    if not conteudo_bruto:
        return []
    return [linha.strip() for linha in conteudo_bruto.splitlines() if linha.strip()]


def tratar_municipio(conteudo_bruto, indice_linha=0, corte_antes_parentese=3):
    linhas = obter_linhas_uteis(conteudo_bruto)
    if indice_linha >= len(linhas):
        return None

    texto = linhas[indice_linha]
    posicao_parentese = texto.find("(")
    if posicao_parentese >= 0:
        texto = texto[:max(0, posicao_parentese - corte_antes_parentese)]

    return " ".join(texto.split()).strip() or None




def tratar_mes_referencia(conteudo_bruto, indice_linha=2):
    linhas = obter_linhas_uteis(conteudo_bruto)
    if indice_linha >= len(linhas):
        print(
            f"  [tratar_mes_referencia] Linha {indice_linha + 1} ausente: "
            f"{linhas!r}"
        )
        return None

    linha = linhas[indice_linha]

    # Aceita prefixos como "Referência: ", "Ref.: ", "Mês: ", ou nenhum prefixo.
    # Captura (mês)/(ano) onde mês pode ser numérico (1-12 ou 01-12) ou nome por extenso.
    match = re.search(
        r'([A-Za-zÀ-ÿ]+|\d{1,2})\s*/\s*(\d{4})',
        linha
    )
    if not match:
        print(f"  [tratar_mes_referencia] Linha sem padrão mês/ano: {linha!r}")
        return None

    mes_texto, ano_texto = match.groups()
    mes_texto = mes_texto.strip().lower()
    ano_texto = ano_texto.strip()

    if not (ano_texto.isdigit() and len(ano_texto) == 4):
        print(f"  [tratar_mes_referencia] Ano inválido: {ano_texto!r}")
        return None

    # Aceita mês numérico (01..12, ou 1..12) além do nome por extenso
    if mes_texto.isdigit():
        mes_num = int(mes_texto)
        if not (1 <= mes_num <= 12):
            print(f"  [tratar_mes_referencia] Mês numérico fora do intervalo: {mes_texto!r}")
            return None
    else:
        mes_num = MESES_PT.get(mes_texto)
        if mes_num is None:
            print(f"  [tratar_mes_referencia] Mês não reconhecido: {mes_texto!r}")
            return None

    return f"{ano_texto}.{mes_num:02d}"


def tratar_linha(conteudo_bruto, indice_linha=0):
    linhas = obter_linhas_uteis(conteudo_bruto)
    if indice_linha >= len(linhas):
        print(f"  [tratar_linha] Linha {indice_linha + 1} ausente: {linhas!r}")
        return None

    return " ".join(linhas[indice_linha].split()) or None

# =====================================================================
# CONFIGURAÇÃO DOS 7 LAYOUTS
# =====================================================================
def criar_campo_layout(coordenada, tratamento, pagina=1, tolerancia=20.0):
    return {
        "pagina": pagina,
        "coordenada": coordenada,
        "tolerancia": tolerancia,
        "tratamento": tratamento,
    }


# Para configurar um layout, informe as coordenadas de cada campo e, se
# necessário, troque sua função de tratamento. Coordenadas None são ignoradas.
LAYOUTS = [
    {
        "nome": "Layout 1",
        "informacoes": {
            "info_1": criar_campo_layout(
                (48.5, 197.4, 108.4, 202.9),
                partial(tratar_municipio, indice_linha=0, corte_antes_parentese=1),tolerancia=40.0,
            ),
            "info_2": criar_campo_layout(
                (62.8, 248.9, 270.2, 258.8),
                partial(tratar_mes_referencia, indice_linha=2),tolerancia=40.0,
            ),
            "info_3": criar_campo_layout(
                (236.6, 188.8, 504.3, 198.0),
                partial(tratar_linha, indice_linha=0),tolerancia=40.0,                
            ),
        },
    },
    {
        "nome": "ENERGISA 2.1",
        "informacoes": {
            "info_1": criar_campo_layout((37.1, 38.7, 191.4, 60.1),
                partial(tratar_municipio, indice_linha=3, corte_antes_parentese=1),
                tolerancia=15.0,
            ),
            "info_2": criar_campo_layout(
                (51.6, 146.2, 507.4, 163.6),
                partial(tratar_mes_referencia, indice_linha=0),
                tolerancia=10.0,
            ),
            "info_3": criar_campo_layout(
                (51.6, 146.2, 507.4, 163.6),
                partial(tratar_linha, indice_linha=3),
                tolerancia=10.0,
            ),
        },

    },
    {
        "nome": "ENERGISA 2.2",
        "informacoes": {
            "info_1": criar_campo_layout((200.3, 31.7, 289.6, 38.2),
                partial(tratar_municipio, indice_linha=0, corte_antes_parentese=4),
                tolerancia=15.0,
            ),
            "info_2": criar_campo_layout(
                (51.6, 146.2, 507.4, 163.6),
                partial(tratar_mes_referencia, indice_linha=0),
                tolerancia=10.0,
            ),
            "info_3": criar_campo_layout(
                (51.6, 146.2, 507.4, 163.6),
                partial(tratar_linha, indice_linha=3),
                tolerancia=10.0,
            ),
        },

    },
    {
        "nome": "ENERGISA 3.1",
        "informacoes": {
            "info_1": criar_campo_layout((59.2, 195.3, 98.8, 207.1),
                partial(tratar_municipio, indice_linha=1, corte_antes_parentese=1), tolerancia=40.0),                
            "info_2": criar_campo_layout((65.6, 297.4, 208.2, 307.3),
                partial(tratar_mes_referencia, indice_linha=0), tolerancia=40),
            "info_3": criar_campo_layout((362.6, 180.3, 415.1, 192.4), 
                partial(tratar_linha, indice_linha=0)),
        },
    },
    
    {
        "nome": "Layout 4",
        "informacoes": {
            "info_1": criar_campo_layout(None, tratar_municipio),
            "info_2": criar_campo_layout(None, tratar_mes_referencia),
            "info_3": criar_campo_layout(None, tratar_linha),
        },
    },
    {
        "nome": "Layout 5",
        "informacoes": {
            "info_1": criar_campo_layout(None, tratar_municipio),
            "info_2": criar_campo_layout(None, tratar_mes_referencia),
            "info_3": criar_campo_layout(None, tratar_linha),
        },
    },
    {
        "nome": "Layout 6",
        "informacoes": {
            "info_1": criar_campo_layout(None, tratar_municipio),
            "info_2": criar_campo_layout(None, tratar_mes_referencia),
            "info_3": criar_campo_layout(None, tratar_linha),
        },
    },
    {
        "nome": "NEOENERGIA",
        "informacoes": {
            "info_1": criar_campo_layout((17.5, 72.6, 147.9, 129.5),
            partial(tratar_municipio, indice_linha=1, corte_antes_parentese=0), tolerancia=40.0),                
            "info_2": criar_campo_layout((25.8, 130.7, 545.7, 157.0),
                partial(tratar_mes_referencia, indice_linha=2), tolerancia=40),
            "info_3": criar_campo_layout((227.5, 80.8, 276.6, 99.4),
                partial(tratar_linha, indice_linha=1)),
        },
    },
    {
        "nome": "EQUATORIAL",
        "informacoes": {
            "info_1": criar_campo_layout((28.4, 78.7, 746.7, 104.1),
            partial(tratar_municipio, indice_linha=7, corte_antes_parentese=0), tolerancia=40.0),                
            "info_2": criar_campo_layout((28.4, 78.7, 746.7, 104.1),
                partial(tratar_mes_referencia, indice_linha=10), tolerancia=40),
            "info_3": criar_campo_layout((28.4, 124.1, 621.7, 141.0),
                partial(tratar_linha, indice_linha=6), tolerancia=40),
        },
    },
        {
        "nome": "CEEE",
        "informacoes": {
            "info_1": criar_campo_layout((24.1, 91.2, 263.1, 121.5),
                                        #  (24.1, 91.2, 202.1, 121.5),
                                        #  (25.5, 769.0, 479.2, 780.8),


            partial(tratar_municipio, indice_linha=0, corte_antes_parentese=0), tolerancia=40.0),                
            "info_2": criar_campo_layout(#(25.5, 778.9, 479.2, 790.7),
                                         (48.0, 174.2, 88.0, 185.2),
                partial(tratar_mes_referencia, indice_linha=0), tolerancia=40),
            "info_3": criar_campo_layout((210.7, 140.2, 288.1, 151.2),
                partial(tratar_linha, indice_linha=0), tolerancia=40),
        },
    },
]

#


def extrair_informacoes_layout(doc, layout):
    informacoes = {}

    for nome_info, config in layout["informacoes"].items():
        coordenada = config["coordenada"]
        pagina = config["pagina"]

        if coordenada is None or pagina < 1 or pagina > len(doc):
            informacoes[nome_info] = None
            continue

        conteudo_bruto = obter_conteudo_caixa(
            doc[pagina - 1], coordenada, config["tolerancia"]
        )
        if conteudo_bruto:
            print(
                f"  [{layout['nome']} - {nome_info}, página {pagina}] "
                "Conteúdo bruto encontrado:"
            )
            print(conteudo_bruto)

        tratamento = config["tratamento"]
        informacoes[nome_info] = (
            tratamento(conteudo_bruto) if conteudo_bruto else None
        )

    return informacoes


def identificar_layout(doc):
    melhor_resultado = None

    for layout in LAYOUTS:
        informacoes = extrair_informacoes_layout(doc, layout)
        quantidade = sum(
            1
            for valor in informacoes.values()
            if valor is not None and str(valor).strip()
        )

        if quantidade >= 2 and (
            melhor_resultado is None or quantidade > melhor_resultado[0]
        ):
            melhor_resultado = (quantidade, layout, informacoes)

    if melhor_resultado is None:
        return None

    return melhor_resultado[1], melhor_resultado[2], melhor_resultado[0]

# =====================================================================
# MONTAGEM DO NOME E RENOMEAÇÃO
# =====================================================================
def montar_nome(parte1, parte2, parte3):
    """
    Junta as três partes tratadas em um nome de arquivo seguro.
    Partes None viram string vazia. Separador: '_'.
    """
    partes = [p for p in (parte1, parte2, parte3) if p]
    nome = " - ".join(str(p) for p in partes)

    invalidos = '<>:"/\\|?*'
    for ch in invalidos:
        nome = nome.replace(ch, "_")
    nome = nome.replace("\n", "_").replace("\r", "_").strip(" ._")

    return nome


def renomear_pdfs():
    pasta_script = os.path.dirname(os.path.abspath(__file__))
    arquivos_pdf = glob.glob(os.path.join(pasta_script, "*.pdf"))

    if not arquivos_pdf:
        print("Nenhum PDF encontrado na pasta do script.")
        return

    print(f"Renomeando {len(arquivos_pdf)} PDF(s)...\n")

    nomes_usados = set()

    total_arquivos = len(arquivos_pdf)

    for indice, caminho_pdf in enumerate(arquivos_pdf, start=1):
        nome_original = os.path.basename(caminho_pdf)
        concluidos = indice - 1
        preenchimento = concluidos * 30 // total_arquivos
        barra = "#" * preenchimento + "-" * (30 - preenchimento)
        print(
            f"[{barra}] {concluidos}/{total_arquivos} concluídos "
            f"- processando {nome_original}"
        )
        print(f"Processando: {nome_original}")

        try:
            doc = fitz.open(caminho_pdf)
        except Exception as e:
            print(f"  ERRO ao abrir {caminho_pdf}: {e}")
            continue

        try:
            resultado_layout = identificar_layout(doc)
        finally:
            doc.close()

        if resultado_layout is None:
            print("  -> Nenhum layout encontrou pelo menos 2 informações. Pulando.")
            continue

        layout, informacoes, quantidade = resultado_layout
        print(
            f"  -> Layout identificado: {layout['nome']} "
            f"({quantidade}/3 informações)"
        )

        parte1 = informacoes.get("info_1")
        parte2 = informacoes.get("info_2")
        parte3 = informacoes.get("info_3")
        
        nome_base = montar_nome(parte1, parte2, parte3)

        if not nome_base:
            print("  -> Não foi possível montar o nome (informações ausentes). Pulando.")
            continue

        novo_nome = nome_base + ".pdf"
        novo_caminho = os.path.join(pasta_script, novo_nome)

        if novo_caminho == caminho_pdf:
            print(f"  -> Já está com o nome desejado: {novo_nome}")
            continue

        if novo_nome in nomes_usados or os.path.exists(novo_caminho):
            sufixo = 2
            while True:
                novo_nome = f"{nome_base}_{sufixo}.pdf"
                novo_caminho = os.path.join(pasta_script, novo_nome)
                if novo_nome not in nomes_usados and not os.path.exists(novo_caminho):
                    break
                sufixo += 1
            print(f"  -> Colisão detectada; usando sufixo: {novo_nome}")

        try:
            os.rename(caminho_pdf, novo_caminho)
            nomes_usados.add(novo_nome)
            print(f"  -> Renomeado para: {novo_nome}")
        except Exception as e:
            print(f"  -> ERRO ao renomear: {e}")

    print(f"\n[{'#' * 30}] {total_arquivos}/{total_arquivos} concluídos")
    print("Concluído.")


if __name__ == "__main__":
    renomear_pdfs()