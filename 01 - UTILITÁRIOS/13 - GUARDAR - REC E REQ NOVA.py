import os
import shutil
from pathlib import Path

# Configuração por tipo de PDF (baseado no prefixo do nome)
CONFIG_POR_PREFIXO = {
    "REC": {
        "subpastas": ["ANEEL", "RECLAMAÇÃO FORMAL", "E-MAILS", "DOCUMENTOS RECEBIDOS", "PAGAMENTO"],
        "pasta_destino_pdf": "RECLAMAÇÃO FORMAL",
    },
    "REQ": {
        "subpastas": ["ANEEL", "REQUERIMENTO FORMAL", "E-MAILS", "DOCUMENTOS RECEBIDOS"],
        "pasta_destino_pdf": "REQUERIMENTO FORMAL",
    },
}


def obter_config(nome_arquivo: str):
    """Retorna a config com base no prefixo (case-insensitive)."""
    prefixo = nome_arquivo[:3].upper()
    return CONFIG_POR_PREFIXO.get(prefixo)


def organizar_pdfs():
    pasta_atual = Path(__file__).resolve().parent
    print(f"📂 Pasta analisada: {pasta_atual}\n")

    pdfs = [
        f for f in pasta_atual.iterdir()
        if f.is_file() and f.suffix.lower() == ".pdf"
    ]

    if not pdfs:
        print("⚠️  Nenhum PDF encontrado.")
        print("Verifique se:")
        print("  - Os arquivos realmente terminam em .pdf")
        print("  - Eles estão soltos na pasta, e não dentro de subpastas")
        print(f"  - A pasta correta é: {pasta_atual}")
        return

    print(f"✅ Encontrados {len(pdfs)} PDF(s). Iniciando organização...\n")

    for pdf in pdfs:
        config = obter_config(pdf.name)

        if config is None:
            print(f"⏭️  '{pdf.name}' ignorado (prefixo não é REC nem REQ).")
            continue

        nome_base = pdf.stem
        pasta_destino = pasta_atual / nome_base

        try:
            pasta_destino.mkdir(exist_ok=True)

            for sub in config["subpastas"]:
                (pasta_destino / sub).mkdir(exist_ok=True)

            destino_pdf = pasta_destino / config["pasta_destino_pdf"] / pdf.name

            if destino_pdf.exists():
                print(f"⚠️  Já existe '{destino_pdf.name}' em '{nome_base}/{config['pasta_destino_pdf']}'. Pulando.")
                continue

            shutil.move(str(pdf), str(destino_pdf))
            print(f"✅ '{pdf.name}' → '{nome_base}/{config['pasta_destino_pdf']}/'")

        except Exception as e:
            print(f"❌ Erro ao processar '{pdf.name}': {e}")

    print("\nConcluído!")


if __name__ == "__main__":
    organizar_pdfs()