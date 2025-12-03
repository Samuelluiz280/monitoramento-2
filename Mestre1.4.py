import tkinter as tk
from tkinter import scrolledtext, messagebox
import threading
import time
import os
import datetime
import pyperclip
import sys
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

# ==============================================================================
# ⚙️ CONFIGURAÇÕES INICIAIS
# ==============================================================================

# Caminhos
CAMINHO_PERFIL = os.path.join(os.getcwd(), "Bot_Perfil_Interface")
NOME_IMAGEM_ALERTA = "atencao.jpg" 
CAMINHO_IMAGEM = os.path.join(os.getcwd(), NOME_IMAGEM_ALERTA)

# URLs
URL_MAPA = "https://paineladmin3.azurewebsites.net/mobfy/vermapa"
URL_WHATSAPP = "https://web.whatsapp.com"

# Variáveis Globais de Controle
driver = None
rodando = False

# Regras do Calendário (Para o Modo Automático)
DIAS_DE_PAGAMENTO = [5, 6, 7, 10, 20, 30, 31]
META_PAGAMENTO = 40
META_DIA_SEMANA = {0: 20, 1: 15, 2: 15, 3: 20, 4: 30, 5: 35, 6: 25}

# ==============================================================================
# 🧠 LÓGICA DO ROBÔ
# ==============================================================================

class RedirecionadorTexto:
    """ Classe mágica que joga os 'prints' para dentro da janelinha """
    def __init__(self, text_widget):
        self.output = text_widget

    def write(self, string):
        self.output.insert(tk.END, string)
        self.output.see(tk.END) # Rola para baixo automaticamente

    def flush(self):
        pass

def iniciar_driver():
    print("🚀 Iniciando Navegador...")
    options = webdriver.ChromeOptions()
    options.add_argument(f"user-data-dir={CAMINHO_PERFIL}")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_experimental_option('excludeSwitches', ['enable-logging'])
    return webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

def obter_meta_do_dia():
    """ Lógica do Calendário """
    hoje = datetime.datetime.now()
    if hoje.day in DIAS_DE_PAGAMENTO:
        return META_PAGAMENTO
    return META_DIA_SEMANA[hoje.weekday()]

def enviar_whatsapp(mensagem, usar_imagem, grupo):
    global driver
    try:
        driver.switch_to.window(driver.window_handles[2])
        if "WhatsApp" not in driver.title:
            driver.get(URL_WHATSAPP)
            time.sleep(10)

        wait = WebDriverWait(driver, 40)
        
        # Busca Grupo
        try:
            xpath_search = '//div[@contenteditable="true"][@data-tab="3"]'
            search_box = wait.until(EC.element_to_be_clickable((By.XPATH, xpath_search)))
            search_box.click()
            search_box.send_keys(Keys.CONTROL + "a")
            search_box.send_keys(Keys.BACKSPACE)
            search_box.send_keys(grupo)
            time.sleep(1.5)
            search_box.send_keys(Keys.ENTER)
        except:
            print(f"❌ Grupo '{grupo}' não encontrado.")
            return

        # Anexa Imagem
        if usar_imagem and os.path.exists(CAMINHO_IMAGEM):
            print("📸 Anexando imagem...")
            try:
                driver.find_element(By.CSS_SELECTOR, "div[title='Anexar']").click()
                time.sleep(1)
                driver.find_element(By.CSS_SELECTOR, "input[type='file']").send_keys(CAMINHO_IMAGEM)
                time.sleep(2)
            except: pass

        # Envia Texto
        pyperclip.copy(mensagem)
        try:
            webdriver.ActionChains(driver).key_down(Keys.CONTROL).send_keys('v').key_up(Keys.CONTROL).perform()
            time.sleep(1)
            driver.find_element(By.XPATH, "//span[@data-icon='send']").click()
            print("✅ Mensagem Enviada.")
        except:
            # Fallback Enter
            webdriver.ActionChains(driver).send_keys(Keys.ENTER).perform()

    except Exception as e:
        print(f"❌ Erro Zap: {e}")

# --- TAREFAS PRINCIPAIS ---

def tarefa_meta(meta_escolhida, grupo):
    global driver
    print(f"\n📈 Verificando Meta (Alvo: {meta_escolhida}%)...")
    try:
        driver.switch_to.window(driver.window_handles[1])
        if "vermapa" not in driver.current_url: driver.get(URL_MAPA)
        
        livres = len(driver.find_elements(By.CSS_SELECTOR, "img[src*='verde']"))
        vermelhos = len(driver.find_elements(By.CSS_SELECTOR, "img[src*='vermelho']"))
        ocupados = len(driver.find_elements(By.CSS_SELECTOR, "img[src*='ocupado']"))
        offlines = len(driver.find_elements(By.CSS_SELECTOR, "img[src*='amarelo']"))
        
        total_ativos = livres + vermelhos + ocupados
        pct = (livres / total_ativos * 100) if total_ativos > 0 else 0
        
        # Lógica de Alerta
        usar_imagem = False
        if pct < meta_escolhida:
            status = "🔴 *CRÍTICO*"
            acao = "📢 *PRECISAMOS DE MOTORISTAS!*"
            usar_imagem = True
        elif pct < (meta_escolhida + 5):
            status = "🟡 *ALERTA*"
            acao = "No limite da meta."
        else:
            status = "🟢 *ESTÁVEL*"
            acao = "Operação normal."

        msg = (
            f"{status}\n\n"
            f"📊 Atual: *{pct:.1f}%* (Meta: {meta_escolhida}%)\n"
            f"🟢 Livres: {livres}\n"
            f"🔴 Ocupados: {vermelhos + ocupados}\n"
            f"⚠️ Offline: {offlines}\n\n"
            f"{acao}"
        )
        enviar_whatsapp(msg, usar_imagem, grupo)
        
    except Exception as e: print(f"❌ Erro Meta: {e}")

