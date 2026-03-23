from dados import columnsIndices

import time
import os
import glob
import pandas as pd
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

# Onde os dados serão manipulados
# ATUALMENTE NAO FAZ ABSOLUTAMENTE NADA
def transformData(df):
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

    print(f"Finalizado arquivo {fileName}.\n")

print("Todos os arquivos foram enviados para o MySQL!")