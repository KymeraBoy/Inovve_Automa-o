import CONFIG
import pandas as pd
import sys
from pathlib            import Path
from PySide6.QtWidgets  import QApplication
from Janela_principal   import JanelaPrincipal


# Carregando as abas da planilha de dados dos municípios
ABA_MUNICIPIOS      = pd.read_excel(CONFIG.PLANILHA_DADOS_DOS_MUNICIPIOS, sheet_name="MUNICÍPIOS")
ABA_CONCESSIONARIAS = pd.read_excel(CONFIG.PLANILHA_DADOS_DOS_MUNICIPIOS, sheet_name="CONCESSIONÁRIAS")
ABA_EMPRESAS        = pd.read_excel(CONFIG.PLANILHA_DADOS_DOS_MUNICIPIOS, sheet_name="EMPRESAS")


def listar_arquivos(pasta):
    return [arquivo.stem for arquivo in Path(pasta).iterdir() if arquivo.is_file() and arquivo.suffix.lower() == ".tex"]

LISTA_REC = listar_arquivos(CONFIG.PASTA_REC)
LISTA_REQ = listar_arquivos(CONFIG.PASTA_REQ)
LISTA_OFI = listar_arquivos(CONFIG.PASTA_OFI)

TESES = ["RECLAMAÇÃO", "REQUERIMENTO", "OFÍCIO"]

serie_Municipios        = ABA_MUNICIPIOS["NOME DO MUNICÍPIO"]
serie_Concessionarias   = ABA_MUNICIPIOS["NOME DA CONCESSIONÁRIA"]
serie_Empresas          = ABA_MUNICIPIOS["EMPRESA"]
serie_UCs               = ABA_MUNICIPIOS["IP ESTIMADA"]

app = QApplication(sys.argv)

janela = JanelaPrincipal(
    serie_Municipios,
    serie_Empresas,
    serie_Concessionarias,
    serie_UCs,
    TESES,
    LISTA_REC,
    LISTA_REQ,
    LISTA_OFI,
    ABA_MUNICIPIOS,
    ABA_CONCESSIONARIAS,
    ABA_EMPRESAS
)
janela.show()

sys.exit(app.exec())