import os
import re
import shutil
from pathlib import Path
from collections import defaultdict

try:
    from pypdf import PdfWriter, PdfReader
except ImportError:
    try:
        from PyPDF2 import PdfWriter, PdfReader
    except ImportError:
        print("❌ Biblioteca necessária não encontrada.")
        print("   Instale com: pip install pypdf")
        input("\n⏎ Pressione ENTER para finalizar...")
        raise SystemExit(1)

PASTA_UNIFICADAS = "UNIFICADAS"

# Captura o nome base e o sufixo numérico opcional (_2, _3, ...)
# Exemplos:
#   "FATURA 1.pdf"    -> base="FATURA 1",     sufixo=None
#   "FATURA 1_2.pdf"  -> base="FATURA 1",     sufixo=2
#   "FATURA 1_3.pdf"  -> base="FATURA 1",     sufixo=3
PADRAO = re.compile(r"^(?P<base>.+?)(?:_(?P<sufixo>\d+))?$", re.IGNORECASE)

def analisar_nome(nome_arquivo):
    """Separa o nome base do sufixo numérico."""
    stem = Path(nome_arquivo).stem
    m = PADRAO.match(stem)
    if not m:
        return stem, None
    base = m.group("base").strip()
    sufixo = m.group("sufixo")
    return base, int(sufixo) if sufixo is not None else None

def gerar_nome_unico(destino, nome_base, extensao):
    """Evita sobrescrever arquivos existentes na pasta UNIFICADAS."""
    candidato = destino / f"{nome_base}{extensao}"
    contador = 1
    while candidato.exists():
        candidato = destino / f"{nome_base} ({contador}){extensao}"
        contador += 1
    return candidato

def unificar_faturas(pasta):
    pasta = Path(pasta)
    pasta_unif = pasta / PASTA_UNIFICADAS

    pdfs = [f for f in pasta.iterdir() if f.is_file() and f.suffix.lower() == ".pdf"]

    if not pdfs:
        print("📂 Nenhum arquivo PDF encontrado nesta pasta.")
        return

    print(f"🔍 Analisando {len(pdfs)} arquivo(s) PDF...\n")

    # Agrupa por nome base
    grupos = defaultdict(list)
    for pdf in pdfs:
        base, sufixo = analisar_nome(pdf.name)
        grupos[base].append((sufixo, pdf))

    # Considera apenas grupos com mais de 1 arquivo
    grupos_multi = {b: itens for b, itens in grupos.items() if len(itens) > 1}

    if not grupos_multi:
        print("✅ Nenhuma fatura com múltiplas páginas encontrada. Nada a unificar.")
        return

    pasta_unif.mkdir(exist_ok=True)

    total_unificados = 0
    total_movidos = 0

    print("=" * 60)
    print(f"🔁 {len(grupos_multi)} GRUPO(S) DE FATURAS MULTIPÁGINA ENCONTRADOS")
    print("=" * 60)

    for base, itens in grupos_multi.items():
        # Ordena: arquivo sem sufixo primeiro, depois pelos números (1, 2, 3...)
        itens.sort(key=lambda x: (x[0] is not None, x[0] if x[0] is not None else 0))
        arquivos = [arq for _, arq in itens]

        print(f"\n📌 Grupo: '{base}' — {len(arquivos)} página(s)")

        # Verifica se todas as partes ainda existem na pasta original
        partes_ok = [a for a in arquivos if a.parent == pasta]
        if len(partes_ok) != len(arquivos):
            print(f"   ⚠️  Algumas partes já foram movidas. Pulando grupo.")
            continue

        # Monta o PDF unificado em memória
        escritor = PdfWriter()
        try:
            for arq in arquivos:
                leitor = PdfReader(str(arq))
                for pagina in leitor.pages:
                    escritor.add_page(pagina)
            # Nome do PDF final = nome base
            nome_saida = pasta / f"{base}.pdf"
            if nome_saida.exists() and nome_saida not in arquivos:
                # Já existe um PDF com o nome base que não faz parte do grupo
                nome_saida = gerar_nome_unico(pasta, base, ".pdf")
            with open(nome_saida, "wb") as f_out:
                escritor.write(f_out)
        except Exception as e:
            print(f"   ❌ Erro ao montar PDF unificado: {e}")
            continue
        finally:
            escritor.close()

        print(f"   ✅ PDF unificado criado: {nome_saida.name}")
        total_unificados += 1

        # Move as partes para UNIFICADAS
        for arq in arquivos:
            if arq == nome_saida:
                # Caso o próprio arquivo base já fosse o resultado (não deve ocorrer)
                continue
            destino = gerar_nome_unico(pasta_unif, arq.stem, arq.suffix)
            try:
                shutil.move(str(arq), str(destino))
                print(f"   ➡️  Movido: {arq.name}  →  {PASTA_UNIFICADAS}/{destino.name}")
                total_movidos += 1
            except Exception as e:
                print(f"   ❌ Falha ao mover '{arq.name}': {e}")

    print("\n" + "=" * 60)
    print(f"✔️  Concluído: {total_unificados} fatura(s) unificada(s), {total_movidos} parte(s) movida(s).")
    print("=" * 60)

if __name__ == "__main__":
    pasta_atual = os.path.dirname(os.path.abspath(__file__))
    print(f"📁 Pasta analisada: {pasta_atual}\n")
    unificar_faturas(pasta_atual)

    # Aguarda o usuário pressionar Enter para finalizar
    input("\n⏎ Pressione ENTER para finalizar...")