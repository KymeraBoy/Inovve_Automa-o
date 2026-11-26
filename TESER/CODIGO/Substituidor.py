import re
from pathlib import Path


def substituir_comandos_tex(caminho_arquivo):
    caminho = Path(caminho_arquivo)

    if not caminho.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {caminho}")

    if caminho.suffix.lower() != ".tex":
        raise ValueError("O arquivo informado não possui extensão .tex")

    # Mapeamento: comando LaTeX -> texto de substituição
    substituicoes = {
        r"\unidadeConsumidora{}": "<<UNIDADE CONSUMIDORA>>",
        r"\nomeConcessionaria{}": "<<NOME DA CONCESSIONÁRIA>>",
        r"\cnpjConcessionaria{}": "<<CNPJ DA CONCESSIONÁRIA>>",
        r"\nomeMunicipioMaisculo{}": r"\MakeUppercase{<<NOME DO MUNICÍPIO>>}",
        r"\nomeEstado{}": "<<NOME DO ESTADO>>",
        r"\cnpjMunicipio{}": "<<CNPJ DA PREFEITURA>>",
        r"\sedePrefeitura{}": "<<SEDE DA PREFEITURA>>",
        r"\generoPrefeitura{}": "<<GENERO DO REPRESENTANTE>>",
        r"\nomePrefeito{}": "<<NOME DO REPRESENTANTE>>",
        r"\siglaEstado{}": "<<SIGLA DO ESTADO>>",
        r"\nomeMunicipio{}": "<<NOME DO MUNICÍPIO>>",
        r"\tituloDocumento{}": "<<TESE>>",
        r"\presidenteConcessionaria{}": "<<PRESIDENTE DA CONCESSIONÁRIA>>",
    }

    # Lê o arquivo
    conteudo = caminho.read_text(encoding="utf-8")

    # Faz as substituições
    for origem, destino in substituicoes.items():
        conteudo = conteudo.replace(origem, destino)

    # Salva o resultado em um novo arquivo
    novo_caminho = caminho.with_name(
        f"{caminho.stem}_substituido{caminho.suffix}"
    )

    novo_caminho.write_text(conteudo, encoding="utf-8")

    print(f"Arquivo processado com sucesso!")
    print(f"Entrada: {caminho}")
    print(f"Saída:   {novo_caminho}")


if __name__ == "__main__":
    endereco = input("Digite o endereço do arquivo .tex: ").strip()

    try:
        substituir_comandos_tex(endereco)
    except Exception as erro:
        print(f"Erro: {erro}")
