import time
import os
import pyperclip
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

# ==============================================================================
# ⚙️ CONFIGURAÇÕES
# ==============================================================================

URL_DASHBOARD = "https://paineladmin3.azurewebsites.net/mobfy/dashboard"
URL_MAPA = "https://paineladmin3.azurewebsites.net/mobfy/vermapa"
URL_WHATSAPP = "https://web.whatsapp.com"

NOME_GRUPO_WHATSAPP = "Teste"  # Para quem enviar

# --- INTERVALOS DE TEMPO (EM MINUTOS) ---
TEMPO_OFFLINE = 3      # Verifica mapa na aba 2 a cada 3 min
TEMPO_FROTA = 5        # Verifica mapa na aba 1 a cada 5 min
TEMPO_CORRIDAS = 30    # Verifica dashboard na aba 0 a cada 30 min

# Perfil único para manter login em todas as abas
CAMINHO_PERFIL = os.path.join(os.getcwd(), "Bot_Perfil_Completo")

# ==============================================================================
# 🛠️ FUNÇÕES AUXILIARES
# ==============================================================================

def iniciar_driver():
    print("🚀 Iniciando Sistema Central de Monitoramento...")
    options = webdriver.ChromeOptions()
    options.add_argument(f"user-data-dir={CAMINHO_PERFIL}")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_experimental_option('excludeSwitches', ['enable-logging'])
    return webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

def enviar_whatsapp(driver, mensagem):
    """ Envia mensagem usando a ABA 3 (WhatsApp) """
    try:
        driver.switch_to.window(driver.window_handles[3]) # ABA 3
        wait = WebDriverWait(driver, 30)
        
        # Busca o contato
        try:
            xpath_search = '//div[@contenteditable="true"][@data-tab="3"]'
            search_box = wait.until(EC.element_to_be_clickable((By.XPATH, xpath_search)))
            search_box.click()
            search_box.send_keys(Keys.CONTROL + "a")
            search_box.send_keys(Keys.BACKSPACE)
            search_box.send_keys(NOME_GRUPO_WHATSAPP)
            time.sleep(1.5)
            search_box.send_keys(Keys.ENTER)
        except:
            print(f"❌ WhatsApp: Grupo '{NOME_GRUPO_WHATSAPP}' não encontrado.")
            return

        # Envia mensagem
        xpath_campo = '//footer//div[@contenteditable="true"]'
        campo = wait.until(EC.presence_of_element_located((By.XPATH, xpath_campo)))
        campo.click()
        time.sleep(0.5)
        pyperclip.copy(mensagem)
        campo.send_keys(Keys.CONTROL, 'v')
        time.sleep(1)
        
        try:
            btn = driver.find_element(By.XPATH, "//span[@data-icon='send']")
            driver.execute_script("arguments[0].click();", btn)
        except:
            campo.send_keys(Keys.ENTER)
            
        print("✅ WhatsApp enviado.")
        time.sleep(2)
    except Exception as e:
        print(f"❌ Erro no envio do Zap: {e}")

def filtrar_dados_motorista(texto_completo):
    """ Limpa o texto do balão do mapa """
    if not texto_completo: return "Dados ilegíveis"
    nome, celular = "Não identificado", "Não informado"
    linhas = texto_completo.split('\n')
    for linha in linhas:
        linha = linha.strip()
        if "Nome:" in linha: nome = linha.replace("Nome:", "").strip()
        elif "Motorista:" in linha: nome = linha.replace("Motorista:", "").strip()
        if "Celular:" in linha: celular = linha.replace("Celular:", "").strip()
        elif "Telefone:" in linha: celular = linha.replace("Telefone:", "").strip()
    
    if nome == "Não identificado" and len(linhas) > 0 and ":" not in linhas[0]:
        nome = linhas[0]
    return f"🚫 Nome: {nome}\nCelular: {celular}"

def ler_dado_painel(driver, xpath):
    """ Tenta ler número do dashboard """
    try:
        el = driver.find_element(By.XPATH, xpath)
        return el.text if el.text else el.get_attribute("textContent")
    except:
        return "0"

# ==============================================================================
# 1️⃣ TAREFA: CORRIDAS (A cada 30 min) - ABA 0
# ==============================================================================
def tarefa_corridas(driver):
    print("\n📊 [CORRIDAS] Iniciando coleta de dados...")
    try:
        driver.switch_to.window(driver.window_handles[0]) # ABA 0
        if driver.current_url != URL_DASHBOARD:
            driver.get(URL_DASHBOARD)
        else:
            driver.refresh()
        
        time.sleep(15) # Carregamento

        xp_sim = '/html/body/div/app/div/div/div[2]/div[1]/div/div[1]/h3'
        xp_sol = '/html/body/div/app/div/div/div[2]/div[2]/div/div[1]/h3'
        xp_con = '/html/body/div/app/div/div/div[2]/div[3]/div/div[1]/h3'
        xp_por = '/html/body/div/app/div/div/div[2]/div[4]/div/div[1]/h3'

        msg = (
            f"*📊 Relatório de Corridas - {time.strftime('%H:%M')}*\n"
            f"📅 _Atualização a cada 30min_\n\n"
            f"🔢 *Simulações:* {ler_dado_painel(driver, xp_sim)}\n"
            f"📩 *Solicitações:* {ler_dado_painel(driver, xp_sol)}\n"
            f"✅ *Concluídas:* {ler_dado_painel(driver, xp_con)}\n"
            f"📈 *Conversão:* {ler_dado_painel(driver, xp_por)}"
        )
        enviar_whatsapp(driver, msg)
    except Exception as e:
        print(f"❌ Erro Corridas: {e}")