def tarefa_offline(grupo):
    global driver
    try:
        driver.switch_to.window(driver.window_handles[1])
        qtd = len(driver.find_elements(By.CSS_SELECTOR, "img[src*='pin-amarelo.png']"))
        if qtd >= 10:
             print(f"🚨 Queda de rede detectada: {qtd}")
             enviar_whatsapp(f"🚨 *QUEDA DE REDE:* {qtd} offlines!", False, grupo)
    except: pass

# ==============================================================================
# 🧵 THREAD DO ROBÔ (Onde ele roda sem travar a tela)
# ==============================================================================
def loop_do_robo(meta_manual, usar_calendario, grupo):
    global driver, rodando
    
    # Inicia ou reutiliza driver
    if driver is None:
        driver = iniciar_driver()
        driver.get("https://google.com")
        driver.execute_script("window.open('');")
        driver.switch_to.window(driver.window_handles[1])
        driver.get(URL_MAPA)
        driver.execute_script("window.open('');")
        driver.switch_to.window(driver.window_handles[2])
        driver.get(URL_WHATSAPP)
        print("⏳ Aguardando 60s para login...")
        time.sleep(60)
    
    print("🤖 ROBÔ INICIADO!")
    
    t_meta = 0
    t_off = 0
    
    while rodando:
        now = time.time()
        
        # Define qual meta usar nessa volta
        if usar_calendario:
            meta_atual = obter_meta_do_dia()
        else:
            meta_atual = float(meta_manual)
            
        # Tarefa Meta (5 min)
        if now >= t_meta:
            tarefa_meta(meta_atual, grupo)
            t_meta = time.time() + (5 * 60)
            
        # Tarefa Offline (3 min)
        if now >= t_off:
            tarefa_offline(grupo)
            t_off = time.time() + (3 * 60)
            
        time.sleep(5) # Verifica parada a cada 5s

    print("🛑 Robô Parado pelo Usuário.")

# ==============================================================================
# 🎨 INTERFACE GRÁFICA (GUI)
# ==============================================================================
def btn_iniciar_click():
    global rodando
    if rodando:
        return # Já está rodando
    
    grupo = entry_grupo.get()
    meta = entry_meta.get()
    usar_cal = var_calendario.get()
    
    if not grupo:
        messagebox.showwarning("Erro", "Digite o nome do Grupo do WhatsApp!")
        return

    # Bloqueia botões
    btn_iniciar.config(state="disabled", bg="#cccccc")
    btn_parar.config(state="normal", bg="#ffcccc")
    status_lbl.config(text="Status: RODANDO 🟢", fg="green")
    
    rodando = True
    
    # Cria uma Thread separada para o robô não travar a janela
    t = threading.Thread(target=loop_do_robo, args=(meta, usar_cal, grupo))
    t.daemon = True # Fecha a thread se fechar a janela
    t.start()

def btn_parar_click():
    global rodando
    rodando = False
    status_lbl.config(text="Status: PARANDO... 🟠", fg="orange")
    # Reabilita botões após um tempinho (simulado)
    janela.after(2000, reset_botoes)

def reset_botoes():
    btn_iniciar.config(state="normal", bg="#ccffcc")
    btn_parar.config(state="disabled", bg="#cccccc")
    status_lbl.config(text="Status: PARADO 🔴", fg="red")

# --- Montagem da Janela ---
janela = tk.Tk()
janela.title("Painel de Controle - Robô de Monitoramento")
janela.geometry("600x500")

# Redireciona o print para a caixa de texto
text_area = scrolledtext.ScrolledText(janela, height=15)
text_area.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)
sys.stdout = RedirecionadorTexto(text_area) # Mágica acontece aqui

frame_controls = tk.Frame(janela, pady=10)
frame_controls.pack(fill=tk.X)

# Grupo Whats
tk.Label(frame_controls, text="Grupo WhatsApp:").grid(row=0, column=0, padx=5)
entry_grupo = tk.Entry(frame_controls, width=20)
entry_grupo.insert(0, "Teste")
entry_grupo.grid(row=0, column=1, padx=5)

# Checkbox Calendário
var_calendario = tk.BooleanVar()
var_calendario.set(False) # Padrão desligado para você digitar a meta
chk_cal = tk.Checkbutton(frame_controls, text="Usar Calendário Automático", variable=var_calendario)
chk_cal.grid(row=1, column=0, columnspan=2, pady=5)

# Meta Manual
tk.Label(frame_controls, text="Ou digite a Meta (%):").grid(row=2, column=0, padx=5)
entry_meta = tk.Entry(frame_controls, width=10)
entry_meta.insert(0, "20")
entry_meta.grid(row=2, column=1, padx=5, sticky="w")

# Botões
frame_btns = tk.Frame(janela, pady=10)
frame_btns.pack()

btn_iniciar = tk.Button(frame_btns, text="▶ INICIAR ROBÔ", bg="#ccffcc", font=("Arial", 12, "bold"), command=btn_iniciar_click)
btn_iniciar.pack(side=tk.LEFT, padx=20)

btn_parar = tk.Button(frame_btns, text="⏹ PARAR", bg="#cccccc", font=("Arial", 12), state="disabled", command=btn_parar_click)
btn_parar.pack(side=tk.LEFT, padx=20)

status_lbl = tk.Label(janela, text="Status: PARADO 🔴", fg="red", font=("Arial", 10, "bold"))
status_lbl.pack(pady=5)

janela.mainloop()