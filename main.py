from dados import colunasFiltradas, dataIndex
import os
import time
import pandas as pd
from utils import *
from mysqlFunc import *

def selecionarCSVs(dir):
    arquivosCSVs = []

    for arquivo in os.listdir(dir):
        if arquivo.endswith('.csv'):
            caminhoCompleto = os.path.join(dir, arquivo)
            arquivosCSVs.append(caminhoCompleto)

    return arquivosCSVs


def transformarDados(fragmento, nulo=False, **filtros):
    """
    Ele ignora Nulos, se quiser nulos usar nulo=True
    """
    # 1. Use 'fragmento.index' instead of 'df_chunk'
    mascara = pd.Series(True, index=fragmento.index)
    
    for coluna, condicao in filtros.items():
        # Safety check: skip if the chunk doesn't have this column
        if coluna not in fragmento.columns:
            continue
            
        # 2. Check if it's a tuple BEFORE trying to unpack it
        if isinstance(condicao, tuple):
            operacao = condicao[0]
            valor = condicao[1]
            
            if nulo:
                cond = operacoesUtils(operacao, coluna, fragmento[coluna], valor, fragmento) | fragmento[coluna].isna()
            else:
                cond = operacoesUtils(operacao, coluna, fragmento[coluna], valor, fragmento)
        else:
            # It's a direct equality check (e.g., CS_SEXO='M')
            if nulo:
                cond = (fragmento[coluna] == condicao) | fragmento[coluna].isna()
            else:
                cond = (fragmento[coluna] == condicao)
        
        # Apply the bitwise AND to the master mask
        mascara &= cond
    
    # 3. Return the filtered chunk
    return fragmento[mascara].copy()

if __name__ == "__main__":
    # Cria a pasta temporária se não existir
    os.makedirs('./csvEditado', exist_ok=True)

    tamanhoFragmento = 250000 # Qtd de linhas por vez
    caminhoArquivo = "./csv/"
    nomeTabela = "tabela_geral"
    arquivoTemporario = './csvEditado/temp.csv'

    mysql = MySql()

    arquivosCSV = selecionarCSVs(caminhoArquivo)
    print(f"{len(arquivosCSV)} arquivos CSV encontrados.\n")

    mysql.criarTabelaVazia(nomeTabela, arquivosCSV)

    for csv in arquivosCSV:
        nomeArquivo = os.path.basename(csv)

        with pd.read_csv(csv, chunksize=tamanhoFragmento, usecols=colunasFiltradas, low_memory=False) as leitor:
            tempoFragmento = 0

            for numFragmento, fragmento in enumerate(leitor):
                tempoInicial = time.perf_counter()

                # fragmentoProcessado = transformarDados(fragmento, nulo = True, NU_IDADE_N=('>', 18))
                fragmentoProcessado = transformarDados(fragmento, nulo = True)

                fragmentoProcessado.to_csv(arquivoTemporario, index=False, header=False, sep=';', na_rep='\\N')

                mysql.enviarCsvMysql(arquivoTemporario, nomeTabela, fragmentoProcessado)

                tempoFinal = time.perf_counter()
                tempoTotal = tempoFinal - tempoInicial

                print(f"[{nomeArquivo}] Parte {numFragmento+1} processada em {tempoTotal:.4f} segundos.")
                
                if os.path.exists(arquivoTemporario):
                    os.remove(arquivoTemporario)
                
                tempoFragmento += tempoTotal
                print(f"{numFragmento+1} partes processadas em {tempoFragmento:.4f}.\n")

        print(f"Finalizado arquivo {nomeArquivo}.\n")

    print("Todos os arquivos foram enviados para o MySQL!")