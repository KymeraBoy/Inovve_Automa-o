import pymupdf
import sys
import os
from datetime import datetime


# ============================================================
#  CONFIGURAÇÕES
# ============================================================

# Lista de bboxes candidatas para a MESMA informação.
# O script tenta na ordem, e usa a primeira que encontrar.
# Cada item é uma tupla: (apelido, bbox, pagina_alvo)
#
# - "apelido": só para identificar no relatório (ex: "layout_A")
# - "bbox": (x0, y0, x1, y1) em pontos
# - "pagina_alvo": índice 0-based da página onde procurar

BBOXES_CANDIDATAS = [
    ("layout_A", (236.6, 188.8, 504.3, 198.0), 0),
    ("layout_B1", (362.6, 180.3, 415.1, 192.4), 0),
    ("layout_B2", (362.6, 180.3, 409.4, 192.4), 0),    
    ("layout_B3", (362.6, 180.3, 420.9, 192.4), 0),
    ("layout_B4", (362.6, 180.3, 419.7, 192.4), 0),
    ("layout_C", (51.6, 146.2, 503.2, 163.6), 3),
    # Adicione mais conforme descobrir novos layouts
]

TOLERANCIA = 0.5   # tolerância em pontos para comparar coordenadas


# ============================================================
#  FUNÇÕES
# ============================================================

def bbox_bate(bbox, alvo, tol=TOLERANCIA):
    """Verifica se uma bbox está dentro da tolerância da bbox alvo."""
    return all(abs(bbox[i] - alvo[i]) <= tol for i in range(4))


def extrair_span_00(pagina, bbox_alvo, tol=TOLERANCIA):
    """
    Procura na página um bloco cuja bbox bate com a alvo.
    Retorna o texto do Span 0 da Linha 0, ou None.
    """
    blocos = pagina.get_text("dict")["blocks"]
    
    for bloco in blocos:
        if bloco.get("type") != 0:
            continue
        
        if bbox_bate(bloco["bbox"], bbox_alvo, tol):
            linhas = bloco.get("lines", [])
            if not linhas:
                continue
            spans = linhas[0].get("spans", [])
            if not spans:
                continue
            return spans[0].get("text", "").strip()
    
    return None


def tentar_todas_bboxes(doc, candidatas, tol=TOLERANCIA):
    """
    Tenta cada bbox candidata, na ordem.
    Retorna (texto, apelido_bbox) da PRIMEIRA que encontrar,
    ou (None, None) se nenhuma funcionar.
    """
    for apelido, bbox, pag_idx in candidatas:
        if pag_idx >= doc.page_count:
            continue  # esse PDF não tem essa página
        
        pagina = doc[pag_idx]
        texto = extrair_span_00(pagina, bbox, tol)
        
        if texto is not None and texto != "":
            return texto, apelido
    
    return None, None


def listar_pdfs(pasta):
    """Retorna lista de caminhos de PDFs, incluindo subpastas."""
    pdfs = []
    for raiz, _, arquivos in os.walk(pasta):
        for nome in arquivos:
            if nome.lower().endswith(".pdf"):
                pdfs.append(os.path.join(raiz, nome))
    return sorted(pdfs)


# ============================================================
#  MAIN
# ============================================================

