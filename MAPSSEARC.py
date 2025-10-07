import requests
import pandas as pd
import time
import json # Para formatar a saída JSON

# --- CONFIGURAÇÕES ---
API_KEY = "AIzaSyC-oaE6WTukAY2EKA6FIbhQuPaSrI5pAHE"

# Endpoint da API de Geocodificação
URL_GEOCODING = "https://maps.googleapis.com/maps/api/geocode/json"

def obter_coordenadas_da_cidade(cidade):
    """
    Usa a Geocoding API para obter a Latitude e Longitude
    do centro de uma cidade.
    """
    
    params = {
        'address': cidade,
        'key': API_KEY
    }
    
    print(f"Buscando coordenadas para: {cidade}...")
    
    response = requests.get(URL_GEOCODING, params=params)
    
    if response.status_code != 200:
        print(f"Erro na requisição: Status Code {response.status_code}")
        return None, None, "Erro na requisição da API de Geocodificação."

    dados = response.json()
    
    if dados['status'] == 'OK':
        # O resultado da geocodificação
        resultado = dados['results'][0]
        
        # A Latitude e Longitude (location)
        localizacao = resultado['geometry']['location']
        lat = localizacao['lat']
        lng = localizacao['lng']
        
        # O endereço formatado (para confirmar que achou o lugar certo)
        endereco_formatado = resultado.get('formatted_address', 'N/A')
        
        return lat, lng, endereco_formatado
    
    elif dados['status'] == 'ZERO_RESULTS':
        return None, None, "Cidade não encontrada ou escrita incorreta."
    
    else:
        return None, None, f"Status da API: {dados['status']}"

# --- FUNÇÃO DE BUSCA DE LUGARES (Reutilizada e ligeiramente modificada) ---
URL_BASE_PLACES = "https://maps.googleapis.com/maps/api/place/textsearch/json"

def buscar_lugares(query, latitude, longitude, radius, page_token=None):
    """Função que faz a requisição para a API de Lugares."""
    
    params = {
        'query': query,
        'location': f"{latitude},{longitude}",
        'radius': radius,
        'key': API_KEY,
        'pagetoken': page_token 
    }
    if not page_token:
        del params['pagetoken']

    response = requests.get(URL_BASE_PLACES, params=params)
    
    if response.status_code != 200:
        print(f"Erro na requisição Places API: Status Code {response.status_code}")
        return None
    
    return response.json()

# --- NOVO FLUXO PRINCIPAL ---

# 1. Entrada do Usuário
cidade_escolhida = input("Digite o nome da cidade para buscar (Ex: 'Porto Alegre, RS'): ")
TERMO_BUSCA = "loja de roupas masculinas"
RAIO_METROS = 5000  # Raio de 5km de busca

# 2. Obter as Coordenadas
LATITUDE, LONGITUDE, status_msg = obter_coordenadas_da_cidade(cidade_escolhida)

if LATITUDE is None:
    print(f"❌ Não foi possível continuar a busca. Motivo: {status_msg}")
else:
    print(f"✅ Coordenadas encontradas: Lat={LATITUDE}, Lng={LONGITUDE}")
    print(f"   Endereço base: {status_msg}")

    # 3. Iniciar o Loop de Busca de Lugares
    lista_resultados = []
    token_proxima_pagina = None
    contador_paginas = 0

    while True:
        contador_paginas += 1
        print(f"\n[Página {contador_paginas}] Buscando em {cidade_escolhida}...")

        # Faz a requisição para a Places API com as coordenadas obtidas
        dados = buscar_lugares(TERMO_BUSCA, LATITUDE, LONGITUDE, RAIO_METROS, token_proxima_pagina)
        
        if dados is None:
            break

        # Processa os resultados
        for lugar in dados.get('results', []):
            info = {
                'Nome': lugar.get('name'),
                'Endereco': lugar.get('formatted_address'),
                'Rating': lugar.get('rating'),
                'Total_Avaliacoes': lugar.get('user_ratings_total'),
                'Place_ID': lugar.get('place_id')
            }
            lista_resultados.append(info)
        
        token_proxima_pagina = dados.get('next_page_token')
        
        if token_proxima_pagina:
            print("Esperando 3 segundos para carregar a próxima página...")
            time.sleep(3) 
        else:
            print("Fim dos resultados.")
            break

    # 4. Exportar para Planilha
    if lista_resultados:
        df = pd.DataFrame(lista_resultados)
        df.drop_duplicates(subset=['Place_ID'], inplace=True)
        
        # Cria um nome de arquivo amigável
        nome_arquivo = f"lojas_roupas_masculinas_{cidade_escolhida.replace(', ', '_').replace(' ', '_')}.csv"
        df.to_csv(nome_arquivo, index=False, encoding='utf-8')
        
        print(f"\n✅ SUCESSO! Total de {len(df)} locais salvos em '{nome_arquivo}'")
    else:
        print("\nNenhum resultado encontrado para o termo e localização especificados.")