from dados import colunasFiltradas, dataIndex
import os
import time
import pandas as pd
from utils import *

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
        if coluna not in fragmento.columns:
            continue
            
        if isinstance(condicao, tuple):
            operacao = condicao[0]
            valor = condicao[1]
            
            if nulo:
                cond = operacoesUtils(operacao, coluna, fragmento[coluna], valor, fragmento) | fragmento[coluna].isna()
            else:
                cond = operacoesUtils(operacao, coluna, fragmento[coluna], valor, fragmento)
        else:
            if nulo:
                cond = (fragmento[coluna] == condicao) | fragmento[coluna].isna()
            else:
                cond = (fragmento[coluna] == condicao)
        
        mascara &= cond
    
    return fragmento[mascara].copy()

if __name__ == "__main__":
    os.makedirs('./csvEditado', exist_ok=True)

    tamanhoFragmento = 250000
    caminhoArquivo = "./csv/"
    arquivoSaida = './csvEditado/dengue_limpo.csv'
    primeiroFragmento = True

    arquivosCSV = selecionarCSVs(caminhoArquivo)
    print(f"{len(arquivosCSV)} arquivos CSV encontrados.\n")

    for csv in arquivosCSV:
        nomeArquivo = os.path.basename(csv)

        with pd.read_csv(csv, chunksize=tamanhoFragmento, usecols=colunasFiltradas, low_memory=False) as leitor:
            tempoFragmento = 0

            for numFragmento, fragmento in enumerate(leitor):
                tempoInicial = time.perf_counter()

                fragmentoProcessado = transformarDados(fragmento, nulo=True)
                fragmentoProcessado[dataIndex.NU_IDADE_N.name] = fragmentoProcessado[dataIndex.NU_IDADE_N.name].apply(converterIdade) 

                fragmentoProcessado.to_csv(arquivoSaida, index=False, header=primeiroFragmento, mode='a', sep=';')
                primeiroFragmento = False

                tempoFinal = time.perf_counter()
                tempoTotal = tempoFinal - tempoInicial

                print(f"[{nomeArquivo}] Parte {numFragmento+1} processada em {tempoTotal:.4f} segundos.")

                tempoFragmento += tempoTotal
                print(f"{numFragmento+1} partes processadas em {tempoFragmento:.4f}.\n")

        print(f"Finalizado arquivo {nomeArquivo}.\n")

    print(f"CSV gerado em: {arquivoSaida}")

    print("Todos os arquivos foram enviados para o MySQL!")