import hashlib
import os
import shutil
from pathlib import Path
from collections import defaultdict

PASTA_DUPLICATAS = "DUPLICATAS"
EXTENSOES_SUPORTADAS = {".pdf", ".docx", ".xlsx"}

def calcular_hash(caminho_arquivo, tamanho_bloco=8192):
    """Calcula o hash SHA-256 do conteúdo do arquivo."""
    hash_sha256 = hashlib.sha256()
    try:
        with open(caminho_arquivo, "rb") as f:
            for bloco in iter(lambda: f.read(tamanho_bloco), b""):
                hash_sha256.update(bloco)
        return hash_sha256.hexdigest()
    except Exception as e:
        print(f"⚠️  Erro ao ler '{caminho_arquivo}': {e}")
        return None

def gerar_nome_unico(destino, nome_base, extensao):
    """Evita sobrescrever arquivos já existentes na pasta DUPLICATAS."""
    candidato = destino / f"{nome_base}{extensao}"
    contador = 1
    while candidato.exists():
        candidato = destino / f"{nome_base} ({contador}){extensao}"
        contador += 1
    return candidato

def mover_duplicados(pasta):
    pasta = Path(pasta)
    pasta_dup = pasta / PASTA_DUPLICATAS

    arquivos = [
        f for f in pasta.iterdir()
        if f.is_file() and f.suffix.lower() in EXTENSOES_SUPORTADAS
    ]

    if not arquivos:
        print("📂 Nenhum arquivo PDF, DOCX ou XLSX encontrado nesta pasta.")
        return

    print(f"🔍 Analisando {len(arquivos)} arquivo(s) PDF, DOCX ou XLSX...\n")

    # Agrupa por hash de conteúdo
    grupos = defaultdict(list)
    for arquivo in arquivos:
        h = calcular_hash(arquivo)
        if h:
            grupos[h].append(arquivo)

    # Filtra apenas grupos com duplicatas
    duplicados = {h: arquivos for h, arquivos in grupos.items() if len(arquivos) > 1}

    if not duplicados:
        print("✅ Nenhum arquivo duplicado encontrado. Nada foi movido.")
        return

    # Cria a subpasta DUPLICATAS somente se houver algo para mover
    pasta_dup.mkdir(exist_ok=True)

    total_movidos = 0
    total_grupos = len(duplicados)

    print("=" * 60)
    print(f"🔁 {total_grupos} GRUPO(S) DE ARQUIVOS DUPLICADOS ENCONTRADOS")
    print("=" * 60)

    for i, (h, arquivos) in enumerate(duplicados.items(), start=1):
        # Ordena para manter o primeiro (por nome) como "original"
        arquivos.sort(key=lambda a: a.name.lower())
        manter = arquivos[0]
        mover = arquivos[1:]

        print(f"\n📌 Grupo {i} — hash {h[:16]}... ({len(arquivos)} arquivos)")
        print(f"   ✅ Mantido na pasta original: {manter.name}")

        for arq in mover:
            # Se o arquivo já estiver em DUPLICATAS (execução repetida), ignora
            if arq.parent == pasta_dup:
                print(f"   ↪️  Já estava em DUPLICATAS: {arq.name}")
                continue

            destino = gerar_nome_unico(pasta_dup, arq.stem, arq.suffix)
            try:
                shutil.move(str(arq), str(destino))
                print(f"   ➡️  Movido: {arq.name}  →  {PASTA_DUPLICATAS}/{destino.name}")
                total_movidos += 1
            except Exception as e:
                print(f"   ❌ Falha ao mover '{arq.name}': {e}")

    print("\n" + "=" * 60)
    print(f"✔️  Concluído: {total_movidos} arquivo(s) movido(s) para '{PASTA_DUPLICATAS}'.")
    print("=" * 60)

if __name__ == "__main__":
    pasta_atual = os.path.dirname(os.path.abspath(__file__))
    print(f"📁 Pasta analisada: {pasta_atual}\n")
    mover_duplicados(pasta_atual)

    # Aguarda o usuário pressionar Enter para finalizar
    input("\n⏎ Pressione ENTER para finalizar...")