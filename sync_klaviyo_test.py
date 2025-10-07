import os
import psycopg2
from dotenv import load_dotenv
from klaviyo_api import KlaviyoAPI
from datetime import datetime, date, timedelta

# Carrega as variáveis seguras do arquivo .env
load_dotenv()

# --- Configurações ---
KLAVIYO_API_KEY = os.getenv('KLAVIYO_API_KEY')
DB_HOST = os.getenv('DB_HOST')
DB_PORT = os.getenv('DB_PORT')
DB_NAME = os.getenv('DB_NAME')
DB_USER = os.getenv('DB_USER')
DB_PASS = os.getenv('DB_PASS')

# --- CONFIGURAÇÃO DE TESTE ---
IS_TEST_RUN = True
TEST_LIMIT = 5
TEST_LAST_SYNC_DAYS_AGO = 7

LAST_SYNC_FILE = 'last_sync.txt'

# --- Inicialização do Cliente Klaviyo ---
klaviyo = KlaviyoAPI(KLAVIYO_API_KEY, max_retries=3)

def get_last_sync_datetime():
    """Lê a data da última sincronização do arquivo ou retorna uma data de teste."""
    if IS_TEST_RUN:
        return datetime.now() - timedelta(days=TEST_LAST_SYNC_DAYS_AGO)
    
    if os.path.exists(LAST_SYNC_FILE):
        with open(LAST_SYNC_FILE, 'r') as f:
            try:
                return datetime.fromisoformat(f.read().strip())
            except ValueError:
                print("Aviso: Formato de data inválido. Usando data inicial padrão.")
                return datetime(2023, 1, 1, 0, 0, 0)
    return datetime(2023, 1, 1, 0, 0, 0)

def update_last_sync_datetime():
    """Atualiza o arquivo last_sync.txt com a data e hora atuais."""
    if not IS_TEST_RUN:
        with open(LAST_SYNC_FILE, 'w') as f:
            f.write(datetime.now().isoformat())
        print(f"Data da última sincronização atualizada para: {datetime.now().isoformat()}")

def fetch_customer_data_from_postgres(last_sync_dt):
    """Busca dados de clientes B2C atualizados desde a última sincronização."""
    conn = None
    try:
        print(f"Conectando ao PostgreSQL para buscar clientes atualizados desde: {last_sync_dt.isoformat()}...")
        conn = psycopg2.connect(host=DB_HOST, port=DB_PORT, database=DB_NAME, user=DB_USER, password=DB_PASS)
        cur = conn.cursor()
        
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
                AND c.dt_update >= %s
            GROUP BY
                c.desc_email, c.desc_nome, c.desc_telefone, c.dt_nascimento, c.sk_cliente
            ORDER BY
                c.dt_update ASC
        """
        
        cur.execute(sql_query, (last_sync_dt,))
        customers = cur.fetchall()
        cur.close()

        if IS_TEST_RUN:
            print(f"Modo de TESTE: Limitando a {TEST_LIMIT} clientes dos {len(customers)} encontrados.")
            return customers[:TEST_LIMIT]
        
        print(f"Encontrados {len(customers)} clientes B2C atualizados para sincronizar.")
        return customers
    except (Exception, psycopg2.DatabaseError) as error:
        print(f"Erro de banco de dados: {error}")
        return []
    finally:
        if conn is not None:
            conn.close()
            print("Conexão com o PostgreSQL fechada.")

def build_klaviyo_profiles(customers):
    """Transforma os dados do banco no formato que a API do Klaviyo espera."""
    profiles_to_sync = []
    print(f"Iniciando a construção de {len(customers)} perfis para o Klaviyo...")
    
    for row in customers:
        # --- NOSSA LENTE DE AUMENTO (DEBUG) ---
        print("\n--- Analisando a linha recebida do banco ---")
        print(f"Dados brutos da linha: {row}")
        print(f"Número de colunas recebidas: {len(row)}")
        # --- FIM DO DEBUG ---

        # Adicionamos um try/except para isolar e reportar linhas com problema
        try:
            # Esta é a linha que pode estar causando o erro
            email, name, phone, birthday, ext_id, total_orders, total_spent, last_purchase_date = row
            
            # O resto do código para limpar e formatar os dados...
            first_name = name.split(" ")[0].title() if name else None
            phone_str = None
            if phone:
                phone_clean = ''.join(filter(str.isdigit, phone))
                if phone_clean:
                    if not phone_clean.startswith('55'):
                        phone_clean = '55' + phone_clean
                    phone_str = f"+{phone_clean}"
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
            print(f"Perfil para {email} montado com sucesso.")

        except (ValueError, IndexError) as e:
            print(f"!! ERRO: Não foi possível processar a linha acima. Erro: {e}. Pulando para a próxima.")
            continue # Pula para a próxima linha no loop
            
    return profiles_to_sync

# --- Execução Principal ---
if __name__ == "__main__":
    print("Iniciando a sincronização... (Modo Teste)." if IS_TEST_RUN else "Iniciando a sincronização... (Produção).")
    
    last_sync_dt = get_last_sync_datetime()
    customer_data = fetch_customer_data_from_postgres(last_sync_dt)
    
    if customer_data:
        klaviyo_profiles = build_klaviyo_profiles(customer_data)
        if klaviyo_profiles:
            print(f"Preparando para enviar {len(klaviyo_profiles)} perfis em lote para o Klaviyo...")
            try:
                api_response = klaviyo.Profiles.spawn_bulk_profile_import_job({"data": {"type": "profile-bulk-import-job", "attributes": {"profiles": {"data": klaviyo_profiles}}}})
                job_id = api_response['data']['id']
                print(f"Job de importação em massa criado com sucesso! ID do Job: {job_id}")
                
                update_last_sync_datetime() 
                
            except Exception as e:
                print(f"Erro ao criar o job de importação em massa no Klaviyo: {e}")
        else:
            print("Nenhum perfil válido para sincronizar após o processamento.")
    else:
        print("Nenhum cliente atualizado encontrado no PostgreSQL.")
        
    print("Sincronização concluída.")