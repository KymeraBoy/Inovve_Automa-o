import os
import shutil
import re
import csv

# Identifica a pasta onde o próprio script está salvo
pasta_principal = os.path.dirname(os.path.abspath(__file__))
extensoes_documentos = (".pdf", ".xlsx")


def gerar_relatorio_meses():
    meses = (
        "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
        "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro",
    )
    anos = sorted(
        nome for nome in os.listdir(pasta_principal)
        if re.fullmatch(r"\d{4}", nome)
        and os.path.isdir(os.path.join(pasta_principal, nome))
    )
    caminho_relatorio = os.path.join(
        pasta_principal, "relatorio_meses_documentos.csv"
    )

    with open(caminho_relatorio, "w", newline="", encoding="utf-8-sig") as arquivo_csv:
        escritor = csv.writer(arquivo_csv, delimiter=";")
        escritor.writerow(("Mês", *anos))

        for numero_mes, nome_mes in enumerate(meses, start=1):
            situacoes = []
            for ano in anos:
                pasta_mes = os.path.join(pasta_principal, ano, f"{ano}_{numero_mes:02d}")
                possui_documentos = False
                if os.path.isdir(pasta_mes):
                    with os.scandir(pasta_mes) as arquivos:
                        possui_documentos = any(
                            arquivo.is_file()
                            and not arquivo.name.startswith("~$")
                            and arquivo.name.lower().endswith(extensoes_documentos)
                            for arquivo in arquivos
                        )

                situacoes.append("SIM" if possui_documentos else "-")

            escritor.writerow((nome_mes, *situacoes))

    return caminho_relatorio


# Percorre todos os arquivos da pasta
for arquivo in os.listdir(pasta_principal):

    # Ignora arquivos temporários do Excel e processa PDFs e planilhas XLSX
    if not arquivo.startswith("~$") and arquivo.lower().endswith(extensoes_documentos):

        # Extrai o ano e o mês do nome do arquivo
        resultado = re.search(r'(\d{4}\_\d{2})', arquivo)

        if resultado:
            mes = resultado.group(1)
            ano = mes[:4]

            # Cria a estrutura de pastas ano/mês
            pasta_destino = os.path.join(pasta_principal, ano, mes)

            # Cria a pasta caso ainda não exista
            os.makedirs(pasta_destino, exist_ok=True)

            # Define origem e destino do arquivo
            origem = os.path.join(pasta_principal, arquivo)
            destino = os.path.join(pasta_destino, arquivo)

            # Move o documento para a subpasta
            shutil.move(origem, destino)

            print(f"Movido: {arquivo} -> {ano}\\{mes}")

caminho_relatorio = gerar_relatorio_meses()
print("\nOrganização concluída!")
print(f"Relatório de meses gerado: {caminho_relatorio}")