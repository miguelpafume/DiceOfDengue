import pandas as pd
from datetime import datetime


def converterIdade(numero):
    if pd.isna(numero):
        return numero
    
    numero_str = str(numero)
    primeiro_caracter = numero_str[0]

    try:
        numero_atual = int(numero_str[1:])
    except:
        return None
    
    # Hora
    if primeiro_caracter == '1': 
        valor_ano = (numero_atual / 24) / 365

    # Dia    
    elif primeiro_caracter == '2':
        valor_ano = (numero_atual / 365)

    # Mes
    elif primeiro_caracter == '3':
        valor_ano = (numero_atual) / 12

    # Ano
    elif primeiro_caracter == '4':
        valor_ano = numero_atual

    try:
        return valor_ano
    
    except:
        print('ERRO: converterIdade | Util.py')
        return None



def conversorData(data, unidade="anos"):
    #Usar lambda ao utilizar apply(lambda x: conversor_data(x, "anos"))
    if pd.isna(data):
        return None
    
    hoje = pd.Timestamp.today()
    delta = hoje - data
    
    if unidade == "dias":
        return delta.days
    
    if unidade == "meses":
        return delta.days / 30
    
    if unidade == "anos":
        return delta.days / 365
    
    return None

def operacoesUtils(op, coluna ,serie, valor, df = None):
    if coluna == 'NU_IDADE_N':
        serie = serie.apply(converterIdade)

    #Operações lógicas
    if op == '==':
        return serie == valor
    
    if op == '>':
        return serie > valor
    
    if op == '<':
        return serie < valor
    
    if op == 'between':
        min, max = valor
        return serie.between(min, max)
    
    if op == '!=':
        return serie != valor
    
    if op == '>=':
        return serie >= valor
    
    if op == '<=':
        return serie <= valor
    
    #Colunas e Operandos
    if isinstance(valor, tuple):
        if op == 'colunas':
            return operacoesUtilsColunas(op, coluna, serie, valor, df)

        operacao_valor, valor_operacao, limite = valor

        #Operandos #Cuidado, SERIE opera com True e False
        if op == '+': #NU_IDADE_N=('+', ('__', 20, 30)) exp, se a idade + 20 == 30
            return serie + valor_operacao == limite
    
        if op == '-':
            return serie + valor_operacao == limite

    raise ValueError('Condição não encotrada')


def operacoesUtilsColunas(op, coluna ,serie, valor, df = None):
    operacao_valor, coluna_do_valor, limite = valor

    if operacao_valor == 'colunas_+_>=':
            return df[coluna_do_valor] + serie >= limite

    if operacao_valor == 'colunas_==': #Comparação linha a linha entre as colunas, Precisam de Index iguais
        return operacoesUtils(op = '==', serie = serie, valor = df[coluna_do_valor]) #Checar se tem utilidade
    
    raise ValueError('Condição não encotrada')