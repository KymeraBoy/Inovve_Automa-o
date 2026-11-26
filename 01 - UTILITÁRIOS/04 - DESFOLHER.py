import os
import shutil
import sys


def _get_base_dir() -> str:
    # Se estiver empacotado em .exe (PyInstaller),
    # utiliza a pasta onde o executável está localizado.
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))

    return os.path.dirname(os.path.abspath(__file__))


def desfolhar_pasta(caminho_principal, arquivo_em_execucao=None):
    caminho_principal = os.path.abspath(caminho_principal)

    arquivo_exec_norm = (
        os.path.normcase(os.path.abspath(arquivo_em_execucao))
        if arquivo_em_execucao
        else None
    )

    # Percorre de baixo para cima para permitir remover
    # subpastas depois de processar seus arquivos.
    for raiz, dirs, arquivos in os.walk(caminho_principal, topdown=False):

        # Move os arquivos para a pasta principal.
        for arquivo in arquivos:
            caminho_origem = os.path.join(raiz, arquivo)
            caminho_destino = os.path.join(caminho_principal, arquivo)

            origem_norm = os.path.normcase(os.path.abspath(caminho_origem))
            destino_norm = os.path.normcase(os.path.abspath(caminho_destino))

            # Não move o próprio script ou executável.
            if arquivo_exec_norm and origem_norm == arquivo_exec_norm:
                continue

            # Ignora arquivos que já estão na pasta principal.
            if origem_norm == destino_norm:
                continue

            # Evita sobrescrever arquivos com nomes iguais.
            if os.path.exists(caminho_destino):
                nome, ext = os.path.splitext(arquivo)
                contador = 1

                while True:
                    novo_nome = f"{nome}_{contador}{ext}"
                    caminho_destino = os.path.join(
                        caminho_principal, novo_nome
                    )

                    if not os.path.exists(caminho_destino):
                        break

                    contador += 1

            # Move o arquivo.
            shutil.move(caminho_origem, caminho_destino)
            print(f"Movido: {caminho_origem} -> {caminho_destino}")

        # Exclui a pasta se estiver vazia, preservando a principal.
        if os.path.normcase(os.path.abspath(raiz)) != os.path.normcase(
            caminho_principal
        ):
            try:
                os.rmdir(raiz)
                print(f"Pasta vazia removida: {raiz}")
            except OSError:
                # A pasta não está vazia ou não pode ser removida.
                pass


if __name__ == "__main__":
    pasta = _get_base_dir()

    arquivo_em_execucao = (
        sys.executable
        if getattr(sys, "frozen", False)
        else __file__
    )

    desfolhar_pasta(
        pasta,
        arquivo_em_execucao=arquivo_em_execucao
    )

    print("Processo concluído!")