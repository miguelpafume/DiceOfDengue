import pandas as pd
import os
from sqlalchemy import create_engine
from utils import conversor_idade, operacoes_utils
import time

#Conexão MySQL
# Usuário: 'python'; senha: 1234567890

def conexao():
    try:
        #MYSQLDB, muito usado em C, pip install mysqlclient
        mysqlConnection = 'mysql+mysqldb://python:1234567890@localhost:3306/dengue'
        engine = create_engine(mysqlConnection)
        return engine
    except Exception as e:
        print("Não foi possível conectar com o servidor MySQL.")
        print(e)
        return None

def selecionarCSVs(dir):
    csvs = []
    for arquivo in os.listdir(dir):
        if arquivo.endswith('.csv'):
            caminho_completo = os.path.join(dir, arquivo)
            csvs.append(caminho_completo)
    return csvs


def mostrar_csv_str(csv):
    for coluna, linha in csv.items():
        print(coluna, str(linha))


def padronizar_df(df):
    """
    Caso o csv esteja todo em str, converter os int e as date
    TESTAR
    """
    for coluna in df.columns:

        convertido = pd.to_numeric(df[coluna], errors="coerce")
        if convertido.notna().any():
            df[coluna] = convertido
            continue
        
        convertido = pd.to_datetime(df[coluna], errors="coerce")
        
        if convertido.notna().any():
            df[coluna] = convertido
    return df


def filtrar_csv(df_path, nulo = False, **filtros):
    """
    Retorna um DF completo filtrado
    """
    gen = filtrar_csv_yield(df_path, nulo=nulo, **filtros)
    
    try:
        return pd.concat(gen, ignore_index=True)
    except ValueError:
        return pd.DataFrame()


def filtrar_csv_yield(df_path, nulo = False, **filtros):
    """
    Input = {
    df = Recebe um dataframe
    **filtros, key=value, recebe os filtros com key[nome da coluna] e condição[operação, valor buscado]
    #Exemplo key[idade] = value[>, 18]
    #Exemplo para Colunas key[idade] = value[==, (NASCIMENTO, 18)]
    nulo = Se quer filtrar nulo ou não
    }
    Yield = {
    Um dataframe por partes, estando filtrado
    }
    Ele ignora Nulos, se quiser nulos usar .isna()
    """
    
    for df_chunk in pd.read_csv(df_path, chunksize=100000):
        
        mascara = pd.Series(True, index=df_chunk.index)
        
        for coluna, condicao in filtros.items():
            operacao, valor = condicao
            
            if isinstance(condicao, tuple):
                if nulo:
                    cond = operacoes_utils(operacao, coluna, df_chunk[coluna], valor, df_chunk) | df_chunk[coluna].isna()
                else:
                    cond = operacoes_utils(operacao, coluna, df_chunk[coluna], valor, df_chunk)
            else:
                if nulo:
                    cond = (df_chunk[coluna] == condicao) | df_chunk[coluna].isna()
                else:
                    cond = (df_chunk[coluna] == condicao)
            
            mascara &= cond
        
        filtrado = df_chunk[mascara]
        
        if not filtrado.empty:
            yield filtrado



if __name__ == "__main__":
    engine = conexao()
    csvs_selecionados = selecionarCSVs("CSV_padrao/")
    Tempo_total = 0.0
    for csv in csvs_selecionados:
        i = 0
        inicio_time = time.time()
        primeiro = True
        for df in filtrar_csv_yield(csv, nulo = False, NU_IDADE_N=('>=', 18)):
            startTime = time.perf_counter()
            i += 1            
            df.to_csv(
                'CSV_novos/csv_filtrado_idade_com_18.csv',
                mode='w' if primeiro else 'a',
                header=primeiro,
                index=False,
                sep=";",
                encoding="utf-8"
            )
            # primeiro = False
            # df.to_sql("tabela_teste",
            #           engine,
            #           if_exists="append",
            #           index=False)

            endTime = time.perf_counter()
            Tempo_decorrido = endTime - startTime

            print(f"Parte {i} processada em {Tempo_decorrido:.4f} segundos.")
        fim_time = time.time()
        Tempo_parte = fim_time - inicio_time
        Tempo_total += Tempo_parte
        print(f'Tempo total {Tempo_parte:.4f} segundos. Para {i} partes')
    print(f'Tempo total {Tempo_total:.4f} segundos.')
    
    # for csv in csvs_selecionados:
    #     sla = filtrar_csv(csv, nulo = False, NU_IDADE_N=('>=', 18))
    #     #sla = filtrar_csv(csv, nulo = False, NU_IDADE_N=('colunas', ('colunas_+_>=', 'ANO_NASC', 2025)))
    #     sla.to_csv("CSV_novos/csv_filtrado_idade_com_18.csv", sep=";", index=False, encoding="utf-8")