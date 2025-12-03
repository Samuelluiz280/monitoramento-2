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

NOME_GRUPO_WHATSAPP = "Teste"  # Nome exato do grupo

# --- INTERVALOS (Minutos) ---
TEMPO_OFFLINE = 3      # Verifica offline (Aba 2)
TEMPO_FROTA = 5        # Relatório geral de cores (Aba 1)
TEMPO_CORRIDAS = 30    # Relatório dashboard (Aba 0)

CAMINHO_PERFIL = os.path.join(os.getcwd(), "Bot_Perfil_Mestre_V3")

# ==============================================================================
# 🛠️ FUNÇÕES DE SUPORTE
# ==============================================================================

def iniciar_driver():
    print("🚀 Iniciando Robô Mestre V3 (Com Alerta de Rede)...")
    options = webdriver.ChromeOptions()
    options.add_argument(f"user-data-dir={CAMINHO_PERFIL}")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_experimental_option('excludeSwitches', ['enable-logging'])
    return webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

def enviar_whatsapp(driver, mensagem):
    try:
        print("💬 Preparando envio no WhatsApp...")
        driver.switch_to.window(driver.window_handles[3]) # ABA 3
        
        if "WhatsApp" not in driver.title:
            print("⚠️ Recarregando WhatsApp...")
            driver.get(URL_WHATSAPP)
            time.sleep(10)

        wait = WebDriverWait(driver, 40)
        
        # Busca Contato
        try:
            xpath_search = '//div[@contenteditable="true"][@data-tab="3"]'
            search_box = wait.until(EC.element_to_be_clickable((By.XPATH, xpath_search)))
            search_box.click()
            search_box.send_keys(Keys.CONTROL + "a")
            search_box.send_keys(Keys.BACKSPACE)
            search_box.send_keys(NOME_GRUPO_WHATSAPP)
            time.sleep(2)
            search_box.send_keys(Keys.ENTER)
        except:
            print(f"❌ Grupo '{NOME_GRUPO_WHATSAPP}' não encontrado.")
            return

        # Envia Mensagem
        xpath_campo = '//footer//div[@contenteditable="true"]'
        campo = wait.until(EC.presence_of_element_located((By.XPATH, xpath_campo)))
        campo.click()
        time.sleep(1)
        
        pyperclip.copy(mensagem)
        campo.send_keys(Keys.CONTROL, 'v')
        time.sleep(1)
        
        try:
            btn = driver.find_element(By.XPATH, "//span[@data-icon='send']")
            driver.execute_script("arguments[0].click();", btn)
        except:
            campo.send_keys(Keys.ENTER)
            
        print("✅ Mensagem enviada!")
        time.sleep(3)
        
    except Exception as e:
        print(f"❌ Erro envio Zap: {e}")

def ler_texto_painel(driver, xpath):
    try:
        el = driver.find_element(By.XPATH, xpath)
        return el.text if el.text else el.get_attribute("textContent")
    except:
        return "0"

def filtrar_dados_offline(texto):
    if not texto: return "Dados ilegíveis"
    nome, celular = "Não identificado", "Não informado"
    for linha in texto.split('\n'):
        linha = linha.strip()
        if "Nome:" in linha: nome = linha.replace("Nome:", "").strip()
        elif "Motorista:" in linha: nome = linha.replace("Motorista:", "").strip()
        if "Celular:" in linha: celular = linha.replace("Celular:", "").strip()
        elif "Telefone:" in linha: celular = linha.replace("Telefone:", "").strip()
    return f"🚫 Nome: {nome}\nCelular: {celular}"

# ==============================================================================
# 1️⃣ TAREFA: OFFLINE INTELIGENTE (1 a 15 = Lista / 16+ = Alerta Geral)
# ==============================================================================
def tarefa_offline_inteligente(driver):
    print("\n🔍 [OFFLINE] Buscando pinos amarelos...")
    try:
        driver.switch_to.window(driver.window_handles[2]) # ABA 2
        if driver.current_url != URL_MAPA:
            driver.get(URL_MAPA)
        else:
            driver.refresh()
        
        time.sleep(15)

        amarelos = driver.find_elements(By.CSS_SELECTOR, "img[src*='pin-amarelo.png']")
        qtd_offline = len(amarelos)
        
        # CASO 0: Ninguém offline
        if qtd_offline == 0:
            print("✅ [OFFLINE] Tudo normal.")
            return

        # CASO CRÍTICO: 16 ou mais offline (Provável queda de rede)
        if qtd_offline >= 16:
            print(f"⚠️ [CRÍTICO] {qtd_offline} offlines! Enviando alerta de rede...")
            mensagem = (
                f"🚨 *ALERTA CRÍTICO: INSTABILIDADE NA REDE* 🚨\n\n"
                f"⚠️ Foram detectados *{qtd_offline} motoristas offline* simultaneamente.\n\n"
                f"📢 *AÇÃO IMEDIATA:*\n"
                f"Por favor, solicitem que *TODOS* os motoristas reiniciem seus aparelhos celulares e verifiquem a conexão de dados."
            )
            enviar_whatsapp(driver, mensagem)
            return

        # CASO PADRÃO: Entre 1 e 15 (Lista individual)
        print(f"⚠️ [OFFLINE] {qtd_offline} detectados. Listando até 15...")
        lista_final = []

        # Loop vai até 15 agora
        for i, pino in enumerate(amarelos[:15]):
            try:
                driver.execute_script("arguments[0].click();", pino)
                time.sleep(1.5)
                
                xpath_info = '//*[@id="map"]/div/div[3]/div[1]/div[2]/div/div[4]'
                try:
                    elem = driver.find_element(By.XPATH, xpath_info)
                    texto = elem.text if elem.text else elem.get_attribute("textContent")
                    lista_final.append(filtrar_dados_offline(texto))
                except:
                    # Tenta pegar pelo título se falhar
                    try:
                        tit = driver.find_element(By.CLASS_NAME, "infowindow-title").text
                        lista_final.append(f"🚫 {tit} (Sem telefone)")
                    except:
                        lista_final.append("Erro na leitura")
                
                driver.find_element(By.TAG_NAME, 'body').click()
                time.sleep(0.5)
            except:
                continue

        if lista_final:
            texto_zap = "\n\n".join(lista_final)
            mensagem = (
                f"⚠️ *ALERTA: MOTORISTAS ONLINE SEM INTERNET - {time.strftime('%H:%M')}*\n\n"
                f"Total Detectado: {qtd_offline}\n\n"
                f"{texto_zap}"
            )
            enviar_whatsapp(driver, mensagem)

    except Exception as e:
        print(f"❌ Erro Offline: {e}")