def main():
    if len(sys.argv) > 1:
        pasta = sys.argv[1]
    else:
        pasta = input("📁 Caminho da pasta com os PDFs: ").strip().strip('"').strip("'")
    
    if not os.path.isdir(pasta):
        print(f"❌ Pasta não encontrada: {pasta}")
        return
    
    print("🔍 Procurando PDFs...")
    pdfs = listar_pdfs(pasta)
    
    if not pdfs:
        print("❌ Nenhum PDF encontrado.")
        return
    
    print(f"📄 {len(pdfs)} PDF(s) encontrado(s). Processando...\n")
    
    # Arquivo de saída no mesmo diretório do script
    diretorio_script = os.path.dirname(os.path.abspath(__file__))
    nome_saida = f"resultado_bboxes_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
    caminho_saida = os.path.join(diretorio_script, nome_saida)
    
    # Estatísticas
    encontrados = 0
    nao_encontrados = 0
    erros = 0
    
    contagem_por_bbox = {apelido: 0 for apelido, _, _ in BBOXES_CANDIDATAS}
    
    lista_nao_encontrados = []
    lista_erros = []
    
    with open(caminho_saida, "w", encoding="utf-8") as saida:
        # Cabeçalho
        saida.write("=" * 70 + "\n")
        saida.write("RESULTADO DA EXTRAÇÃO POR MÚLTIPLAS BBOXES\n")
        saida.write("=" * 70 + "\n")
        saida.write(f"Pasta analisada : {pasta}\n")
        saida.write(f"Data da análise : {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n")
        saida.write(f"Total de PDFs   : {len(pdfs)}\n")
        saida.write(f"Tolerância      : ±{TOLERANCIA} pts\n")
        saida.write(f"BBoxes candidatas: {len(BBOXES_CANDIDATAS)}\n")
        for apelido, bbox, pag in BBOXES_CANDIDATAS:
            saida.write(f"  - {apelido:10s} bbox={bbox}  página={pag + 1}\n")
        saida.write("\n")
        saida.write("Formato: <valor extraído>  ←  <nome do pdf>  [<bbox usada>]\n")
        saida.write("=" * 70 + "\n\n")
        
        # Processa cada PDF
        for i, caminho_pdf in enumerate(pdfs, start=1):
            nome_pdf = os.path.basename(caminho_pdf)
            
            try:
                doc = pymupdf.open(caminho_pdf)
                
                texto, apelido = tentar_todas_bboxes(doc, BBOXES_CANDIDATAS)
                doc.close()
                
                if texto is None:
                    lista_nao_encontrados.append(nome_pdf)
                    nao_encontrados += 1
                else:
                    saida.write(f"{texto}  ←  {nome_pdf}  [{apelido}]\n")
                    encontrados += 1
                    contagem_por_bbox[apelido] += 1
            
            except Exception as e:
                lista_erros.append((nome_pdf, str(e)))
                erros += 1
            
            if i % 100 == 0:
                print(f"  ... {i}/{len(pdfs)} processados")
        
        # Resumo final
        saida.write("\n")
        saida.write("=" * 70 + "\n")
        saida.write("📊 RESUMO GERAL\n")
        saida.write("=" * 70 + "\n")
        saida.write(f"  ✅ Encontrados      : {encontrados}\n")
        saida.write(f"  ⚠️  Não encontrados : {nao_encontrados}\n")
        saida.write(f"  ❌ Erros            : {erros}\n")
        saida.write(f"  📄 Total            : {len(pdfs)}\n")
        
        # Distribuição por bbox
        saida.write("\n")
        saida.write("=" * 70 + "\n")
        saida.write("📐 DISTRIBUIÇÃO POR BBOX\n")
        saida.write("=" * 70 + "\n")
        for apelido, _, _ in BBOXES_CANDIDATAS:
            qtd = contagem_por_bbox[apelido]
            pct = (qtd / encontrados * 100) if encontrados else 0
            saida.write(f"  {apelido:10s} : {qtd:5d}  ({pct:5.1f}% dos encontrados)\n")
        
        # Lista de não encontrados
        if lista_nao_encontrados:
            saida.write("\n")
            saida.write("=" * 70 + "\n")
            saida.write("⚠️  PDFs SEM NENHUMA DAS BBOXES\n")
            saida.write("=" * 70 + "\n")
            for nome in lista_nao_encontrados:
                saida.write(f"  - {nome}\n")
        
        # Lista de erros
        if lista_erros:
            saida.write("\n")
            saida.write("=" * 70 + "\n")
            saida.write("❌ PDFs COM ERRO\n")
            saida.write("=" * 70 + "\n")
            for nome, motivo in lista_erros:
                saida.write(f"  - {nome}  ({motivo})\n")
    
    # Saída no terminal
    print()
    print("=" * 70)
    print(f"✅ Encontrados      : {encontrados}")
    print(f"⚠️  Não encontrados : {nao_encontrados}")
    print(f"❌ Erros            : {erros}")
    print(f"📄 Total            : {len(pdfs)}")
    print("=" * 70)
    print("📐 Distribuição por bbox:")
    for apelido, _, _ in BBOXES_CANDIDATAS:
        print(f"   {apelido:10s} : {contagem_por_bbox[apelido]}")
    print("=" * 70)
    print(f"📝 Resultado salvo em: {caminho_saida}")


if __name__ == "__main__":
    main()