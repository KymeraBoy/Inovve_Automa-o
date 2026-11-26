import os
import sys
from datetime import datetime
import traceback

os.environ["PATH"] = (
    r"C:\Tesseract-OCR;"
    + os.environ["PATH"]
)

os.environ["TESSDATA_PREFIX"] = (
    r"C:\Tesseract-OCR\tessdata"
)

import ocrmypdf


# Ajuste para o local correto do Tesseract
os.environ["PATH"] += os.pathsep + r"C:\Tesseract-OCR"
os.environ["TESSDATA_PREFIX"] = r"C:\Tesseract-OCR\tessdata"


# -------------------------
# Log em arquivo .txt
# -------------------------

_pasta_log = None
_arquivo_log = None


def obter_pasta_script():
    """Retorna a pasta onde o script (ou o executável) está localizado."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def iniciar_log(pasta):
    """Cria o arquivo de log e o deixa pronto para escrita."""
    global _pasta_log, _arquivo_log
    _pasta_log = pasta
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    _arquivo_log = os.path.join(pasta, "log_ocr_%s.txt" % timestamp)
    with open(_arquivo_log, "w", encoding="utf-8") as f:
        f.write("LOG DE PROCESSAMENTO OCR\n")
        f.write("Iniciado em: %s\n" % datetime.now().strftime("%d/%m/%Y %H:%M:%S"))
        f.write("Pasta: %s\n" % pasta)
        f.write("=" * 60 + "\n\n")


def log(texto):
    """Escreve no console e no arquivo de log."""
    print(texto)
    if _arquivo_log:
        with open(_arquivo_log, "a", encoding="utf-8") as f:
            f.write(texto + "\n")


# -------------------------
# Menu de escolha do método
# -------------------------

def perguntar_metodo():
    """Pergunta ao usuário qual método de OCR deseja aplicar.

    Retorna um dicionário com os parâmetros extras para ocrmypdf.ocr().
    """
    print("")
    print("=" * 60)
    print("  ESCOLHA O MÉTODO DE OCR")
    print("=" * 60)
    print("")
    print("  [1] FORÇAR OCR (force_ocr)")
    print("      Rasteriza todas as páginas e refaz o OCR do zero.")
    print("      Use quando o OCR anterior tem baixa qualidade ou")
    print("      quando você quer garantir uma nova camada de texto.")
    print("      ATENÇÃO: descarta o texto original do PDF.")
    print("")
    print("  [2] PULAR PÁGINAS COM TEXTO (skip_text)")
    print("      Faz OCR apenas nas páginas que NÃO possuem texto.")
    print("      Preserva o texto original de PDFs digitais.")
    print("      Ideal quando só algumas páginas são digitalizações.")
    print("")
    print("  [3] REFAZER OCR (redo_ocr)")
    print("      Remove a camada de OCR invisível existente e refaz")
    print("      o OCR, preservando o texto visível na página.")
    print("      Ideal para PDFs que já tiveram OCR mas precisam")
    print("      de uma nova camada com melhor qualidade.")
    print("")
    print("=" * 60)

    while True:
        escolha = input("Digite 1, 2 ou 3 (ou 's' para sair): ").strip()

        if escolha.lower() == "s":
            return None

        if escolha == "1":
            return {
                "nome": "FORÇAR OCR (force_ocr)",
                "params": {"force_ocr": True}
            }

        if escolha == "2":
            return {
                "nome": "PULAR PÁGINAS COM TEXTO (skip_text)",
                "params": {"skip_text": True}
            }

        if escolha == "3":
            return {
                "nome": "REFAZER OCR (redo_ocr)",
                "params": {"redo_ocr": True}
            }

        print("Opção inválida. Digite 1, 2, 3 ou 's' para sair.")


# -------------------------
# Processamento
# -------------------------

def listar_pdfs(pasta):
    """Retorna a lista de PDFs na pasta, ignorando os já processados."""
    arquivos = []
    for nome in sorted(os.listdir(pasta)):
        caminho = os.path.join(pasta, nome)
        if not os.path.isfile(caminho):
            continue
        if not nome.lower().endswith(".pdf"):
            continue
        if nome.lower().endswith("_ocr.pdf"):
            continue
        arquivos.append(caminho)
    return arquivos


def executar_ocr(arquivo, metodo):
    """Executa o OCR em um único PDF. Retorna (sucesso, mensagem_erro)."""

    try:

        log("")
        log("=" * 60)
        log("Processando: " + os.path.basename(arquivo))
        log("=" * 60)

        if not os.path.exists(arquivo):
            msg = "Arquivo não encontrado"
            log("ERRO: " + msg)
            return False, msg

        pasta = os.path.dirname(arquivo)
        nome = os.path.splitext(os.path.basename(arquivo))[0]
        saida = os.path.join(pasta, nome + "_ocr.pdf")

        log("Arquivo de saída: " + saida)
        log("Método aplicado: " + metodo["nome"])
        log("Chamando OCRmyPDF... (idioma: português)")

        # Monta os argumentos fixos + os parâmetros do método escolhido
        kwargs = {
            "language": ["por"],
            "deskew": True,
            "rotate_pages": True,
        }
        kwargs.update(metodo["params"])

        ocrmypdf.ocr(arquivo, saida, **kwargs)

        log("OCR FINALIZADO COM SUCESSO")
        return True, None

    except Exception as erro:

        msg = str(erro)
        log("")
        log("========== ERRO ==========")
        log(msg)
        log("")
        log("Detalhes técnicos:")
        log(traceback.format_exc())
        return False, msg


def processar_todos():
    """Processa todos os PDFs da pasta do script."""

    pasta = obter_pasta_script()
    iniciar_log(pasta)

    log("Pasta de trabalho: " + pasta)
    log("")

    # Pergunta o método ANTES de listar os arquivos
    metodo = perguntar_metodo()

    if metodo is None:
        log("Operação cancelada pelo usuário.")
        print("")
        print("Operação cancelada.")
        return

    log("Método escolhido: " + metodo["nome"])
    log("")

    pdfs = listar_pdfs(pasta)

    if not pdfs:
        log("Nenhum PDF encontrado nesta pasta.")
        log("Encerrando.")
        return

    log("Total de PDFs encontrados: %d" % len(pdfs))
    log("")

    sucessos = 0
    falhas = []  # lista de (nome_arquivo, mensagem_erro)

    for arquivo in pdfs:
        ok, msg_erro = executar_ocr(arquivo, metodo)
        if ok:
            sucessos += 1
        else:
            falhas.append((os.path.basename(arquivo), msg_erro))

    # -------- Resumo final --------
    log("")
    log("=" * 60)
    log("PROCESSAMENTO CONCLUÍDO")
    log("Método:   " + metodo["nome"])
    log("Sucessos: %d" % sucessos)
    log("Falhas:   %d" % len(falhas))
    log("=" * 60)

    if falhas:
        log("")
        log("RESUMO DE ERROS POR ARQUIVO:")
        log("-" * 60)
        for nome_arq, msg in falhas:
            log("Arquivo: %s" % nome_arq)
            log("  Motivo: %s" % msg)
            log("-" * 60)

    log("")
    log("Log salvo em: " + _arquivo_log)


# -------------------------
# Execução direta
# -------------------------

if __name__ == "__main__":
    processar_todos()
    # Pausa no final para o usuário ver o resumo (útil em duplo-clique)
    try:
        input("\nPressione ENTER para fechar...")
    except EOFError:
        pass