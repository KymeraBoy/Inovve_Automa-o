import sys
import threading
import time
import tkinter as tk
from tkinter import ttk
from pathlib import Path
from tkinter import messagebox, filedialog


# ============================================================== #
# CONFIGURAÇÃO DE DIRETÓRIOS
# ============================================================== #
# Define o diretório de instalação (funciona tanto em .py quanto em .exe)
if getattr(sys, "frozen", False):
    DIRETORIO_INSTALACAO = Path(sys.executable).resolve().parent
else:
    DIRETORIO_INSTALACAO = Path(__file__).resolve().parent

# Adiciona a pasta "Scripts" ao sys.path para importar os módulos
SCRIPTS_DIR = DIRETORIO_INSTALACAO / "Scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

# Adiciona a pasta "Gabaritos Energisa" ao sys.path para importar os módulos
GABARITOS_DIR = DIRETORIO_INSTALACAO / "Gabaritos Energisa"
if str(GABARITOS_DIR) not in sys.path:
    sys.path.insert(0, str(GABARITOS_DIR))


# ============================================================== #
# IMPORTAÇÃO DOS MÓDULOS INTERNOS (Cropper e Texter)
# ============================================================== #
try:
    import Cropper
    from Cropper import cropper_orchestrator
    import Texter
    from Texter import texter_orchestrator
except ModuleNotFoundError:
    root_erro = tk.Tk()
    root_erro.withdraw()
    messagebox.showerror(
        "Erro de Dependência",
        f"Não foi possível encontrar a pasta 'Scripts' ou seus módulos em:\n{SCRIPTS_DIR}"
    )
    sys.exit()


# ============================================================== #
# SELEÇÃO DO DIRETÓRIO DE TRABALHO
# ============================================================== #
# Solicita ao usuário a pasta master onde estão/serão criadas as faturas
root_init = tk.Tk()
root_init.withdraw()
print("Aguardando usuário selecionar o Diretório de Trabalho (Dados)...")
pasta_selecionada = filedialog.askdirectory(
    title="Selecione a pasta master de Trabalho (Onde as pastas de Faturas serão lidas/criadas)"
)
if not pasta_selecionada:
    messagebox.showerror(
        "Erro",
        "É necessário selecionar um Diretório de Trabalho para prosseguir. O programa será encerrado."
    )
    sys.exit()
DIRETORIO_BASE = Path(pasta_selecionada).resolve()
root_init.destroy()


# ============================================================== #
# DEFINIÇÃO DOS CAMINHOS UTILIZADOS PELOS MÓDULOS
# ============================================================== #
PATH_FATURAS = DIRETORIO_BASE / "Faturas"
PATH_POPPLER = DIRETORIO_BASE / "Faturas_Poppler"

# Injeta os caminhos nos módulos Cropper e Texter
Cropper.PATH_FATURAS     = DIRETORIO_BASE / "Faturas"
Cropper.PATH_CROPPED     = DIRETORIO_BASE / "Faturas_Cropped"
Cropper.PATH_POPPLER     = DIRETORIO_BASE / "Faturas_Poppler"
Cropper.PATH_POPPLER_EXE = DIRETORIO_BASE / "poppler" / "Library" / "bin" / "pdftotext.exe"

Texter.PATH_POPPLER_PASTE   = DIRETORIO_BASE / "Faturas_Poppler"
Texter.PATH_TEXTER_PASTE    = DIRETORIO_BASE / "Faturas_Texter"
Texter.PATH_ANALAISER_PASTE = DIRETORIO_BASE / "Faturas_Analaiser"


# ============================================================== #
# CONSTANTES DA APLICAÇÃO
# ============================================================== #
CONCESSIONARIAS_DISPONIVEIS = ["NEOENERGIA", "ENEL", "ENERGISA"]

FLUXOS_DISPONIVEIS = {
    "cropper": "Apenas Cropper",
    "texter": "Apenas Texter",
    "completo": "Fluxo Completo"
}


