from dados import columnsIndices, dataIndex
from collections import Counter

import time
import os
import glob
import pandas as pd
import numpy as np
from sqlalchemy import create_engine

# Conexão MySQL
# POR ENQUANTO CRIE UM USUÁRIO CHAMADO 'python' COM A SENHA '1234567890' ATE CRIARMOS UM SERVIDOR
try:
    mysqlConnection = 'mysql+mysqldb://python:1234567890@localhost:3306/dengue?local_infile=1'
    engine = create_engine(mysqlConnection)
except Exception as err:
    print("Não foi possível conectar com o servidor MySQL.")
    print(err)

chunkSize = 250000 # Qtd de linhas por vez
inputFolder = './CSV/'
targetTable = 'tabela_geral'

obitosAgravamento = Counter()

# Onde os dados serão manipulados
def transformData(df):
    C_DT_OBITO = dataIndex.DT_OBITO.name
    C_EVOLUCAO = dataIndex.EVOLUCAO.name

    validDates = df.dropna(subset=[C_DT_OBITO]).copy()
    validDates = validDates[validDates[C_EVOLUCAO].isin([2, 3, 4, '2', '3', '4'])]

    if not validDates.empty:
        months = validDates[C_DT_OBITO].astype(str).str[5:7]

        chunkCounts = validDates.groupby([months, C_EVOLUCAO]).size()

        for (month, evo), count in chunkCounts.items():
            if evo == 2 or evo == '2':
                obitosAgravamento[month] += count

    return df

# Localiza todos os arquivos csv dentro da pasta
csvFiles = glob.glob(os.path.join(inputFolder, "*.csv"))
print(f"{len(csvFiles)} arquivos CSV encontrados.\n")

# Cria um csv vazio apenas para gerar a tabela do MySQL
if csvFiles:
    # Le apenas a primeira linha (os nomes)
    emptyCsv = pd.read_csv(csvFiles[0], usecols=columnsIndices, nrows=0, sep=None, engine='python')
    
    emptyCsv.to_sql(name=targetTable, con=engine, if_exists='replace', index=False)
    print("Tabela vazia criada.\n")

for filePath in csvFiles:
    fileName = os.path.basename(filePath)

    with pd.read_csv(filePath, chunksize=chunkSize, usecols=columnsIndices, low_memory=False) as reader:
        chunksTimes = 0

        for i, chunk in enumerate(reader):
            startTime = time.perf_counter()

            processedChunk = transformData(chunk)

            tempFilePath = 'temp.csv'
            processedChunk.to_csv(tempFilePath, index=False, header=False, sep=';', na_rep='\\N')

            rawConn = engine.raw_connection()
            try:
                with rawConn.cursor() as cursor:    
                    safePath = tempFilePath.replace('\\', '/')
                    
                    loadSql = f"""
                        LOAD DATA LOCAL INFILE '{safePath}'
                        INTO TABLE {targetTable}
                        FIELDS TERMINATED BY ';'
                        ENCLOSED BY '"'
                        LINES TERMINATED BY '\\n'
                        ({', '.join(processedChunk.columns)})
                    """
                    cursor.execute(loadSql)

                rawConn.commit()
                
            finally:
                rawConn.close()

            endTime = time.perf_counter()
            elapsedTime = endTime - startTime

            print(f"[{fileName}] Parte {i+1} processada em {elapsedTime:.4f} segundos.")
            
            if os.path.exists(tempFilePath):
                os.remove(tempFilePath)
            
            chunksTimes += elapsedTime
            print(f"{i+1} partes processadas em {chunksTimes:.4f}.\n")

            for month, ammount in obitosAgravamento.items():
                print(f"\nMes: {month} | Quantidade: {ammount}\n")


    print(f"Finalizado arquivo {fileName}.\n")
    totalMortes = 0
    for ammount in obitosAgravamento.values():
        totalMortes += ammount

    print(f"TOTAL MORTES = {totalMortes}")

print("Todos os arquivos foram enviados para o MySQL!")