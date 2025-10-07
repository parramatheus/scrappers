import pandas as pd
import re
import sys # Usado para sair do script em caso de erro

# --- CONFIGURAÇÕES ---
# Altere os valores abaixo de acordo com seu arquivo
arquivo_entrada = 'erros.xlsx'
arquivo_saida = 'arquivo_corrigido.xlsx'
nome_coluna_telefone = 'desc_telefone' # Nome exato da coluna com os telefones
# ---------------------




def formatar_telefone(numero):
    """
    Aplica a regra de formatação a um único número de telefone.
    - Limpa o número, mantendo apenas dígitos.
    - Se o número limpo tiver 11 dígitos, adiciona '+55'.
    - Caso contrário, retorna o número original.
    """
    # Se a célula estiver vazia ou não for texto, retorna como está
    if not isinstance(numero, str):
        return numero

    # 1. Limpa o número, removendo tudo que não for dígito
    # A expressão regular \D corresponde a qualquer caractere que NÃO é um dígito
    numero_limpo = re.sub(r'\D', '', numero)

    # 2. Verifica se o número limpo tem 11 dígitos
    if len(numero_limpo) == 11:
        # 3. Se tiver, formata e retorna
        return f'+55{numero_limpo}'
    else:
        # 4. Se não, retorna o número original sem alterações
        return numero

# --- LÓGICA PRINCIPAL DO SCRIPT ---
try:
    print(f"Lendo o arquivo '{arquivo_entrada}'...")
    
    # Dicionário para forçar a coluna de telefone a ser lida como STRING
    dtype_config = {nome_coluna_telefone: str}
    
    if arquivo_entrada.lower().endswith('.xlsx'):
        # ALTERAÇÃO PRINCIPAL AQUI: Adicionar o parâmetro dtype
        df = pd.read_excel(arquivo_entrada, dtype=dtype_config) 
    else:
        # Para CSV, também é importante forçar o dtype
        try:
            df = pd.read_csv(arquivo_entrada, encoding='utf-8', dtype=dtype_config)
        except UnicodeDecodeError:
            print("Aviso: Erro de codificação UTF-8. Tentando latin1...")
            df = pd.read_csv(arquivo_entrada, encoding='latin1', dtype=dtype_config)
    


    # Verifica se a coluna de telefone especificada existe no arquivo
    if nome_coluna_telefone not in df.columns:
        print(f"ERRO: A coluna '{nome_coluna_telefone}' não foi encontrada no arquivo.")
        print("Por favor, verifique as colunas disponíveis:", list(df.columns))
        sys.exit() # Encerra o script

    # Aplica a função de formatação a cada célula da coluna de telefone
    print(f"Aplicando a formatação na coluna '{nome_coluna_telefone}'...")
    # .apply() é um método do pandas que executa uma função em cada item da coluna
    df[nome_coluna_telefone] = df[nome_coluna_telefone].apply(formatar_telefone)
    
    # Salva o DataFrame modificado em um novo arquivo CSV
    # index=False evita que o pandas adicione uma coluna de índice no arquivo final
    df.to_csv(arquivo_saida, index=False)
    
    print("-" * 30)
    print(f"Processo concluído com sucesso!")
    print(f"O arquivo corrigido foi salvo como '{arquivo_saida}'.")

except FileNotFoundError:
    print(f"ERRO: O arquivo de entrada '{arquivo_entrada}' não foi encontrado.")
    print("Verifique se o nome do arquivo está correto e no mesmo diretório do script.")
except Exception as e:
    print(f"Ocorreu um erro inesperado: {e}")