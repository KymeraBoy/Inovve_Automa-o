import os
import shutil
from pathlib import Path

def mover_arquivos_para_filhas(pasta_raiz):
    """
    Move todos os arquivos de subpastas netas/bisnetas/etc. para as pastas filhas
    (subpastas de primeiro nível) da pasta raiz.
    """
    pasta_raiz = Path(pasta_raiz)
    
    if not pasta_raiz.is_dir():
        print(f"Erro: '{pasta_raiz}' não é um diretório válido.")
        return
    
    # Itera sobre cada pasta filha (subpastas de primeiro nível)
    for pasta_filha in pasta_raiz.iterdir():
        if not pasta_filha.is_dir():
            continue
        
        print(f"\nProcessando pasta filha: {pasta_filha.name}")
        
        # Percorre recursivamente todas as subpastas da pasta filha (netas, bisnetas, etc.)
        # de baixo para cima (bottom-up) para evitar conflitos ao mover
        for dirpath, dirnames, filenames in os.walk(pasta_filha, topdown=False):
            dirpath = Path(dirpath)
            
            # Pula a própria pasta filha (só processamos as subpastas dela)
            if dirpath == pasta_filha:
                continue
            
            # Move cada arquivo encontrado para a pasta filha
            for arquivo in filenames:
                origem = dirpath / arquivo
                destino = pasta_filha / arquivo
                
                # Evita sobrescrever arquivos com o mesmo nome
                if destino.exists():
                    contador = 1
                    nome_base = destino.stem
                    extensao = destino.suffix
                    while destino.exists():
                        destino = pasta_filha / f"{nome_base}_{contador}{extensao}"
                        contador += 1
                
                try:
                    shutil.move(str(origem), str(destino))
                    print(f"  Movido: {origem.relative_to(pasta_raiz)} -> {destino.name}")
                except Exception as e:
                    print(f"  Erro ao mover {origem}: {e}")
            
            # Remove a subpasta se estiver vazia após mover os arquivos
            try:
                dirpath.rmdir()
                print(f"  Pasta vazia removida: {dirpath.relative_to(pasta_raiz)}")
            except OSError:
                # Pasta não está vazia (pode conter subpastas que não puderam ser removidas)
                pass

if __name__ == "__main__":
    # Usa a pasta onde o script está localizado
    pasta_script = Path(__file__).parent.resolve()
    
    print(f"Pasta raiz: {pasta_script}")
    print("=" * 60)
    
    confirmacao = input("Deseja continuar? (s/n): ").strip().lower()
    if confirmacao == 's':
        mover_arquivos_para_filhas(pasta_script)
        print("\n" + "=" * 60)
        print("Concluído!")
    else:
        print("Operação cancelada.")