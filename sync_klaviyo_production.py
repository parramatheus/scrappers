import os
import psycopg2
from dotenv import load_dotenv
from klaviyo_api import KlaviyoAPI
from klaviyo_api.exceptions import ApiException
from datetime import date

# Carrega as variáveis seguras do arquivo .env
load_dotenv()

# --- Configurações ---
KLAVIYO_API_KEY = os.getenv('KLAVIYO_API_KEY')
DB_HOST = os.getenv('DB_HOST')
DB_PORT = os.getenv('DB_PORT')
DB_NAME = os.getenv('DB_NAME')
DB_USER = os.getenv('DB_USER')
DB_PASS = os.getenv('DB_PASS')

# --- Inicialização do Cliente Klaviyo ---
klaviyo = KlaviyoAPI(KLAVIYO_API_KEY, max_retries=3)

def fetch_customer_data_from_postgres():
    """Busca e retorna os dados de clientes B2C do PostgreSQL."""
    conn = None
    try:
        print("Conectando ao PostgreSQL...")
        conn = psycopg2.connect(host=DB_HOST, port=DB_PORT, database=DB_NAME, user=DB_USER, password=DB_PASS)
        cur = conn.cursor()
        
        # Nossa "Consulta Mestra" final
        sql_query = """
            SELECT
                c.desc_email AS email_cliente,
                c.desc_nome AS nome_cliente,
                c.desc_telefone AS telefone,
                c.dt_nascimento AS aniversario,
                c.sk_cliente AS id_externo,
                COUNT(v.sk_transacao) AS total_pedidos,
                SUM(v.vlf) AS valor_total_gasto,
                MAX(v.dt_transacao) AS data_ultima_compra
            FROM
                dtmart.fato_tsm_venda AS v
            JOIN
                dtmart.dim_tsm_cliente AS c ON v.sk_cliente = c.sk_cliente
            WHERE
                (c.desc_email IS NOT NULL AND c.desc_email LIKE '%@%')
                AND LENGTH(c.desc_doc_cliente) = 11
            GROUP BY
                c.desc_email, c.desc_nome, c.desc_telefone, c.dt_nascimento, c.sk_cliente;
        """
        
        print("Executando consulta no banco de dados...")
        cur.execute(sql_query)
        customers = cur.fetchall()
        cur.close()
        print(f"Encontrados {len(customers)} clientes B2C para sincronizar.")
        return customers
    except (Exception, psycopg2.DatabaseError) as error:
        print(f"Erro de banco de dados: {error}")
        return []
    finally:
        if conn is not None:
            conn.close()

def build_klaviyo_profiles(customers):
    """Transforma os dados do banco no formato que a API do Klaviyo espera."""
    profiles_to_sync = []
    for row in customers:
        email, name, phone, birthday, ext_id, total_orders, total_spent, last_purchase_date = row
        
        # Regras de limpeza de dados
        first_name = name.split(" ")[0].title() if name else None
        phone_str = f"+{phone}" if phone else None
        birthday_str = birthday.strftime('%Y-%m-%d') if isinstance(birthday, date) and birthday.year > 1970 else None
        
        profile_attributes = {
            "email": email,
            "external_id": str(ext_id),
            "phone_number": phone_str,
            "first_name": first_name,
            "properties": {
                "DataUltimaCompra": last_purchase_date.strftime('%Y-%m-%d') if isinstance(last_purchase_date, date) else None,
                "TotalGasto": float(total_spent) if total_spent is not None else 0,
                "TotalPedidos": int(total_orders) if total_orders is not None else 0
            }
        }
        if birthday_str:
            profile_attributes["properties"]["Aniversario"] = birthday_str
            
        profiles_to_sync.append({"type": "profile", "attributes": profile_attributes})
    return profiles_to_sync

# --- Execução Principal ---
if __name__ == "__main__":
    print("Iniciando a sincronização de perfis do PostgreSQL para o Klaviyo.")
    customer_data = fetch_customer_data_from_postgres()
    if customer_data:
        klaviyo_profiles = build_klaviyo_profiles(customer_data)
        
        if klaviyo_profiles:
            print(f"Preparando para enviar {len(klaviyo_profiles)} perfis em lotes...")
            try:
                # Usando a API de Bulk Import
                api_response = klaviyo.Profiles.spawn_bulk_profile_import_job({"data": {"type": "profile-bulk-import-job", "attributes": {"profiles": {"data": klaviyo_profiles}}}})
                job_id = api_response['data']['id']
                print(f"Job de importação em massa criado com sucesso! ID do Job: {job_id}")
                print("O Klaviyo processará os dados em segundo plano.")
            except ApiException as  e:
                print(f"Erro ao criar o job de importação em massa no Klaviyo: {e}")
    print("Sincronização concluída.")