# ============================================================== #
# FUNÇÃO PRINCIPAL (orquestração completa sem interface)
# ============================================================== #
def integralaiser_main(municipio_name: str, concessionaria_name: str):
    """Executa o fluxo completo (Cropper + Texter) sem interface gráfica."""
    print(f"Iniciando o processo Integralaiser para {municipio_name} ({concessionaria_name})...")
    cropper_orchestrator(municipio_name, concessionaria_name)
    texter_orchestrator(municipio_name, concessionaria_name)
    print("Processo Integralaiser concluído.")


# ============================================================== #
# INTERFACE GRÁFICA (GUI)
# ============================================================== #
class IntegralaiserGUI:
    """
    Interface principal do Integralaiser.

    Fluxo da interface:
      1. Usuário seleciona o MUNICÍPIO (Combobox).
      2. Usuário seleciona a CONCESSIONÁRIA (Radiobuttons).
      3. Usuário seleciona o FLUXO (Radiobuttons).
      4. Usuário clica em "EXECUTAR PROCESSO".
      5. A execução ocorre em uma thread separada para não travar a GUI.
    """

    def __init__(self, root):
        self.root = root
        self.root.title("Integralaiser")
        self.root.geometry("550x620")
        self.root.resizable(False, False)

        # ---- Frame principal com padding ----
        main_frame = tk.Frame(root, padx=30, pady=20)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # ---- Título ----
        tk.Label(main_frame, text="Integralaiser", font=("Arial", 16, "bold")).pack(pady=(0, 5))

        # ---- Feedback visual do diretório de trabalho ----
        lbl_dir = tk.Label(
            main_frame,
            text=f"Diretório de Dados: {DIRETORIO_BASE}",
            font=("Arial", 8), fg="#666", wraplength=480
        )
        lbl_dir.pack(pady=(0, 15))

        # ---------------------------------------------------------
        # 1) SELEÇÃO DE MUNICÍPIO
        # ---------------------------------------------------------
        tk.Label(
            main_frame, text="1. Selecione o Município:",
            font=("Arial", 10, "bold")
        ).pack(anchor=tk.W, pady=(10, 0))

        self.selected_municipio = tk.StringVar()
        self.municipio_combobox = ttk.Combobox(
            main_frame, textvariable=self.selected_municipio, state="readonly"
        )
        self.municipio_combobox.pack(fill=tk.X, pady=5)
        self._populate_municipios()
        self.municipio_combobox.bind("<<ComboboxSelected>>", self._update_status_display)

        # ---------------------------------------------------------
        # 2) SELEÇÃO DE CONCESSIONÁRIA (agora por Radiobuttons)
        # ---------------------------------------------------------
        tk.Label(
            main_frame, text="2. Selecione a Concessionária:",
            font=("Arial", 10, "bold")
        ).pack(anchor=tk.W, pady=(10, 0))

        self.selected_concessionaria = tk.StringVar()

        concessionaria_frame = tk.Frame(main_frame)
        concessionaria_frame.pack(fill=tk.X, pady=5)

        # Cria um radiobutton para cada concessionária disponível
        self.concessionaria_radiobuttons = []
        for concessionaria in CONCESSIONARIAS_DISPONIVEIS:
            rb = tk.Radiobutton(
                concessionaria_frame,
                text=concessionaria,
                variable=self.selected_concessionaria,
                value=concessionaria,
                command=self._update_status_display
            )
            rb.pack(anchor=tk.W)
            self.concessionaria_radiobuttons.append(rb)

        # Pré-seleciona a primeira concessionária da lista
        if CONCESSIONARIAS_DISPONIVEIS:
            self.selected_concessionaria.set(CONCESSIONARIAS_DISPONIVEIS[0])

        # ---------------------------------------------------------
        # 3) SELEÇÃO DE FLUXO (Radiobuttons)
        # ---------------------------------------------------------
        tk.Label(
            main_frame, text="3. Selecione o Fluxo Desejado:",
            font=("Arial", 10, "bold")
        ).pack(anchor=tk.W, pady=(10, 0))

        self.opcao_fluxo = tk.StringVar(value="completo")

        fluxo_frame = tk.Frame(main_frame)
        fluxo_frame.pack(fill=tk.X, pady=5)

        for fluxo_key, fluxo_label in FLUXOS_DISPONIVEIS.items():
            rb = tk.Radiobutton(
                fluxo_frame,
                text=fluxo_label,
                variable=self.opcao_fluxo,
                value=fluxo_key,
                command=self._update_status_display
            )
            rb.pack(anchor=tk.W)

        # ---------------------------------------------------------
        # BARRA DE PROGRESSO
        # ---------------------------------------------------------
        self.progress = ttk.Progressbar(main_frame, orient=tk.HORIZONTAL, mode='determinate')
        self.progress.pack(fill=tk.X, pady=(15, 0))

        # ---------------------------------------------------------
        # BOTÃO DE EXECUÇÃO
        # ---------------------------------------------------------
        self.btn_executar = tk.Button(
            main_frame, text="EXECUTAR PROCESSO",
            bg="#28a745", fg="white",
            font=("Arial", 11, "bold"), height=2,
            command=self.disparar_execucao
        )
        self.btn_executar.pack(fill=tk.X, pady=20)

        # ---------------------------------------------------------
        # DISPLAY DE STATUS
        # ---------------------------------------------------------
        self.status_var = tk.StringVar(value="Aguardando seleção...")
        self.status_lbl = tk.Label(
            main_frame, textvariable=self.status_var,
            font=("Arial", 10, "italic"), fg="#555",
            wraplength=480, justify=tk.LEFT
        )
        self.status_lbl.pack(anchor=tk.W, pady=(5, 0))

        self._update_status_display()

    # ==========================================================
    # POPULAÇÃO DINÂMICA DOS CAMPOS
    # ==========================================================
    def _populate_municipios(self):
        """Lê as pastas 'Faturas' e 'Faturas_Poppler' e preenche o Combobox."""
        municipios = set()

        if PATH_FATURAS.exists():
            for item in PATH_FATURAS.iterdir():
                if item.is_dir():
                    municipios.add(item.name)

        if PATH_POPPLER.exists():
            for item in PATH_POPPLER.iterdir():
                if item.is_dir():
                    name = item.name.replace("_Poppler", "")
                    municipios.add(name)

        municipios_list = sorted(list(municipios))

        if not municipios_list:
            self.municipio_combobox['values'] = ["Nenhum município encontrado"]
            self.municipio_combobox.set("Nenhum município encontrado")
            self.municipio_combobox.config(state="disabled")
            messagebox.showwarning(
                "Aviso",
                "Nenhum diretório de município encontrado nas pastas 'Faturas' ou "
                "'Faturas_Poppler' do diretório selecionado."
            )
        else:
            self.municipio_combobox.config(state="readonly")
            self.municipio_combobox['values'] = municipios_list
            self.municipio_combobox.set(municipios_list[0])

    # ==========================================================
    # ATUALIZAÇÃO DE STATUS
    # ==========================================================
    def atualizar_status(self, msg):
        """Atualiza o rótulo de status e força o redraw da interface."""
        self.status_var.set(f"Status: {msg}")
        self.root.update_idletasks()

    def _update_status_display(self, event=None):
        """Exibe um resumo das seleções atuais para o usuário."""
        municipio = self.selected_municipio.get()
        concessionaria = self.selected_concessionaria.get()
        fluxo = self.opcao_fluxo.get()

        fluxo_display = FLUXOS_DISPONIVEIS.get(fluxo, "Desconhecido")

        status_msg = (
            f"Município: {municipio}\n"
            f"Concessionária: {concessionaria}\n"
            f"Fluxo: {fluxo_display}\n"
            f"Status: Pronto para iniciar."
        )
        self.status_var.set(status_msg)

    # ==========================================================
    # DISPARO DA EXECUÇÃO
    # ==========================================================
    def disparar_execucao(self):
        """Valida as seleções e inicia a execução em uma thread separada."""
        self.btn_executar.config(state=tk.DISABLED)
        self.atualizar_status("Validando seleções...")

        municipio_selecionado       = self.selected_municipio.get()
        concessionaria_selecionada  = self.selected_concessionaria.get()

        # Validação do município
        if not municipio_selecionado or municipio_selecionado == "Nenhum município encontrado":
            messagebox.showwarning("Erro de Seleção", "Por favor, selecione um município válido.")
            self.btn_executar.config(state=tk.NORMAL)
            self.atualizar_status("Seleção de município pendente.")
            return

        # Validação da concessionária
        if not concessionaria_selecionada:
            messagebox.showwarning("Erro de Seleção", "Por favor, selecione uma concessionária.")
            self.btn_executar.config(state=tk.NORMAL)
            self.atualizar_status("Seleção de concessionária pendente.")
            return

        # Inicia a thread de processamento (daemon para encerrar junto com a GUI)
        threading.Thread(
            target=self.thread_processamento,
            args=(municipio_selecionado, concessionaria_selecionada),
            daemon=True
        ).start()

    # ==========================================================
    # CALLBACK DE PROGRESSO (chamado pelos orquestradores)
    # ==========================================================
    def _update_progress_callback(self, current, total, message=None):
        """Atualiza a barra de progresso e o status a partir da thread de processamento."""
        self.root.after(0, lambda: self.progress.config(maximum=total if total > 0 else 1))
        self.root.after(0, lambda: self.progress.config(value=current))
        if message:
            self.root.after(0, lambda: self.atualizar_status(message))

    # ==========================================================
    # THREAD DE PROCESSAMENTO
    # ==========================================================
    def thread_processamento(self, municipio_name: str, concessionaria_name: str):
        """
        Executa o fluxo escolhido (Cropper, Texter ou Completo) em background.
        Ao final, reativa o botão de execução e exibe um resumo dos tempos.
        """
        escolha = self.opcao_fluxo.get()
        start_total = time.time()

        try:
            resumo_tempos = ""

            # ----- Fluxo: apenas Cropper -----
            if escolha == "cropper":
                self.atualizar_status(
                    f"Executando Cropper para {municipio_name} ({concessionaria_name})..."
                )
                start_p = time.time()
                cropper_orchestrator(
                    municipio_name, concessionaria_name, GABARITOS_DIR,
                    progress_callback=self._update_progress_callback
                )
                dur = time.time() - start_p
                resumo_tempos = f"Tempo Cropper: {dur:.2f}s"

            # ----- Fluxo: apenas Texter -----
            elif escolha == "texter":
                self.atualizar_status(
                    f"Executando Texter para {municipio_name} ({concessionaria_name})..."
                )
                start_p = time.time()
                texter_orchestrator(
                    municipio_name, concessionaria_name,
                    progress_callback=self._update_progress_callback
                )
                dur = time.time() - start_p
                resumo_tempos = f"Tempo Texter: {dur:.2f}s"

            # ----- Fluxo: Completo (Cropper + Texter) -----
            else:
                self.atualizar_status(
                    f"Executando Fluxo Completo para {municipio_name} ({concessionaria_name})..."
                )

                self._update_progress_callback(0, 100, "Executando Etapa 1/2: Cropper...")
                start_c = time.time()
                cropper_orchestrator(
                    municipio_name, concessionaria_name, GABARITOS_DIR,
                    progress_callback=self._update_progress_callback
                )
                dur_c = time.time() - start_c

                self._update_progress_callback(0, 100, "Executando Etapa 2/2: Texter...")
                start_t = time.time()
                texter_orchestrator(
                    municipio_name, concessionaria_name,
                    progress_callback=self._update_progress_callback
                )
                dur_t = time.time() - start_t

                resumo_tempos = f"Cropper: {dur_c:.2f}s | Texter: {dur_t:.2f}s"

            # ----- Conclusão -----
            total_dur = time.time() - start_total
            self.atualizar_status(f"Concluído! Total: {total_dur:.2f}s\n{resumo_tempos}")
            messagebox.showinfo(
                "Sucesso",
                f"O processamento foi finalizado com sucesso.\n\n"
                f"{resumo_tempos}\n"
                f"Tempo Total Acumulado: {total_dur:.2f}s"
            )

        except Exception as e:
            self.atualizar_status(f"Erro na execução: {e}")
            messagebox.showerror("Erro", f"Ocorreu uma falha durante o processo:\n{e}")

        finally:
            # Restaura a barra de progresso e reativa o botão
            self.root.after(0, lambda: self.progress.config(value=0, maximum=100))
            self.root.after(0, lambda: self.btn_executar.config(state=tk.NORMAL))


# ============================================================== #
# PONTO DE ENTRADA
# ============================================================== #
if __name__ == "__main__":
    root = tk.Tk()
    app = IntegralaiserGUI(root)
    root.mainloop()