# ==============================================================================
# 2️⃣ TAREFA: STATUS DA FROTA (5 min) - ABA 1
# ==============================================================================
def tarefa_status_frota(driver):
    print("\n🚗 [FROTA] Contando geral...")
    try:
        driver.switch_to.window(driver.window_handles[1]) # ABA 1
        if driver.current_url != URL_MAPA:
            driver.get(URL_MAPA)
        else:
            driver.refresh()
        
        time.sleep(15)

        livres = len(driver.find_elements(By.CSS_SELECTOR, "img[src*='verde']"))
        em_corrida = len(driver.find_elements(By.CSS_SELECTOR, "img[src*='vermelho']")) + \
                     len(driver.find_elements(By.CSS_SELECTOR, "img[src*='ocupado']"))
        offline = len(driver.find_elements(By.CSS_SELECTOR, "img[src*='amarelo']"))
        
        total = livres + em_corrida + offline

        msg = (
            f"🚗 Status da Frota - {time.strftime('%H:%M')}\n"
            f"🟢 Livres: {livres}\n"
            f"🔴 Em Corrida: {em_corrida}\n"
            f"⚠️ Online sem internet: {offline}\n"
            f"📊 Total: {total}"
        )
        enviar_whatsapp(driver, msg)

    except Exception as e:
        print(f"❌ Erro Frota: {e}")

# ==============================================================================
# 3️⃣ TAREFA: CORRIDAS (30 min) - ABA 0
# ==============================================================================
def tarefa_corridas(driver):
    print("\n📊 [DASHBOARD] Coletando estatísticas...")
    try:
        driver.switch_to.window(driver.window_handles[0]) # ABA 0
        if driver.current_url != URL_DASHBOARD:
            driver.get(URL_DASHBOARD)
        else:
            driver.refresh()
        
        time.sleep(15)

        xp_sim = '/html/body/div/app/div/div/div[2]/div[1]/div/div[1]/h3'
        xp_sol = '/html/body/div/app/div/div/div[2]/div[2]/div/div[1]/h3'
        xp_con = '/html/body/div/app/div/div/div[2]/div[3]/div/div[1]/h3'
        xp_por = '/html/body/div/app/div/div/div[2]/div[4]/div/div[1]/h3'

        msg = (
            f"*📊 Relatório de Corridas - {time.strftime('%H:%M')}*\n"
            f"📅 _Atualização a cada 30min_\n\n"
            f"🔢 *Simulações:* {ler_texto_painel(driver, xp_sim)}\n"
            f"📩 *Solicitações:* {ler_texto_painel(driver, xp_sol)}\n"
            f"✅ *Concluídas:* {ler_texto_painel(driver, xp_con)}\n"
            f"📈 *Conversão:* {ler_texto_painel(driver, xp_por)}"
        )
        enviar_whatsapp(driver, msg)

    except Exception as e:
        print(f"❌ Erro Corridas: {e}")

# ==============================================================================
# 🔄 LOOP PRINCIPAL
# ==============================================================================
if __name__ == "__main__":
    if not os.path.exists(CAMINHO_PERFIL):
        os.makedirs(CAMINHO_PERFIL)
        
    os.system("taskkill /F /IM chrome.exe /T >nul 2>&1")
    
    driver = iniciar_driver()
    
    print("\n🛠️  ABRINDO AS 4 ABAS...")
    driver.get(URL_DASHBOARD)
    
    driver.execute_script("window.open('');")
    driver.switch_to.window(driver.window_handles[1])
    driver.get(URL_MAPA)
    
    driver.execute_script("window.open('');")
    driver.switch_to.window(driver.window_handles[2])
    driver.get(URL_MAPA)
    
    driver.execute_script("window.open('');")
    driver.switch_to.window(driver.window_handles[3])
    driver.get(URL_WHATSAPP)
    
    print("\n" + "="*60)
    print("⏳ 60 SEGUNDOS PARA LOGIN!")
    print("="*60 + "\n")
    
    time.sleep(60)
    
    print("🤖 MONITORAMENTO INTELIGENTE INICIADO.")

    proximo_offline = 0
    proximo_frota = 0
    proximo_corridas = 0
    
    while True:
        agora = time.time()
        
        # --- OFFLINE (3 min) ---
        if agora >= proximo_offline:
            tarefa_offline_inteligente(driver)
            proximo_offline = time.time() + (TEMPO_OFFLINE * 60)
            
        # --- FROTA (5 min) ---
        agora = time.time()
        if agora >= proximo_frota:
            tarefa_status_frota(driver)
            proximo_frota = time.time() + (TEMPO_FROTA * 60)
            
        # --- CORRIDAS (30 min) ---
        agora = time.time()
        if agora >= proximo_corridas:
            tarefa_corridas(driver)
            proximo_corridas = time.time() + (TEMPO_CORRIDAS * 60)
            
        time.sleep(10)