# ==============================================================================
# 2️⃣ TAREFA: FROTA GERAL (A cada 5 min) - ABA 1
# ==============================================================================
def tarefa_monitoramento_frota(driver):
    print("\n🚍 [FROTA] Verificação Geral (5 min)...")
    # Lógica similar ao offline, mas roda em tempo diferente e na ABA 1
    # Se você tiver uma lógica diferente para "Frota", altere aqui.
    # Por enquanto, mantive a busca por pinos amarelos conforme seu arquivo original.
    try:
        driver.switch_to.window(driver.window_handles[1]) # ABA 1
        if driver.current_url != URL_MAPA:
            driver.get(URL_MAPA)
        else:
            driver.refresh()
        time.sleep(10)

        amarelos = driver.find_elements(By.CSS_SELECTOR, "img[src*='pin-amarelo.png']")
        if len(amarelos) > 0:
            print(f"⚠️ [FROTA] {len(amarelos)} problemas detectados. (Apenas log, sem envio)")
            # Nota: O seu pedido dizia para enviar SÓ o offline no whats quando detectar.
            # Se quiser enviar esse também, descomente a linha abaixo:
            # enviar_whatsapp(driver, f"⚠️ Alerta Frota: {len(amarelos)} motoristas com problema.")
        else:
            print("✅ [FROTA] Tudo ok.")

    except Exception as e:
        print(f"❌ Erro Frota: {e}")

# ==============================================================================
# 3️⃣ TAREFA: OFFLINE (A cada 3 min) - ABA 2
# ==============================================================================
def tarefa_offline(driver):
    print("\nzzz [OFFLINE] Buscando desconectados (3 min)...")
    try:
        driver.switch_to.window(driver.window_handles[2]) # ABA 2
        if driver.current_url != URL_MAPA:
            driver.get(URL_MAPA)
        else:
            driver.refresh()
        time.sleep(10)

        amarelos = driver.find_elements(By.CSS_SELECTOR, "img[src*='pin-amarelo.png']")
        
        if len(amarelos) == 0:
            print("✅ [OFFLINE] Ninguém offline.")
            return

        print(f"⚠️ [OFFLINE] {len(amarelos)} detectados. Coletando...")
        lista_dados = []

        for i, pino in enumerate(amarelos[:5]): # Limite 5 para ser rápido
            try:
                driver.execute_script("arguments[0].click();", pino)
                time.sleep(1.5)
                xpath_info = '//*[@id="map"]/div/div[3]/div[1]/div[2]/div/div[4]'
                try:
                    elem = driver.find_element(By.XPATH, xpath_info)
                    txt = elem.text if elem.text else elem.get_attribute("textContent")
                    lista_dados.append(filtrar_dados_motorista(txt))
                except:
                    lista_dados.append("Erro leitura")
                driver.find_element(By.TAG_NAME, 'body').click()
                time.sleep(0.5)
            except:
                pass

        if lista_dados:
            texto = "\n\n".join(lista_dados)
            msg = (f"⚠️ *ALERTA OFFLINE (3min)* - {time.strftime('%H:%M')}\n"
                   f"Total: {len(amarelos)}\n\n{texto}")
            enviar_whatsapp(driver, msg)

    except Exception as e:
        print(f"❌ Erro Offline: {e}")

# ==============================================================================
# 🔄 LOOP CENTRAL
# ==============================================================================
if __name__ == "__main__":
    if not os.path.exists(CAMINHO_PERFIL): os.makedirs(CAMINHO_PERFIL)
    os.system("taskkill /F /IM chrome.exe /T >nul 2>&1")
    
    driver = iniciar_driver()
    
    print("🛠️  ABRINDO AS 4 ABAS...")
    
    # --- SETUP DAS ABAS ---
    # Aba 0: Dashboard (Corridas)
    driver.get(URL_DASHBOARD)
    
    # Aba 1: Mapa Frota
    driver.execute_script("window.open('');")
    driver.switch_to.window(driver.window_handles[1])
    driver.get(URL_MAPA)
    
    # Aba 2: Mapa Offline
    driver.execute_script("window.open('');")
    driver.switch_to.window(driver.window_handles[2])
    driver.get(URL_MAPA)
    
    # Aba 3: WhatsApp
    driver.execute_script("window.open('');")
    driver.switch_to.window(driver.window_handles[3])
    driver.get(URL_WHATSAPP)
    
    print("\n" + "="*60)
    print("⏳ 60 SEGUNDOS PARA LOGIN!")
    print("👉 Certifique-se de estar logado em TODAS as abas necessárias.")
    print("="*60 + "\n")
    time.sleep(60)
    
    print("🤖 SISTEMA INTEGRADO INICIADO.")
    
    # Timestamps para controle (Zera para rodar a primeira vez)
    next_offline = 0
    next_frota = 0
    next_corridas = 0
    
    while True:
        agora = time.time()
        
        # 1. Checa Offline (3 min)
        if agora >= next_offline:
            tarefa_offline(driver)
            next_offline = time.time() + (TEMPO_OFFLINE * 60)
            
        # 2. Checa Frota (5 min)
        # Atualiza o 'agora' caso a tarefa anterior tenha demorado
        agora = time.time() 
        if agora >= next_frota:
            tarefa_monitoramento_frota(driver)
            next_frota = time.time() + (TEMPO_FROTA * 60)
            
        # 3. Checa Corridas (30 min)
        agora = time.time()
        if agora >= next_corridas:
            tarefa_corridas(driver)
            next_corridas = time.time() + (TEMPO_CORRIDAS * 60)
            
        # Pausa curta (Heartbeat) para não travar o PC
        time.sleep(10)