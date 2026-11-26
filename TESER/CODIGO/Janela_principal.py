from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QComboBox,
    QLabel,
    QGridLayout,
    QLineEdit,
    QSpinBox,
    QPushButton,
    QMessageBox,
    QCheckBox,
    QGroupBox,
    QFileDialog,
    QTableWidget,
    QTableWidgetItem,
    QAbstractItemView,
)
import CONFIG
from datetime   import date, datetime
from pathlib    import Path
from decimal    import Decimal, InvalidOperation
import json
import traceback
from PySide6.QtCore import QLocale, QUrl
from PySide6.QtGui import QDesktopServices, QDoubleValidator
import re
import shutil
import subprocess
import pandas as pd

class ContadorCodigo(QSpinBox):
    def textFromValue(self, value):
        return f"{value:03d}"

    def valueFromText(self, texto):
        return int(texto or "0")

class JanelaPrincipal(QMainWindow):
    VERSAO_FILA = 1
    TIPOS_LAMPADAS = (
        ("FLUORESCENTE",                    "FL"),
        ("FLUORESCENTE COMPACTA",           "PL"),
        ("HALÓGENA",                        "HL"),
        ("INCANDESCENTE",                   "IN"),
        ("INDUÇÃO",                         "ID"),
        ("LÂMPADA DE LED",                  "LD"),
        ("MISTA",                           "MS"),
        ("MULTIVAPOR METÁLICO",             "MM"),
        ("VAPOR DE MERCÚRIO",               "VM"),
        ("VAPOR DE SÓDIO",                  "VS"),
        ("VAPOR DE SÓDIO DE ALTA PRESSÃO",  "VP"),
        ("VAPOR METÁLICO",                  "ME"),
    )
    TIPOS_LAMPADAS_VAPOR = {
        "MM": "vapor metálico",
        "VM": "vapor de mercúrio",
        "VS": "vapor de sódio",
        "VP": "vapor de sódio",
        "ME": "vapor metálico",
    }
    MESES = ("janeiro", "fevereiro", "março", "abril", "maio", "junho","julho", "agosto", "setembro", "outubro", "novembro", "dezembro",)

    def __init__(
            self,
            serie_municipios,
            serie_empresas,
            serie_concessionarias,
            serie_ucs,
            teses,
            lista_rec,
            lista_req,
            lista_ofi,
            dados_municipios,
            dados_concessionarias,
            dados_empresas
        ):
        super().__init__()

        self.serie_empresas         = serie_empresas
        self.serie_municipios       = serie_municipios
        self.serie_concessionarias  = serie_concessionarias
        self.serie_ucs              = serie_ucs
        self.dados_municipios       = dados_municipios
        self.dados_concessionarias  = dados_concessionarias
        self.dados_empresas         = dados_empresas

        self.setWindowTitle("TESER")
        self.resize(1280, 820)

        self.box_municipios         = QComboBox()
        self.box_tese_tipo          = QComboBox()
        self.box_ano                = QComboBox()
        self.box_tese_subtipo       = QComboBox()
        self.label_empresa          = QLabel()
        self.label_concessionaria   = QLabel()
        self.box_uc                 = QLineEdit()
        self.contador_codigo        = ContadorCodigo()
        self.botao_gerar            = QPushButton("GERAR")
        self.checkbox_omitir_legitimidade = QCheckBox("Omitir legitimidade")
        self.fila_documentos        = []
        self.status_fila            = []
        self.caminhos_log_fila      = []
        self.grupo_perda_reatores   = QGroupBox("Informações — Perda nos Reatores")
        self.grupo_perda_reatores.hide()
        self.grupo_enquadramento_aes = QGroupBox("Informações — Enquadramento AES")
        self.grupo_enquadramento_aes.hide()
        self.grupo_enquadramento_ip = QGroupBox("Informações — Enquadramento IP")
        self.grupo_enquadramento_ip.hide()
        self.grupo_fila = QGroupBox("Fila de geração")
        layout_fila = QGridLayout(self.grupo_fila)
        self.tabela_fila = QTableWidget(0, 6)
        self.tabela_fila.setHorizontalHeaderLabels(
            ["Município", "Tipo", "Tese", "Nº/Ano", "Status", "Arquivo de log"]
        )
        self.tabela_fila.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.tabela_fila.setSelectionMode(
            QAbstractItemView.SelectionMode.ExtendedSelection
        )
        self.tabela_fila.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self.tabela_fila.setMinimumHeight(140)
        self.tabela_fila.horizontalHeader().setStretchLastSection(True)
        layout_fila.addWidget(self.tabela_fila, 0, 0, 1, 6)
        self.botao_adicionar_fila = QPushButton("Adicionar à fila")
        self.botao_remover_fila = QPushButton("Remover selecionado")
        self.botao_salvar_fila = QPushButton("Salvar fila")
        self.botao_carregar_fila = QPushButton("Carregar fila")
        self.botao_gerar_fila = QPushButton("Gerar fila")
        self.botao_abrir_log = QPushButton("Abrir log selecionado")
        botoes_fila = (
            self.botao_adicionar_fila,
            self.botao_remover_fila,
            self.botao_salvar_fila,
            self.botao_carregar_fila,
            self.botao_gerar_fila,
            self.botao_abrir_log,
        )
        for coluna, botao in enumerate(botoes_fila):
            layout_fila.addWidget(botao, 1, coluna)
        self.botao_adicionar_fila.clicked.connect(self.adicionar_a_fila)
        self.botao_remover_fila.clicked.connect(self.remover_da_fila)
        self.botao_salvar_fila.clicked.connect(self.salvar_fila)
        self.botao_carregar_fila.clicked.connect(self.carregar_fila)
        self.botao_gerar_fila.clicked.connect(self.gerar_fila)
        self.botao_abrir_log.clicked.connect(self.abrir_log_selecionado)
        self.checkboxes_lampadas    = {}
        self.caminho_tabela_vapor   = ""
        self.caminho_tabela_fluorescente = ""
        self.caminho_print_aes      = ""
        self.caminho_print_ip       = ""
        self.contador_codigo.setRange(1, 2147483647)
        self.contador_codigo.setValue(1)
        ano_atual = datetime.now().year
        self.box_ano.addItems([str(ano_atual - deslocamento) for deslocamento in range(3)])
        self.botao_gerar.clicked.connect(self.gerar_documento)
        self.listas_teses = [lista_rec, lista_req, lista_ofi]

        # Carrega os itens da série no QComboBox
        for item in serie_municipios:
            self.box_municipios.addItem(str(item))
        # Carrega os itens da série no QComboBox
        for item in teses:
            self.box_tese_tipo.addItem(str(item))

        self.box_tese_subtipo.addItems(self.listas_teses[0])
        self.box_municipios.currentTextChanged.connect(self.atualizar_Empresa)
        self.box_tese_tipo.currentIndexChanged.connect(self.atualizar_Teses)
        self.box_tese_subtipo.currentTextChanged.connect(self.atualizar_configuracao_tese)

        self._criar_campos_perda_reatores(ano_atual)
        self._criar_campos_enquadramento_aes()
        self._criar_campos_enquadramento_ip()


        # Organização da janela
        central     = QWidget()
        layout      = QGridLayout()
        cabecalhos  = ["Município", "Empresa", "Concessionária", "UC", "Tipo de tese", "Nº", "Ano", "Tese"]
        componentes = [
            self.box_municipios,
            self.label_empresa,
            self.label_concessionaria,
            self.box_uc,
            self.box_tese_tipo,
            self.contador_codigo,
            self.box_ano,
            self.box_tese_subtipo,
        ]
        layout.addWidget(self.botao_gerar, 0, 0, 1, len(cabecalhos) - 1)
        layout.addWidget(self.checkbox_omitir_legitimidade, 0, len(cabecalhos) - 1)
        for coluna, (cabecalho, componente) in enumerate(zip(cabecalhos, componentes)):
            layout.addWidget(QLabel(cabecalho), 1, coluna)
            layout.addWidget(componente, 2, coluna)
        layout.addWidget(self.grupo_perda_reatores, 3, 0, 1, len(cabecalhos))
        layout.addWidget(self.grupo_enquadramento_aes, 4, 0, 1, len(cabecalhos))
        layout.addWidget(self.grupo_enquadramento_ip, 5, 0, 1, len(cabecalhos))
        layout.addWidget(self.grupo_fila, 6, 0, 1, len(cabecalhos))

        central.setLayout(layout)
        self.setCentralWidget(central)
        self.atualizar_Empresa(self.box_municipios.currentText())
        self.atualizar_configuracao_tese(self.box_tese_subtipo.currentText())


    def _criar_campos_perda_reatores(self, ano_atual):
        layout = QGridLayout(self.grupo_perda_reatores)
        layout_lampadas = QGridLayout()

        for indice, (nome, codigo) in enumerate(self.TIPOS_LAMPADAS):
            checkbox = QCheckBox(f"{nome}: {codigo}")
            checkbox.toggled.connect(
                lambda _marcado: self._atualizar_botoes_tabelas()
            )
            self.checkboxes_lampadas[codigo] = checkbox
            layout_lampadas.addWidget(checkbox, indice // 4, indice % 4)

        layout.addWidget(QLabel("Tipos de lâmpadas:"), 0, 0)
        layout.addLayout(layout_lampadas, 1, 0, 1, 4)

        self.box_mes_qip = QComboBox()
        self.box_mes_qip.addItem("Selecione o mês", "")
        for mes in self.MESES:
            self.box_mes_qip.addItem(mes, mes)
        self.box_ano_qip = QComboBox()
        self.box_ano_qip.addItem("Selecione o ano", "")
        for ano in range(ano_atual, 1989, -1):
            self.box_ano_qip.addItem(str(ano), str(ano))
        layout.addWidget(QLabel("Data do QIP:"), 2, 0)
        layout.addWidget(self.box_mes_qip, 2, 1)
        layout.addWidget(self.box_ano_qip, 2, 2)

        self.campo_faturamento_mes = QLineEdit()
        self.campo_faturamento_mes.setPlaceholderText("Ex.: 1234,56 kWh")
        validador = QDoubleValidator(0.0, 1e15, 6, self.campo_faturamento_mes)
        validador.setLocale(QLocale(QLocale.Language.Portuguese, QLocale.Country.Brazil))
        self.campo_faturamento_mes.setValidator(validador)
        layout.addWidget(QLabel("Faturamento mensal (kWh):"), 2, 3)
        layout.addWidget(self.campo_faturamento_mes, 2, 4)

        self.botao_tabela_vapor = QPushButton("Selecionar tabela de vapor")
        self.label_tabela_vapor = QLabel("Nenhuma imagem selecionada")
        self.label_tabela_vapor.setWordWrap(True)
        self.botao_tabela_vapor.clicked.connect(
            lambda: self._selecionar_imagem_tabela("vapor")
        )
        layout.addWidget(self.botao_tabela_vapor, 3, 0)
        layout.addWidget(self.label_tabela_vapor, 3, 1, 1, 4)

        self.botao_tabela_fluorescente = QPushButton(
            "Selecionar tabela fluorescente"
        )
        self.label_tabela_fluorescente = QLabel("Nenhuma imagem selecionada")
        self.label_tabela_fluorescente.setWordWrap(True)
        self.botao_tabela_fluorescente.clicked.connect(
            lambda: self._selecionar_imagem_tabela("fluorescente")
        )
        layout.addWidget(self.botao_tabela_fluorescente, 4, 0)
        layout.addWidget(self.label_tabela_fluorescente, 4, 1, 1, 4)
        self._atualizar_botoes_tabelas()


    def _criar_campos_enquadramento_aes(self):
        layout = QGridLayout(self.grupo_enquadramento_aes)

        self.campo_destinatario_aes = QLineEdit()
        self.campo_destinatario_aes.setPlaceholderText("Informe o destinatário")
        self.campo_comunidade_aes = QLineEdit()
        self.campo_comunidade_aes.setPlaceholderText("Informe a comunidade")

        layout.addWidget(QLabel("Destinatário:"), 0, 0)
        layout.addWidget(self.campo_destinatario_aes, 0, 1)
        layout.addWidget(QLabel("Comunidade:"), 0, 2)
        layout.addWidget(self.campo_comunidade_aes, 0, 3)

        self.botao_print_aes = QPushButton("Selecionar print da fatura")
        self.label_print_aes = QLabel("Nenhuma imagem selecionada")
        self.label_print_aes.setWordWrap(True)
        self.botao_print_aes.clicked.connect(self._selecionar_print_aes)
        layout.addWidget(self.botao_print_aes, 1, 0)
        layout.addWidget(self.label_print_aes, 1, 1, 1, 3)


    def _criar_campos_enquadramento_ip(self):
        layout = QGridLayout(self.grupo_enquadramento_ip)

        self.campo_bem_publico_ip = QLineEdit()
        self.campo_bem_publico_ip.setPlaceholderText("Informe o bem público")
        self.campo_destinatario_ip = QLineEdit()
        self.campo_destinatario_ip.setPlaceholderText("Informe o destinatário")

        layout.addWidget(QLabel("Bem público:"), 0, 0)
        layout.addWidget(self.campo_bem_publico_ip, 0, 1)
        layout.addWidget(QLabel("Destinatário:"), 0, 2)
        layout.addWidget(self.campo_destinatario_ip, 0, 3)

        self.botao_print_ip = QPushButton("Selecionar print da fatura")
        self.label_print_ip = QLabel("Nenhuma imagem selecionada")
        self.label_print_ip.setWordWrap(True)
        self.botao_print_ip.clicked.connect(self._selecionar_print_ip)
        layout.addWidget(self.botao_print_ip, 1, 0)
        layout.addWidget(self.label_print_ip, 1, 1, 1, 3)


    def atualizar_configuracao_tese(self, subtipo):
        self.grupo_perda_reatores.setVisible(
            self._tese_perda_reatores_selecionada(subtipo)
        )
        self.grupo_enquadramento_aes.setVisible(
            self._tese_enquadramento_aes_selecionada(subtipo)
        )
        self.grupo_enquadramento_ip.setVisible(
            self._tese_enquadramento_ip_selecionada(subtipo)
        )


    @staticmethod
    def _tese_perda_reatores_selecionada(subtipo):
        chave_tese = re.sub(r"[\s_]+", " ", str(subtipo).strip()).casefold()
        return chave_tese == "perda nos reatores"


    @staticmethod
    def _tese_enquadramento_aes_selecionada(subtipo):
        chave_tese = re.sub(r"[\s_]+", " ", str(subtipo).strip()).casefold()
        return chave_tese == "enquadramento aes"


    @staticmethod
    def _tese_enquadramento_ip_selecionada(subtipo):
        chave_tese = re.sub(r"[\s_]+", " ", str(subtipo).strip()).casefold()
        return chave_tese in {
            "enquadramento ip",
            "enquandramento ip",
            "equandramento ip",
        }


    def _lampadas_selecionadas(self):
        return [
            (nome, codigo)
            for nome, codigo in self.TIPOS_LAMPADAS
            if self.checkboxes_lampadas[codigo].isChecked()
        ]


    def _atualizar_botoes_tabelas(self):
        selecionados = {codigo for _, codigo in self._lampadas_selecionadas()}
        usa_vapor = bool(selecionados.intersection(self.TIPOS_LAMPADAS_VAPOR))
        usa_fluorescente = bool(selecionados.intersection({"FL", "PL"}))
        self.botao_tabela_vapor.setEnabled(usa_vapor)
        self.botao_tabela_fluorescente.setEnabled(usa_fluorescente)


    def _selecionar_imagem_tabela(self, tipo):
        caminho, _ = QFileDialog.getOpenFileName(
            self,
            "Selecionar imagem da tabela",
            "",
            "Imagens (*.png *.jpg *.jpeg *.bmp *.pdf);;Todos os arquivos (*)",
        )
        if not caminho:
            return

        if tipo == "vapor":
            self.caminho_tabela_vapor = caminho
            self.label_tabela_vapor.setText(Path(caminho).name)
            self.label_tabela_vapor.setToolTip(caminho)
        else:
            self.caminho_tabela_fluorescente = caminho
            self.label_tabela_fluorescente.setText(Path(caminho).name)
            self.label_tabela_fluorescente.setToolTip(caminho)

    def _selecionar_print_aes(self):
        caminho, _ = QFileDialog.getOpenFileName(
            self,
            "Selecionar print da fatura",
            "",
            "Imagens (*.png *.jpg *.jpeg *.bmp *.pdf);;Todos os arquivos (*)",
        )
        if not caminho:
            return

        self.caminho_print_aes = caminho
        self.label_print_aes.setText(Path(caminho).name)
        self.label_print_aes.setToolTip(caminho)

    def _selecionar_print_ip(self):
        caminho, _ = QFileDialog.getOpenFileName(
            self,
            "Selecionar print da fatura",
            "",
            "Imagens (*.png *.jpg *.jpeg *.bmp *.pdf);;Todos os arquivos (*)",
        )
        if not caminho:
            return

        self.caminho_print_ip = caminho
        self.label_print_ip.setText(Path(caminho).name)
        self.label_print_ip.setToolTip(caminho)


    @staticmethod
    def _formatar_decimal(valor):
        if not isinstance(valor, Decimal):
            valor = Decimal(str(valor))
        texto = format(valor, ",f")
        if "." in texto:
            texto = texto.rstrip("0").rstrip(".")
        return texto.replace(",", "_").replace(".", ",").replace("_", ".")


    def _obter_informacoes_perda_reatores(self):
        lampadas = self._lampadas_selecionadas()
        if not lampadas:
            raise ValueError("Selecione ao menos um tipo de lâmpada.")

        codigos = {codigo for _, codigo in lampadas}
        tem_vapor = bool(codigos.intersection(self.TIPOS_LAMPADAS_VAPOR))
        tem_fluorescente = bool(codigos.intersection({"FL", "PL"}))
        vapor = list(dict.fromkeys(
            self.TIPOS_LAMPADAS_VAPOR[codigo]
            for _, codigo in lampadas
            if codigo in self.TIPOS_LAMPADAS_VAPOR
        ))
        lampadas_texto = ", ".join(
            f"{nome.lower()} ({codigo})" for nome, codigo in lampadas
        )

        mes = self.box_mes_qip.currentData()
        ano = self.box_ano_qip.currentData()
        if not mes or not ano:
            raise ValueError("Informe o mês e o ano do QIP.")

        texto_faturamento = self.campo_faturamento_mes.text().strip()
        if not texto_faturamento:
            raise ValueError("Informe o faturamento mensal em kWh.")
        texto_decimal = texto_faturamento.replace("\u00a0", "").replace(" ", "")
        if "," in texto_decimal:
            texto_decimal = texto_decimal.replace(".", "").replace(",", ".")
        try:
            faturamento_mes = Decimal(texto_decimal)
        except InvalidOperation as erro:
            raise ValueError("O faturamento mensal informado não é válido.") from erro
        if not faturamento_mes.is_finite() or faturamento_mes < 0:
            raise ValueError("O faturamento mensal deve ser um número não negativo.")

        faturamento_dez_anos    = faturamento_mes * 120
        faturamento_dobro       = faturamento_dez_anos * 2

        informacoes = {
            "<<TIPOS DE LÂMPADAS>>"         : lampadas_texto,
            "<<TIPOS DE VAPOR>>"            : ", ".join(vapor),
            "<<DATA_QIP>>"                  : f"{mes} de {ano}",
            "<<FATURAMENTO_MÊS>>"           : self._formatar_decimal(faturamento_mes),
            "<<FATURAMENTO_10ANOS>>"        : self._formatar_decimal(faturamento_dez_anos),
            "<<FATURAMENTO_10ANOS_DOBRO>>"  : self._formatar_decimal(faturamento_dobro),
            "<<TABELA VAPOR>>"              : "",
            "<<TABELA FLUORESCENTE>>"       : "",
        }
        if tem_vapor:
            informacoes["<<TABELA VAPOR>>"]         = self._comando_incluir_imagem(
                self.caminho_tabela_vapor,          "tabela de vapor",
            )
        if tem_fluorescente:
            informacoes["<<TABELA FLUORESCENTE>>"]  = self._comando_incluir_imagem(
                self.caminho_tabela_fluorescente,   "tabela fluorescente",
            )
        return informacoes


    @staticmethod
    def _comando_incluir_imagem(caminho, descricao):
        if not caminho:
            raise ValueError(f"Selecione a imagem da {descricao}.")

        arquivo = Path(caminho)
        if not arquivo.is_file():
            raise FileNotFoundError(f"A imagem selecionada não existe: {arquivo}")

        caminho_latex = arquivo.resolve().as_posix()

        if "}" in caminho_latex:
            raise ValueError(
                f"O caminho da imagem da {descricao} não pode conter '}}'."
            )

        return (
            r"{\centering" "\n"
            r"\includegraphics[width=\textwidth]{\detokenize{"
            f"{caminho_latex}"
            r"}}\par" "\n"
            r"}"
        )



    def atualizar_Teses(self, indice):
        if 0 <= indice < len(self.listas_teses):
            self.box_tese_subtipo.clear()
            self.box_tese_subtipo.addItems(self.listas_teses[indice])
            self.atualizar_configuracao_tese(self.box_tese_subtipo.currentText())


    def atualizar_Empresa(self, texto):
        indices = self.serie_municipios[self.serie_municipios == texto].index
        if len(indices) == 0:
            return
        indice = indices[0]
        empresa         = self.serie_empresas[indice]
        concessionaria  = self.serie_concessionarias[indice]
        self.label_empresa.setText(empresa)
        self.label_concessionaria.setText(concessionaria)
        unidade_consumidora = self.serie_ucs[indice]
        self.box_uc.setText(
            "" if pd.isna(unidade_consumidora) else str(unidade_consumidora)
        )


    def obter_informacoes_documento(self):
        indices = self.serie_municipios[
            self.serie_municipios == self.box_municipios.currentText()
        ].index
        if len(indices) == 0:
            return {}

        indice = indices[0]
        dados_municipio = self.dados_municipios.loc[indice]
        concessionaria = self._valor(
            dados_municipio,
            "NOME DA CONCESSIONÁRIA",
        )
        linhas_concessionaria = self.dados_concessionarias[
            self.dados_concessionarias["NOME DA CONCESSIONÁRIA"] == concessionaria
        ]
        dados_concessionaria = (
            linhas_concessionaria.iloc[0] if not linhas_concessionaria.empty else {}
        )
        empresa = self._valor(dados_municipio, "EMPRESA")
        linhas_empresa = self.dados_empresas[
            self.dados_empresas["EMPRESA"] == empresa
        ]
        dados_empresa = linhas_empresa.iloc[0] if not linhas_empresa.empty else {}

        numero = self.contador_codigo.value()
        ano = self.box_ano.currentText()
        subtipo_tese = self.box_tese_subtipo.currentText()
        return {
            "<<TIPO DE TESE>>":         self.box_tese_tipo.currentText(),
            "<<ASSUNTO DA TESE>>":      subtipo_tese,
            "<<TESE>>":                 subtipo_tese,
            "<<CONTADOR_MESES>>":       self._contador_meses(),
            "<<UNIDADE CONSUMIDORA>>":  self.box_uc.text(),
            "<<CÓDIGO DA TESE>>":       f"{numero:03d}/{ano}",

            "<<NOME DO MUNICÍPIO>>":             self._valor(dados_municipio, "NOME DO MUNICÍPIO"),
            "<<EMPRESA>>":                       empresa,
            "<<NOME DA CONCESSIONÁRIA>>":        self._valor(dados_municipio, "NOME DA CONCESSIONÁRIA"),
            "<<CNPJ DA PREFEITURA>>":            self._valor(dados_municipio, "CNPJ DA PREFEITURA"),
            "<<TELEFONE>>":                      self._valor(dados_municipio, "TELEFONE"),
            "<<E-MAIL>>":                        self._valor(dados_municipio, "E-MAIL"),
            "<<IP ESTIMADA>>":                   self._valor(dados_municipio, "IP ESTIMADA"),
            "<<SEDE DA PREFEITURA>>":            self._valor(dados_municipio, "SEDE DA PREFEITURA"),
            "<<GENERO DO REPRESENTANTE>>":       self._valor(dados_municipio, "GENERO DO REPRESENTANTE"),
            "<<NOME DO REPRESENTANTE>>":         self._valor(dados_municipio, "NOME DO REPRESENTANTE"),
            "<<NÚMERO DO CONTRATO>>":            self._valor(dados_municipio, "NÚMERO DO CONTRATO"),
            "<<ADITIVOS>>":                      self._valor(dados_municipio, "ADITIVOS"),
            "<<LEGITIMIDADE>>":                  self._valor(dados_municipio, "LEGITIMIDADE"),
            "<<PUBLICAÇÃO>>":                    self._valor(dados_municipio, "PUBLICAÇÃO"),
            "<<DATA DO CONTRATO>>":              self._valor(dados_municipio, "DATA DO CONTRATO"),
            "<<TÍTULO DA CLÁUSULA>>":            self._valor(dados_municipio, "TÍTULO DA CLÁUSULA"),
            "<<CLÁUSULA>>":                      self._valor(dados_municipio, "CLÁUSULA"),
            "<<CLAÚSULA>>":                      self._valor(dados_municipio, "CLÁUSULA"),

            "<<NOME DA CONCESSIONÁRIA>>":       self._valor(dados_concessionaria, "NOME DA CONCESSIONÁRIA"),
            "<<NOME DO ESTADO>>":               self._valor(dados_concessionaria, "NOME DO ESTADO"),
            "<<SIGLA DO ESTADO>>":              self._valor(dados_concessionaria, "SIGLA DO ESTADO"),
            "<<CNPJ DA CONCESSIONÁRIA>>":       self._valor(dados_concessionaria, "CNPJ DA CONCESSIONÁRIA"),
            "<<TERMO CIP>>":                    self._valor(dados_concessionaria, "TERMO CIP"),
            "<<PRESIDENTE DA CONCESSIONÁRIA>>": self._valor(dados_concessionaria, "PRESIDENTE DA CONCESSIONÁRIA"),

            "<<REPRESENTANTE DA EMPRESA>>":     self._valor(dados_empresa, "REPRESENTANTE DA EMPRESA"),
            "<<E-MAIL DA EMPRESA>>":            self._valor(dados_empresa, "E-MAIL DA EMPRESA"),
            "<<CNPJ DA EMPRESA>>":              self._valor(dados_empresa, "CNPJ DA EMPRESA"),
            "<<TELEFONE DA EMPRESA>>":          self._valor(dados_empresa, "TELEFONE DA EMPRESA"),
        }


    @staticmethod
    def _contador_meses(data_atual=None):
        if data_atual is None:
            data_atual = datetime.now().date()
        return "119" if data_atual < date(2026, 12, 1) else "120"


    def _obter_informacoes_enquadramento_aes(self):
        destinatario = self.campo_destinatario_aes.text().strip()
        comunidade = self.campo_comunidade_aes.text().strip()
        if not destinatario:
            raise ValueError("Informe o destinatário da unidade consumidora.")
        if not comunidade:
            raise ValueError("Informe a comunidade abastecida.")

        return {
            "<<DESTINATÁRIO>>": destinatario,
            "<<COMUNIDADE>>": comunidade,
            "<<PRINT>>": self._comando_incluir_imagem(
                self.caminho_print_aes,
                "print da fatura",
            ),
        }


    def _obter_informacoes_enquadramento_ip(self):
        bem_publico = self.campo_bem_publico_ip.text().strip()
        destinatario = self.campo_destinatario_ip.text().strip()
        if not bem_publico:
            raise ValueError("Informe o bem público para o enquadramento IP.")
        if not destinatario:
            raise ValueError("Informe o destinatário para o enquadramento IP.")

        return {
            "<<BEM PÚBLICO>>": bem_publico,
            "<<DESTINATÁRIO>>": destinatario,
            "<<PRINT>>": self._comando_incluir_imagem(
                self.caminho_print_ip,
                "print da fatura",
            ),
        }


    @staticmethod
    def _valor(linha, coluna):
        resultado = linha.get(coluna, "")
        return "" if pd.isna(resultado) else resultado


    @staticmethod
    def _escapar_latex(texto):
        substituicoes = {
            "\\": r"\textbackslash{}",
            "&": r"\&",
            "%": r"\%",
            "$": r"\$",
            "#": r"\#",
            "_": r"\_",
            "{": r"\{",
            "}": r"\}",
            "~": r"\textasciitilde{}",
            "^": r"\textasciicircum{}",
        }
        return "".join(substituicoes.get(caractere, caractere) for caractere in str(texto))


    def gerar_documento(self):
        try:
            caminho_tex = self._montar_documento()
            caminho_pdf = self._gerar_pdf(caminho_tex)
        except (OSError, RuntimeError, ValueError, KeyError, IndexError) as erro:
            QMessageBox.critical(self, "Não foi possível gerar", str(erro))
            return

        QMessageBox.information(
            self,
            "Documento gerado",
            f"Os arquivos foram salvos em:\n{caminho_tex}\n{caminho_pdf}",
        )


    def _capturar_configuracao_documento(self):
        return {
            "municipio": self.box_municipios.currentText(),
            "tipo_tese": self.box_tese_tipo.currentText(),
            "subtipo_tese": self.box_tese_subtipo.currentText(),
            "numero": self.contador_codigo.value(),
            "ano": self.box_ano.currentText(),
            "uc": self.box_uc.text(),
            "omitir_legitimidade": self.checkbox_omitir_legitimidade.isChecked(),
            "lampadas": {
                codigo: checkbox.isChecked()
                for codigo, checkbox in self.checkboxes_lampadas.items()
            },
            "mes_qip": str(self.box_mes_qip.currentData() or ""),
            "ano_qip": str(self.box_ano_qip.currentData() or ""),
            "faturamento_mes": self.campo_faturamento_mes.text(),
            "caminho_tabela_vapor": self.caminho_tabela_vapor,
            "caminho_tabela_fluorescente": self.caminho_tabela_fluorescente,
            "destinatario_aes": self.campo_destinatario_aes.text(),
            "comunidade_aes": self.campo_comunidade_aes.text(),
            "caminho_print_aes": self.caminho_print_aes,
            "bem_publico_ip": self.campo_bem_publico_ip.text(),
            "destinatario_ip": self.campo_destinatario_ip.text(),
            "caminho_print_ip": self.caminho_print_ip,
        }


    def _validar_configuracao_documento(self, configuracao):
        campos_texto = {
            "municipio", "tipo_tese", "subtipo_tese", "ano", "uc",
            "mes_qip", "ano_qip", "faturamento_mes",
            "caminho_tabela_vapor", "caminho_tabela_fluorescente",
            "destinatario_aes", "comunidade_aes", "caminho_print_aes",
            "bem_publico_ip", "destinatario_ip", "caminho_print_ip",
        }
        campos_booleanos = {"omitir_legitimidade"}
        campos = campos_texto | campos_booleanos | {"numero", "lampadas"}
        if not isinstance(configuracao, dict) or set(configuracao) != campos:
            raise ValueError("Um item da fila possui campos inválidos ou ausentes.")
        if any(not isinstance(configuracao[campo], str) for campo in campos_texto):
            raise ValueError("Os campos de texto da fila devem ser textos.")
        if any(
            type(configuracao[campo]) is not bool
            for campo in campos_booleanos
        ):
            raise ValueError("As opções da fila devem ser verdadeiras ou falsas.")
        if (
            type(configuracao["numero"]) is not int
            or not 1 <= configuracao["numero"] <= 2147483647
        ):
            raise ValueError("O número de cada documento deve ser um inteiro positivo.")
        lampadas = configuracao["lampadas"]
        codigos_validos = {codigo for _, codigo in self.TIPOS_LAMPADAS}
        if (
            not isinstance(lampadas, dict)
            or set(lampadas) != codigos_validos
            or any(type(marcada) is not bool for marcada in lampadas.values())
        ):
            raise ValueError("A configuração de lâmpadas da fila é inválida.")


    @staticmethod
    def _definir_texto_combo(combo, texto, descricao):
        indice = combo.findText(texto)
        if indice < 0:
            raise ValueError(f"{descricao} não encontrado: {texto}")
        combo.setCurrentIndex(indice)


    def _aplicar_configuracao_documento(self, configuracao):
        self._validar_configuracao_documento(configuracao)
        self._definir_texto_combo(
            self.box_municipios, configuracao["municipio"], "Município"
        )
        self._definir_texto_combo(
            self.box_tese_tipo, configuracao["tipo_tese"], "Tipo de tese"
        )
        self._definir_texto_combo(
            self.box_tese_subtipo, configuracao["subtipo_tese"], "Tese"
        )
        self._definir_texto_combo(self.box_ano, configuracao["ano"], "Ano")
        self.contador_codigo.setValue(configuracao["numero"])
        self.box_uc.setText(configuracao["uc"])
        self.checkbox_omitir_legitimidade.setChecked(
            configuracao["omitir_legitimidade"]
        )

        for codigo, checkbox in self.checkboxes_lampadas.items():
            checkbox.setChecked(configuracao["lampadas"][codigo])

        for combo, valor in (
            (self.box_mes_qip, configuracao["mes_qip"]),
            (self.box_ano_qip, configuracao["ano_qip"]),
        ):
            indice = combo.findData(valor)
            combo.setCurrentIndex(indice if indice >= 0 else 0)
        self.campo_faturamento_mes.setText(configuracao["faturamento_mes"])

        self.campo_destinatario_aes.setText(configuracao["destinatario_aes"])
        self.campo_comunidade_aes.setText(configuracao["comunidade_aes"])
        self.campo_bem_publico_ip.setText(configuracao["bem_publico_ip"])
        self.campo_destinatario_ip.setText(configuracao["destinatario_ip"])

        self.caminho_tabela_vapor = configuracao["caminho_tabela_vapor"]
        self.caminho_tabela_fluorescente = configuracao[
            "caminho_tabela_fluorescente"
        ]
        self.caminho_print_aes = configuracao["caminho_print_aes"]
        self.caminho_print_ip = configuracao["caminho_print_ip"]
        for label, caminho in (
            (self.label_tabela_vapor, self.caminho_tabela_vapor),
            (self.label_tabela_fluorescente, self.caminho_tabela_fluorescente),
            (self.label_print_aes, self.caminho_print_aes),
            (self.label_print_ip, self.caminho_print_ip),
        ):
            label.setText(Path(caminho).name if caminho else "Nenhuma imagem selecionada")
            label.setToolTip(caminho)
        self._atualizar_botoes_tabelas()
        self.atualizar_Empresa(self.box_municipios.currentText())
        self.atualizar_configuracao_tese(self.box_tese_subtipo.currentText())


    def _atualizar_tabela_fila(self):
        self.tabela_fila.setRowCount(len(self.fila_documentos))
        for linha, configuracao in enumerate(self.fila_documentos):
            valores = (
                configuracao["municipio"],
                configuracao["tipo_tese"],
                configuracao["subtipo_tese"],
                f'{configuracao["numero"]:03d}/{configuracao["ano"]}',
                self.status_fila[linha],
                self.caminhos_log_fila[linha],
            )
            for coluna, valor in enumerate(valores):
                item = QTableWidgetItem(str(valor))
                if coluna == 5 and valor:
                    item.setToolTip(str(valor))
                self.tabela_fila.setItem(linha, coluna, item)
        self.tabela_fila.resizeColumnsToContents()


    def adicionar_a_fila(self):
        configuracao = self._capturar_configuracao_documento()
        try:
            self._validar_configuracao_documento(configuracao)
        except ValueError as erro:
            QMessageBox.warning(self, "Configuração inválida", str(erro))
            return
        self.fila_documentos.append(configuracao)
        self.status_fila.append("Na fila")
        self.caminhos_log_fila.append("")
        self._atualizar_tabela_fila()


    def remover_da_fila(self):
        linhas = sorted(
            {indice.row() for indice in self.tabela_fila.selectedIndexes()},
            reverse=True,
        )
        if not linhas:
            QMessageBox.information(
                self, "Fila de geração", "Selecione ao menos um item para remover."
            )
            return
        for linha in linhas:
            del self.fila_documentos[linha]
            del self.status_fila[linha]
            del self.caminhos_log_fila[linha]
        self._atualizar_tabela_fila()


    def salvar_fila(self):
        caminho, _ = QFileDialog.getSaveFileName(
            self, "Salvar fila de geração", "", "Arquivo JSON (*.json)"
        )
        if not caminho:
            return
        if Path(caminho).suffix.lower() != ".json":
            caminho += ".json"
        dados = {
            "versao": self.VERSAO_FILA,
            "itens": self.fila_documentos,
        }
        try:
            Path(caminho).write_text(
                json.dumps(dados, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except OSError as erro:
            QMessageBox.critical(self, "Não foi possível salvar a fila", str(erro))
            return
        QMessageBox.information(self, "Fila salva", f"A fila foi salva em:\n{caminho}")


    def carregar_fila(self):
        caminho, _ = QFileDialog.getOpenFileName(
            self, "Carregar fila de geração", "", "Arquivo JSON (*.json)"
        )
        if not caminho:
            return
        try:
            dados = json.loads(Path(caminho).read_text(encoding="utf-8"))
            if (
                not isinstance(dados, dict)
                or type(dados.get("versao")) is not int
                or dados["versao"] != self.VERSAO_FILA
                or not isinstance(dados.get("itens"), list)
            ):
                raise ValueError("O arquivo não é uma fila JSON compatível.")
            itens = dados["itens"]
            for item in itens:
                self._validar_configuracao_documento(item)
        except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as erro:
            QMessageBox.critical(self, "Não foi possível carregar a fila", str(erro))
            return

        self.fila_documentos = itens
        self.status_fila = ["Na fila"] * len(itens)
        self.caminhos_log_fila = [""] * len(itens)
        self._atualizar_tabela_fila()
        QMessageBox.information(
            self, "Fila carregada", f"{len(itens)} documento(s) carregado(s)."
        )


    def gerar_fila(self):
        if not self.fila_documentos:
            QMessageBox.information(self, "Fila de geração", "A fila está vazia.")
            return

        configuracao_atual = self._capturar_configuracao_documento()
        sucessos = []
        falhas = []
        pasta_logs = CONFIG.PASTA_SAIDA / "LOGS"
        try:
            pasta_logs.mkdir(parents=True, exist_ok=True)
        except OSError as erro:
            QMessageBox.critical(
                self,
                "Não foi possível criar os logs",
                f"Não foi possível preparar a pasta de logs {pasta_logs}:\n{erro}",
            )
            return
        try:
            for indice, configuracao in enumerate(self.fila_documentos):
                caminho_log = self._caminho_log_documento(
                    pasta_logs, indice, configuracao
                )
                self.caminhos_log_fila[indice] = str(caminho_log)
                try:
                    caminho_log.write_text(
                        "\n".join(
                            (
                                "LOG DE GERAÇÃO DE DOCUMENTO",
                                f"Início: {datetime.now().isoformat(timespec='seconds')}",
                                "Configuração:",
                                json.dumps(
                                    configuracao, ensure_ascii=False, indent=2
                                ),
                                "",
                            )
                        ),
                        encoding="utf-8",
                    )
                except OSError as erro:
                    self.status_fila[indice] = "Erro ao criar log"
                    falhas.append(
                        f'{configuracao["municipio"]} — '
                        f'{configuracao["subtipo_tese"]}: '
                        f"não foi possível criar o log {caminho_log}: {erro}"
                    )
                    self._atualizar_tabela_fila()
                    continue

                try:
                    self._anexar_ao_log(caminho_log, "Montando documento...")
                    self._aplicar_configuracao_documento(configuracao)
                    caminho_tex = self._montar_documento()
                    self._anexar_ao_log(
                        caminho_log, f"Arquivo TeX criado: {caminho_tex}"
                    )
                    caminho_pdf = self._gerar_pdf(caminho_tex, caminho_log)
                    self._anexar_ao_log(
                        caminho_log,
                        "\n".join(
                            (
                                "RESULTADO: CONCLUÍDO",
                                f"PDF: {caminho_pdf}",
                                f"Fim: {datetime.now().isoformat(timespec='seconds')}",
                            )
                        ),
                    )
                    self.status_fila[indice] = "Concluído"
                    sucessos.append((caminho_tex, caminho_pdf))
                except Exception as erro:
                    self.status_fila[indice] = "Erro"
                    detalhes_erro = (
                        f'{configuracao["municipio"]} — '
                        f'{configuracao["subtipo_tese"]}: {erro}\nLog: {caminho_log}'
                    )
                    falhas.append(detalhes_erro)
                    try:
                        self._anexar_ao_log(
                            caminho_log,
                            "\n".join(
                                (
                                    "RESULTADO: ERRO",
                                    f"Erro: {erro}",
                                    "Rastreamento completo:",
                                    traceback.format_exc(),
                                    f"Fim: {datetime.now().isoformat(timespec='seconds')}",
                                )
                            ),
                        )
                    except OSError as erro_log:
                        falhas[-1] += f"\nTambém não foi possível completar o log: {erro_log}"
                self._atualizar_tabela_fila()
                self.tabela_fila.repaint()
        finally:
            self._aplicar_configuracao_documento(configuracao_atual)

        resumo = f"Documentos gerados: {len(sucessos)} de {len(self.fila_documentos)}."
        if falhas:
            resumo += "\n\nFalhas:\n" + "\n".join(falhas)
            QMessageBox.warning(self, "Geração da fila concluída", resumo)
        else:
            QMessageBox.information(self, "Geração da fila concluída", resumo)


    @staticmethod
    def _anexar_ao_log(caminho_log, texto):
        with caminho_log.open("a", encoding="utf-8") as arquivo:
            arquivo.write(f"{texto}\n\n")


    @staticmethod
    def _caminho_log_documento(pasta_logs, indice, configuracao):
        identificador = (
            f'{indice + 1:03d} - {configuracao["numero"]:03d}_'
            f'{configuracao["ano"]} - {configuracao["municipio"]} - '
            f'{configuracao["subtipo_tese"]}'
        )
        nome_seguro = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "-", identificador)
        timestamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        return pasta_logs / f"{timestamp} - {nome_seguro}.log"


    def abrir_log_selecionado(self):
        linhas = sorted(
            {indice.row() for indice in self.tabela_fila.selectedIndexes()}
        )
        if not linhas:
            QMessageBox.information(
                self, "Logs da fila", "Selecione um documento da fila."
            )
            return
        self._abrir_log(linhas[0])


    def _abrir_log(self, linha):
        if not 0 <= linha < len(self.caminhos_log_fila):
            return
        caminho_log = self.caminhos_log_fila[linha]
        if not caminho_log:
            QMessageBox.information(
                self,
                "Log indisponível",
                "Este documento ainda não possui um log de geração.",
            )
            return
        arquivo_log = Path(caminho_log)
        if not arquivo_log.is_file():
            QMessageBox.warning(
                self, "Log não encontrado", f"O arquivo de log não existe:\n{arquivo_log}"
            )
            return
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(arquivo_log))):
            QMessageBox.warning(
                self,
                "Não foi possível abrir o log",
                f"Abra o arquivo manualmente:\n{arquivo_log}",
            )


    def _montar_documento(self):
        indices = self.serie_municipios[
            self.serie_municipios == self.box_municipios.currentText()
        ].index
        if len(indices) == 0:
            raise ValueError("Selecione um município válido.")

        indice          = indices[0]
        empresa         = str(self.serie_empresas.loc[indice]).strip()
        tipo_tese       = self.box_tese_tipo.currentText()
        subtipo_tese    = self.box_tese_subtipo.currentText()
        indice_tipo     = self.box_tese_tipo.currentIndex()
        pastas_teses    = (CONFIG.PASTA_REC, CONFIG.PASTA_REQ, CONFIG.PASTA_OFI)
        if not empresa or not tipo_tese or not subtipo_tese:
            raise ValueError("Selecione a empresa e o tipo e subtipo da tese.")
        if not 0 <= indice_tipo < len(pastas_teses):
            raise ValueError(f"Tipo de tese não reconhecido: {tipo_tese}")

        pasta_empresa = CONFIG.PASTA_EMPRESAS / empresa
        arquivos_documento = [
            pasta_empresa           / "preambulo.tex",
            pasta_empresa           / "intro.tex",
            CONFIG.PASTA_EMPRESAS   / "anexos.tex",
            pastas_teses[indice_tipo] / f"{subtipo_tese}.tex",
            CONFIG.PASTA_EMPRESAS   / "final.tex",
        ]
        if not self.checkbox_omitir_legitimidade.isChecked():
            arquivos_documento.insert(2, pasta_empresa / "legitimidade.tex")
        for arquivo in arquivos_documento:
            if not arquivo.is_file():
                raise FileNotFoundError(f"Arquivo necessário não encontrado: {arquivo}")

        conteudos = [
            arquivo.read_text(encoding="utf-8-sig")
            for arquivo in arquivos_documento
        ]
        preambulo = conteudos[0]
        preambulo = preambulo.replace(
            r"\input{../Pacotes.tex}",
            r"\input{../../EMPRESAS/Pacotes.tex}",
        )
        preambulo = preambulo.replace(
            r"\input{../Comandos.tex}",
            r"\input{../../EMPRESAS/Comandos.tex}",
        )
        caminho_imagens = rf"\graphicspath{{{{../../EMPRESAS/{empresa}/}}{{../../EMPRESAS/}}}}"
        if r"\graphicspath{" in preambulo:
            preambulo = preambulo.replace(
                r"\graphicspath{{../}}",
                caminho_imagens,
            )
        else:
            preambulo = f"{preambulo.rstrip()}\n\n{caminho_imagens}\n"

        partes_documento = [
            preambulo,
            r"\begin{document}",
            *conteudos[1:],
        ]

        conteudo_final = "\n\n".join(parte.strip() for parte in partes_documento)
        if r"\end{document}" not in conteudo_final:
            conteudo_final += "\n\n\\end{document}"

        conteudo_final = self._substituir_placeholders(conteudo_final)

        numero      = self.contador_codigo.value()
        ano         = self.box_ano.currentText()
        municipio   = self.box_municipios.currentText()
        uc = self.box_uc.text().strip()
        if uc:
            uc = re.sub(r'[^0-9]', '-', uc)

        tipo_tese   = tipo_tese[:3].upper()
        partes_nome = (tipo_tese, f"{numero:03d}_{ano}", municipio, subtipo_tese)
        if uc:
            partes_nome += (uc,)

        nome_saida  = " - ".join(
            re.sub(r'[<>:"/\\|?*\x00-\x1f]', " - ", parte).strip(" .").upper()
            for parte in partes_nome
)


        pasta_saida = CONFIG.PASTA_SAIDA / nome_saida
        sufixo = 2
        while pasta_saida.exists():
            pasta_saida = CONFIG.PASTA_SAIDA / f"{nome_saida} ({sufixo})"
            sufixo += 1

        pasta_saida.mkdir(parents=True)
        caminho_tex = pasta_saida / f"{pasta_saida.name}.tex"
        caminho_tex.write_text(conteudo_final + "\n", encoding="utf-8")
        return caminho_tex


    @staticmethod
    def _gerar_pdf(caminho_tex, caminho_log=None):
        executavel_xelatex = shutil.which("xelatex")
        if executavel_xelatex is None:
            raise FileNotFoundError(
                "XeLaTeX não foi encontrado no PATH. Instale o MiKTeX/TeX Live "
                "ou adicione o executável xelatex ao PATH."
            )

        caminho_pdf = caminho_tex.with_suffix(".pdf")
        compilacao_sucesso = False
        try:
            comando = [
                executavel_xelatex,
                "-interaction=nonstopmode",
                "-halt-on-error",
                "-file-line-error",
                caminho_tex.name,
            ]
            for passo in range(1, 3):
                resultado = subprocess.run(
                    comando,
                    cwd=caminho_tex.parent,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    check=False,
                )
                if caminho_log is not None:
                    JanelaPrincipal._anexar_ao_log(
                        caminho_log,
                        "\n".join(
                            (
                                f"COMPILAÇÃO XELATEX — PASSO {passo}/2",
                                f"Comando: {' '.join(comando)}",
                                f"Diretório: {caminho_tex.parent}",
                                f"Código de saída: {resultado.returncode}",
                                "STDOUT:",
                                resultado.stdout,
                                "STDERR:",
                                resultado.stderr,
                            )
                        ),
                    )
                if resultado.returncode != 0:
                    detalhes = (resultado.stdout + "\n" + resultado.stderr).strip()
                    linhas_detalhe = detalhes.splitlines()[-20:]
                    raise RuntimeError(
                        f"XeLaTeX falhou na compilação {passo}/2 de "
                        f"{caminho_tex.name} (código {resultado.returncode}).\n"
                        + "\n".join(linhas_detalhe)
                    )
            if not caminho_pdf.is_file():
                raise RuntimeError(
                    f"XeLaTeX terminou sem erro, mas não criou o PDF esperado: "
                    f"{caminho_pdf}"
                )

            compilacao_sucesso = True
            return caminho_pdf
        finally:
            if not compilacao_sucesso and caminho_pdf.exists():
                caminho_pdf.unlink()
            for arquivo in caminho_tex.parent.iterdir():
                if arquivo.is_file() and arquivo not in (caminho_tex, caminho_pdf):
                    arquivo.unlink()


    def _substituir_placeholders(self, conteudo):
        informacoes = self.obter_informacoes_documento()
        tese_especial = self._tese_perda_reatores_selecionada(
            self.box_tese_subtipo.currentText()
        )
        if tese_especial:
            informacoes.update(self._obter_informacoes_perda_reatores())
        if self._tese_enquadramento_aes_selecionada(
            self.box_tese_subtipo.currentText()
        ):
            informacoes.update(self._obter_informacoes_enquadramento_aes())
        if self._tese_enquadramento_ip_selecionada(
            self.box_tese_subtipo.currentText()
        ):
            informacoes.update(self._obter_informacoes_enquadramento_ip())
        placeholders = dict.fromkeys(re.findall(r"<<.*?>>", conteudo, flags=re.DOTALL))
        placeholders_vazios_validos = {
            "<<TIPOS DE VAPOR>>",
            "<<TABELA VAPOR>>",
            "<<TABELA FLUORESCENTE>>",
            "<<UNIDADE CONSUMIDORA>>",
        }
        placeholders_latex = {
            "<<TABELA VAPOR>>",
            "<<TABELA FLUORESCENTE>>",
            "<<PRINT>>",
        }

        for placeholder in placeholders:
            valor = informacoes.get(placeholder)
            valor_vazio = isinstance(valor, str) and not valor.strip()
            if valor is None or (
                valor_vazio and placeholder not in placeholders_vazios_validos
            ):
                print(f"Não substituído {placeholder}: nenhum valor cadastrado.")
                continue

            if placeholder not in placeholders_latex:
                valor = self._escapar_latex(valor)
            conteudo = conteudo.replace(placeholder, valor)
            print(f"Substituído {placeholder}: {valor!r}")

        return conteudo
