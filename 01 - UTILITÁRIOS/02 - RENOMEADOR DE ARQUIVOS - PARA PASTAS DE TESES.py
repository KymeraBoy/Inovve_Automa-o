import tkinter as tk
from tkinter import messagebox
from pathlib import Path
import re


PASTAS_PADRAO = [
    "ANEEL",
    "DOCUMENTOS RECEBIDOS",
    "PAGAMENTO",
    "E-MAILS",
    "RECLAMAÇÃO FORMAL",
]

PASTAS_REQUERIMENTO = [
    "REQUERIMENTO FORMAL",
    "ANEEL",
    "DOCUMENTOS RECEBIDOS",
    "E-MAILS",
]


def listar_arquivos(base_dir: Path) -> list[Path]:
    """Lista arquivos na pasta ignorando o próprio script."""
    return [
        caminho
        for caminho in sorted(
            base_dir.iterdir(),
            key=lambda item: item.name.lower()
        )
        if caminho.is_file() and caminho.name != Path(__file__).name
    ]


class RenomeadorGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Renomeador Visual")
        self.root.geometry("1200x600")

        self.base_dir = Path(__file__).resolve().parent
        self.arquivos_selecionados = set()
        self.botoes_arquivos = []

        # =========================
        # Título e instrução
        # =========================
        tk.Label(
            root,
            text=f"Pasta: {self.base_dir.name}",
            font=("Arial", 10, "italic")
        ).pack(pady=5)

        tk.Label(
            root,
            text="Selecione os arquivos para renomear:",
            font=("Arial", 12, "bold")
        ).pack(pady=10)

        # =========================
        # Área de arquivos com rolagem
        # =========================
        container = tk.Frame(root)
        container.pack(
            fill=tk.BOTH,
            expand=True,
            padx=20
        )

        self.canvas = tk.Canvas(container)

        scrollbar = tk.Scrollbar(
            container,
            orient="vertical",
            command=self.canvas.yview
        )

        self.scrollable_frame = tk.Frame(self.canvas)

        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(
                scrollregion=self.canvas.bbox("all")
            )
        )

        self.canvas.create_window(
            (0, 0),
            window=self.scrollable_frame,
            anchor="nw"
        )

        self.canvas.configure(
            yscrollcommand=scrollbar.set
        )

        self.canvas.pack(
            side="left",
            fill="both",
            expand=True
        )

        scrollbar.pack(
            side="right",
            fill="y"
        )

        self.carregar_arquivos()

        # =========================
        # Frame dos botões
        # =========================
        frame_botoes = tk.Frame(root)
        frame_botoes.pack(
            pady=20,
            fill=tk.X,
            padx=30
        )

        # =========================
        # Botão RECLAMAÇÃO
        # =========================
        self.btn_reclamacao = tk.Button(
            frame_botoes,
            text="RENOMEAR: PADRÃO RECLAMAÇÃO",
            font=("Arial", 10, "bold"),
            bg="#28a745",
            fg="white",
            height=2,
            state=tk.DISABLED,
            width=20,
            command=lambda: self.executar_renomeacao(
                memorial=False
            )
        )

        self.btn_reclamacao.pack(
            side=tk.LEFT,
            fill=tk.BOTH,
            expand=True,
            padx=5
        )

        # =========================
        # Botões MEMORIAL
        # =========================
        frame_memorial = tk.Frame(frame_botoes)
        frame_memorial.pack(
            side=tk.LEFT,
            fill=tk.BOTH,
            expand=True,
            padx=5
        )

        self.btn_memorial_complementar = tk.Button(
            frame_memorial,
            text="RENOMEAR: MEMORIAL COMPLEM",
            font=("Arial", 10, "bold"),
            bg="#138496",
            fg="white",
            height=2,
            state=tk.DISABLED,
            width=20,
            command=lambda: self.executar_renomeacao(
                memorial_complementar=True
            )
        )

        self.btn_memorial_complementar.pack(
            side=tk.TOP,
            fill=tk.X,
            expand=True,
            pady=(0, 3)
        )

        self.btn_memorial = tk.Button(
            frame_memorial,
            text="RENOMEAR: MEMORIAL",
            font=("Arial", 10, "bold"),
            bg="#17a2b8",
            fg="white",
            height=2,
            state=tk.DISABLED,
            width=20,
            command=lambda: self.executar_renomeacao(
                memorial=True
            )
        )

        self.btn_memorial.pack(
            side=tk.TOP,
            fill=tk.X,
            expand=True
        )

        # =========================
        # Botões PAGAMENTO
        # =========================
        frame_comprovante = tk.Frame(frame_botoes)
        frame_comprovante.pack(
            side=tk.LEFT,
            fill=tk.BOTH,
            expand=True,
            padx=5
        )

        self.btn_autorizacao_complementar = tk.Button(
            frame_comprovante,
            text="RENOMEAR: AUTORIZAÇÃO COMPLEM",
            font=("Arial", 10, "bold"),
            bg="#c77d00",
            fg="white",
            height=2,
            state=tk.DISABLED,
            width=20,
            command=lambda: self.executar_renomeacao(
                autorizacao_complementar=True
            )
        )

        self.btn_autorizacao_complementar.pack(
            side=tk.TOP,
            fill=tk.X,
            expand=True,
            pady=(0, 3)
        )

        self.btn_autorizacao = tk.Button(
            frame_comprovante,
            text="RENOMEAR: AUTORIZAÇÃO PGTO",
            font=("Arial", 10, "bold"),
            bg="#d98200",
            fg="white",
            height=2,
            state=tk.DISABLED,
            width=20,
            command=lambda: self.executar_renomeacao(
                autorizacao_pagamento=True
            )
        )

        self.btn_autorizacao.pack(
            side=tk.TOP,
            fill=tk.X,
            expand=True,
            pady=(0, 3)
        )

        self.btn_comprovante_complementar = tk.Button(
            frame_comprovante,
            text="RENOMEAR: COMPROV COMPLEM",
            font=("Arial", 10, "bold"),
            bg="#e68a00",
            fg="white",
            height=2,
            state=tk.DISABLED,
            width=20,
            command=lambda: self.executar_renomeacao(
                comprovante_complementar=True
            )
        )

        self.btn_comprovante_complementar.pack(
            side=tk.TOP,
            fill=tk.X,
            expand=True,
            pady=(0, 3)
        )

        self.btn_comprovante = tk.Button(
            frame_comprovante,
            text="RENOMEAR: PAGAMENTO",
            font=("Arial", 10, "bold"),
            bg="#ff9900",
            fg="white",
            height=2,
            state=tk.DISABLED,
            width=20,
            command=lambda: self.executar_renomeacao(
                comprovante=True
            )
        )

        self.btn_comprovante.pack(
            side=tk.TOP,
            fill=tk.X,
            expand=True
        )

        # =========================
        # Botão FATURA
        # =========================
        self.btn_fatura = tk.Button(
            frame_botoes,
            text="RENOMEAR: FATURA",
            font=("Arial", 10, "bold"),
            bg="#dc3545",
            fg="white",
            height=2,
            state=tk.DISABLED,
            width=20,
            command=lambda: self.executar_renomeacao(
                fatura=True
            )
        )

        self.btn_fatura.pack(
            side=tk.LEFT,
            fill=tk.BOTH,
            expand=True,
            padx=5
        )

        # =========================
        # Botão SUBPASTAS REC
        # =========================
        self.btn_subpastas = tk.Button(
            frame_botoes,
            text="CRIAR: SUBPASTAS REC",
            font=("Arial", 10, "bold"),
            bg="#174489",
            fg="white",
            height=2,
            state=tk.NORMAL,
            width=20,
            command=self.criar_subpastas
        )

        self.btn_subpastas.pack(
            side=tk.LEFT,
            fill=tk.BOTH,
            expand=True,
            padx=5
        )

        # =========================
        # Botão SUBPASTAS REQ
        # =========================
        self.btn_subpastas_req = tk.Button(
            frame_botoes,
            text="CRIAR: SUBPASTAS REQ",
            font=("Arial", 10, "bold"),
            bg="#6f42c1",
            fg="white",
            height=2,
            state=tk.NORMAL,
            width=20,
            command=self.criar_subpastas_requerimento
        )

        self.btn_subpastas_req.pack(
            side=tk.LEFT,
            fill=tk.BOTH,
            expand=True,
            padx=5
        )

    # ==========================================================
    # CARREGAR ARQUIVOS
    # ==========================================================
    def carregar_arquivos(self):
        """Atualiza a lista visual de arquivos."""

        # Limpa a visualização atual
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()

        self.botoes_arquivos = []

        arquivos = listar_arquivos(self.base_dir)

        colunas = 3

        for i, arq in enumerate(arquivos):

            # Cria botão representando o arquivo
            btn = tk.Button(
                self.scrollable_frame,
                text=f"📄\n{arq.name}",
                width=15,
                height=4,
                wraplength=100
            )

            btn.config(
                command=lambda a=arq, b=btn:
                self.selecionar_arquivo(a, b)
            )

            btn.grid(
                row=i // colunas,
                column=i % colunas,
                padx=10,
                pady=10
            )

            self.botoes_arquivos.append(
                (btn, arq)
            )

    # ==========================================================
    # SELECIONAR ARQUIVO
    # ==========================================================
    def selecionar_arquivo(self, arquivo, botao):

        if arquivo in self.arquivos_selecionados:

            # Remove da seleção
            self.arquivos_selecionados.remove(arquivo)

            botao.config(
                bg="SystemButtonFace",
                fg="black"
            )

        else:

            # Adiciona à seleção
            self.arquivos_selecionados.add(arquivo)

            botao.config(
                bg="#007bff",
                fg="white"
            )

        # Atualiza estado dos botões
        if self.arquivos_selecionados:

            self.btn_reclamacao.config(
                state=tk.NORMAL
            )

            self.btn_memorial.config(
                state=tk.NORMAL
            )

            self.btn_memorial_complementar.config(
                state=tk.NORMAL
            )

            self.btn_comprovante.config(
                state=tk.NORMAL
            )

            self.btn_comprovante_complementar.config(
                state=tk.NORMAL
            )

            self.btn_autorizacao.config(
                state=tk.NORMAL
            )

            self.btn_autorizacao_complementar.config(
                state=tk.NORMAL
            )

            self.btn_fatura.config(
                state=tk.NORMAL
            )

        else:

            self.btn_reclamacao.config(
                state=tk.DISABLED
            )

            self.btn_memorial.config(
                state=tk.DISABLED
            )

            self.btn_memorial_complementar.config(
                state=tk.DISABLED
            )

            self.btn_comprovante.config(
                state=tk.DISABLED
            )

            self.btn_comprovante_complementar.config(
                state=tk.DISABLED
            )

            self.btn_autorizacao.config(
                state=tk.DISABLED
            )

            self.btn_autorizacao_complementar.config(
                state=tk.DISABLED
            )

            self.btn_fatura.config(
                state=tk.DISABLED
            )

    # ==========================================================
    # RENOMEAÇÃO
    # ==========================================================
    def executar_renomeacao(
        self,
        memorial=False,
        comprovante=False,
        fatura=False,
        memorial_complementar=False,
        comprovante_complementar=False,
        autorizacao_pagamento=False,
        autorizacao_complementar=False
    ):

        sucessos = 0
        erros = []

        # Nome completo da pasta atual
        folder_full_name = self.base_dir.name

        # Ordena os arquivos selecionados
        lista_arquivos = sorted(
            list(self.arquivos_selecionados),
            key=lambda x: x.name.lower()
        )

        # ======================================================
        # IDENTIFICA A UC PARA FATURA
        # ======================================================
        uc = None

        if fatura:

            # Divide o nome da pasta pelo caractere "-"
            partes_pasta = folder_full_name.split(" - ")

            # O último elemento será a UC
            uc = partes_pasta[-1].strip()

            # Verifica se conseguiu encontrar a UC
            if not uc:

                messagebox.showwarning(
                    "UC não encontrada",
                    f"Não foi possível identificar a UC "
                    f"no nome da pasta:\n\n"
                    f"{folder_full_name}"
                )

                return

        # ======================================================
        # PROCESSA CADA ARQUIVO
        # ======================================================
        for arquivo in lista_arquivos:

            contador = 1

            while True:

                # ==================================================
                # Define sufixo para nomes repetidos
                # ==================================================
                sufixo = (
                    f"_{contador}"
                    if contador > 1
                    else ""
                )

                # ==================================================
                # FATURA
                # ==================================================
                if fatura:

                    novo_nome_base = f"Fatura - {uc}"

                # ==================================================
                # PADRÃO RECLAMAÇÃO
                # ==================================================
                elif (
                    not memorial
                    and not comprovante
                    and not memorial_complementar
                    and not comprovante_complementar
                    and not autorizacao_pagamento
                    and not autorizacao_complementar
                ):

                    novo_nome_base = folder_full_name

                # ==================================================
                # MEMORIAL
                # ==================================================
                elif (
                    (
                        memorial
                        or memorial_complementar
                        or autorizacao_pagamento
                        or autorizacao_complementar
                    )
                    and not (comprovante or comprovante_complementar)
                ):

                    prefixo = (
                        "MEMORIAL COMPLEM - "
                        if memorial_complementar
                        else "MEMORIAL DE CÁLCULO - "
                        if memorial
                        else "AUTORIZAÇÃO COMPLEM - "
                        if autorizacao_complementar
                        else "AUTORIZAÇÃO PGTO - "
                    )

                    folder_name_parts = folder_full_name.split("-")

                    if len(folder_name_parts) >= 3:

                        part0 = folder_name_parts[0].strip()
                        part1 = folder_name_parts[1].strip()
                        part2 = folder_name_parts[2].strip()

                        novo_nome_base = (
                            f"{prefixo}"
                            f"{part2} - "
                            f"{part0}  "
                            f"{part1}"
                        )

                    else:

                        messagebox.showwarning(
                            "Formato de Pasta Inválido",
                            f"O nome da pasta "
                            f"'{folder_full_name}' "
                            f"não está no formato esperado "
                            f"para renomeação de documento.\n\n"
                            f"Exemplo:\n"
                            f"'01 - Nome - OutroNome'\n\n"
                            f"Será utilizado o nome completo "
                            f"da pasta com o prefixo."
                        )

                        novo_nome_base = (
                            f"{prefixo}"
                            f"{folder_full_name}"
                        )

                # ==================================================
                # COMPROVANTE DE PAGAMENTO
                # ==================================================
                elif (
                    (comprovante or comprovante_complementar)
                    and not (
                        memorial
                        or memorial_complementar
                        or autorizacao_pagamento
                        or autorizacao_complementar
                    )
                ):

                    prefixo = (
                        "COMPROV COMPLEM - "
                        if comprovante_complementar
                        else "COMPROV PGTO - "
                    )

                    folder_name_parts = folder_full_name.split("-")

                    if len(folder_name_parts) >= 3:

                        part0 = folder_name_parts[0].strip()
                        part1 = folder_name_parts[1].strip()
                        part2 = folder_name_parts[2].strip()

                        novo_nome_base = (
                            f"{prefixo}"
                            f"{part2} - "
                            f"{part0}  "
                            f"{part1}"
                        )

                    else:

                        messagebox.showwarning(
                            "Formato de Pasta Inválido",
                            f"O nome da pasta "
                            f"'{folder_full_name}' "
                            f"não está no formato esperado "
                            f"para renomeação de comprovante.\n\n"
                            f"Exemplo:\n"
                            f"'01 - Nome - OutroNome'\n\n"
                            f"Será utilizado o nome completo "
                            f"da pasta com o prefixo."
                        )

                        novo_nome_base = (
                            f"{prefixo}"
                            f"{folder_full_name}"
                        )

                # ==================================================
                # MONTA O NOME FINAL
                # ==================================================
                novo_nome = (
                    f"{novo_nome_base}"
                    f"{sufixo}"
                    f"{arquivo.suffix}"
                )

                destino = arquivo.with_name(
                    novo_nome
                )

                # ==================================================
                # Arquivo já possui o nome correto
                # ==================================================
                if destino == arquivo:

                    sucessos += 1
                    break

                # ==================================================
                # Nome ainda não existe
                # ==================================================
                if not destino.exists():

                    try:

                        arquivo.rename(destino)

                        sucessos += 1

                        break

                    except Exception as e:

                        erros.append(
                            f"{arquivo.name}: {e}"
                        )

                        break

                # ==================================================
                # Nome já existe
                # ==================================================
                contador += 1

        # ==========================================================
        # MENSAGEM FINAL
        # ==========================================================
        if erros:

            messagebox.showwarning(
                "Processo Concluído",
                f"Arquivos renomeados: {sucessos}\n\n"
                f"Erros encontrados:\n"
                + "\n".join(erros)
            )

        else:

            messagebox.showinfo(
                "Sucesso",
                f"{sucessos} arquivos foram "
                f"renomeados com sucesso!"
            )

        # ==========================================================
        # LIMPA SELEÇÃO
        # ==========================================================
        self.arquivos_selecionados.clear()

        self.btn_reclamacao.config(
            state=tk.DISABLED
        )

        self.btn_memorial.config(
            state=tk.DISABLED
        )

        self.btn_memorial_complementar.config(
            state=tk.DISABLED
        )

        self.btn_comprovante.config(
            state=tk.DISABLED
        )

        self.btn_comprovante_complementar.config(
            state=tk.DISABLED
        )

        self.btn_autorizacao.config(
            state=tk.DISABLED
        )

        self.btn_autorizacao_complementar.config(
            state=tk.DISABLED
        )

        self.btn_fatura.config(
            state=tk.DISABLED
        )

        # Atualiza a lista de arquivos
        self.carregar_arquivos()

    # ==========================================================
    # CRIAR SUBPASTAS - RECLAMAÇÃO
    # ==========================================================
    def criar_subpastas(self):

        self._criar_subpastas_com_lista(
            PASTAS_PADRAO,
            "Criação de Subpastas",
            mover_documentos_rec=True
        )

    # ==========================================================
    # CRIAR SUBPASTAS - REQUERIMENTO
    # ==========================================================
    def criar_subpastas_requerimento(self):

        self._criar_subpastas_com_lista(
            PASTAS_REQUERIMENTO,
            "Criação de Subpastas (Requerimento)"
        )

    # ==========================================================
    # CRIAR SUBPASTAS
    # ==========================================================
    def _criar_subpastas_com_lista(
        self,
        lista_subpastas,
        titulo_janela,
        mover_documentos_rec=False
    ):

        subpastas_criadas = []
        subpastas_existentes = []
        erros = []

        for nome_pasta in lista_subpastas:

            caminho_pasta = (
                self.base_dir / nome_pasta
            )

            # Verifica se já existe
            if (
                caminho_pasta.exists()
                and caminho_pasta.is_dir()
            ):

                subpastas_existentes.append(
                    nome_pasta
                )

            else:

                try:

                    caminho_pasta.mkdir(
                        exist_ok=True
                    )

                    subpastas_criadas.append(
                        nome_pasta
                    )

                except Exception as e:

                    erros.append(
                        f"Erro ao criar "
                        f"'{nome_pasta}': "
                        f"{str(e)}"
                    )

        documentos_movidos = 0

        if mover_documentos_rec:

            documentos_movidos, erros_movimentacao = (
                self._mover_documentos_rec()
            )
            erros.extend(erros_movimentacao)

        # ==========================================================
        # MONTAGEM DA MENSAGEM
        # ==========================================================
        mensagem = (
            "Processo de criação de "
            "subpastas concluído:\n"
        )

        if subpastas_criadas:

            mensagem += (
                f"\nCriadas: "
                f"{', '.join(subpastas_criadas)}"
            )

        if subpastas_existentes:

            mensagem += (
                f"\nJá existentes: "
                f"{', '.join(subpastas_existentes)}"
            )

        if mover_documentos_rec:

            mensagem += (
                f"\nDocumentos movidos: "
                f"{documentos_movidos}"
            )

        if erros:

            mensagem += (
                f"\nErros: "
                f"{', '.join(erros)}"
            )

            messagebox.showerror(
                f"Erro - {titulo_janela}",
                mensagem
            )

        else:

            messagebox.showinfo(
                titulo_janela,
                mensagem
            )

    def _mover_documentos_rec(self):

        pasta_reclamacao = self.base_dir / "RECLAMAÇÃO FORMAL"
        pasta_documentos = self.base_dir / "DOCUMENTOS RECEBIDOS"
        pasta_pagamento = self.base_dir / "PAGAMENTO"
        nome_pasta_atual = self.base_dir.name

        movidos = 0
        erros = []

        for arquivo in listar_arquivos(self.base_dir):

            nome_base = arquivo.stem.casefold()

            if (
                nome_base.startswith("fatura - ")
                or re.fullmatch(
                    rf"{re.escape(nome_pasta_atual)}(?:_\d+)?",
                    arquivo.stem,
                    flags=re.IGNORECASE
                )
            ):
                pasta_destino = pasta_reclamacao

            elif nome_base.startswith(
                ("memorial de cálculo - ", "memorial complem - ")
            ):
                pasta_destino = pasta_documentos

            elif nome_base.startswith(
                (
                    "comprov pgto - ",
                    "comprov complem - ",
                    "autorização pgto - ",
                    "autorização complem - ",
                )
            ):
                pasta_destino = pasta_pagamento

            else:
                continue

            destino = pasta_destino / arquivo.name

            if not pasta_destino.is_dir():
                erros.append(
                    f"{arquivo.name}: a pasta de destino "
                    f"'{pasta_destino.name}' não existe."
                )
                continue

            if destino.exists():
                erros.append(
                    f"{arquivo.name}: já existe um arquivo com "
                    f"esse nome em '{pasta_destino.name}'."
                )
                continue

            try:
                arquivo.rename(destino)
                movidos += 1
            except OSError as e:
                erros.append(
                    f"{arquivo.name}: não foi possível mover "
                    f"para '{pasta_destino.name}': {e}"
                )

        return movidos, erros


# ==============================================================
# INICIALIZAÇÃO
# ==============================================================

if __name__ == "__main__":

    root = tk.Tk()

    app = RenomeadorGUI(root)

    root.mainloop()
