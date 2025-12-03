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
# 🎨 CORES E ESTILO (VISUAL MATRIX / TERMINAL)
# ==============================================================================

COR_FUNDO = "#1e1e1e"       # Cinza muito escuro (Janela Geral)
COR_PAINEL = "#2d2d2d"      # Cinza (Painéis de controle)
COR_TEXTO = "#ffffff"       # Branco (Texto dos menus)
COR_TEXTO_SEC = "#cccccc"   # Cinza Claro (Legendas)

# --- AQUI ESTÁ A MUDANÇA QUE VOCÊ PEDIU ---
COR_CONSOLE = "#000000"     # PRETO TOTAL (Fundo do Log)
COR_CONSOLE_TXT = "#00FF00" # VERDE NEON (Letra do Log)

COR_ACCENT = "#00e676"      # Verde (Botão Iniciar)
COR_ERROR = "#ff5252"       # Vermelho (Botão Parar)

FONTE_TITULO = ("Segoe UI", 16, "bold")
FONTE_TEXTO = ("Segoe UI", 10)
FONTE_CONSOLE = ("Consolas", 10, "bold") # Fonte monoespaçada estilo terminal

# ==============================================================================
# ⚙️ CONFIGURAÇÕES LÓGICAS
# ==============================================================================

CAMINHO_PERFIL = os.path.join(os.getcwd(), "Bot_Perfil_Matrix")
NOME_IMAGEM_ALERTA = "atencao.jpg" 
CAMINHO_IMAGEM = os.path.join(os.getcwd(), NOME_IMAGEM_ALERTA)

URL_MAPA = "https://paineladmin3.azurewebsites.net/mobfy/vermapa"
URL_WHATSAPP = "https://web.whatsapp.com"

driver = None
rodando = False

DIAS_DE_PAGAMENTO = [5, 6, 7, 10, 20, 30, 31]
META_PAGAMENTO = 40
META_DIA_SEMANA = {0: 20, 1: 15, 2: 15, 3: 20, 4: 30, 5: 35, 6: 25}

# ==============================================================================
# 🧠 LÓGICA DO ROBÔ
# ==============================================================================

class RedirecionadorTexto:
    def __init__(self, text_widget):
        self.output = text_widget

    def write(self, string):
        try:
            self.output.insert(tk.END, string)
            self.output.see(tk.END)
        except: pass

    def flush(self): pass

def iniciar_driver():
    print(">> INICIALIZANDO KERNEL DO CHROME...") # Mensagem estilo hacker
    options = webdriver.ChromeOptions()
    options.add_argument(f"user-data-dir={CAMINHO_PERFIL}")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_experimental_option('excludeSwitches', ['enable-logging'])
    return webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

def obter_meta_do_dia():
    hoje = datetime.datetime.now()
    if hoje.day in DIAS_DE_PAGAMENTO: return META_PAGAMENTO
    return META_DIA_SEMANA[hoje.weekday()]

def enviar_whatsapp(mensagem, usar_imagem, grupo):
    global driver
    try:
        print(f">> ACESSANDO WHATSAPP SECURE SHELL... GRUPO: {grupo}")
        driver.switch_to.window(driver.window_handles[2])
        if "WhatsApp" not in driver.title:
            driver.get(URL_WHATSAPP)
            time.sleep(10)

        wait = WebDriverWait(driver, 40)
        try:
            xp_search = '//div[@contenteditable="true"][@data-tab="3"]'
            search = wait.until(EC.element_to_be_clickable((By.XPATH, xp_search)))
            search.click()
            search.send_keys(Keys.CONTROL + "a")
            search.send_keys(Keys.BACKSPACE)
            search.send_keys(grupo)
            time.sleep(1.5)
            search.send_keys(Keys.ENTER)
        except:
            print(f"[ERRO] GRUPO '{grupo}' NÃO LOCALIZADO.")
            return

        if usar_imagem and os.path.exists(CAMINHO_IMAGEM):
            print(">> UPLOAD DE IMAGEM INICIADO...")
            try:
                driver.find_element(By.CSS_SELECTOR, "div[title='Anexar']").click()
                time.sleep(1)
                driver.find_element(By.CSS_SELECTOR, "input[type='file']").send_keys(CAMINHO_IMAGEM)
                time.sleep(2)
            except: pass

        pyperclip.copy(mensagem)
        try:
            webdriver.ActionChains(driver).key_down(Keys.CONTROL).send_keys('v').key_up(Keys.CONTROL).perform()
            time.sleep(1)
            driver.find_element(By.XPATH, "//span[@data-icon='send']").click()
            print(">> MENSAGEM ENVIADA COM SUCESSO.")
        except:
            webdriver.ActionChains(driver).send_keys(Keys.ENTER).perform()

    except Exception as e: print(f"[ERRO CRÍTICO] ZAP FALHOU: {e}")

def tarefa_meta(meta_alvo, grupo):
    global driver
    print(f"\n>> EXECUTANDO ANÁLISE DE META (TARGET: {meta_alvo}%)...")
    try:
        driver.switch_to.window(driver.window_handles[1])
        if "vermapa" not in driver.current_url: driver.get(URL_MAPA)
        
        livres = len(driver.find_elements(By.CSS_SELECTOR, "img[src*='verde']"))
        vermelhos = len(driver.find_elements(By.CSS_SELECTOR, "img[src*='vermelho']"))
        ocupados = len(driver.find_elements(By.CSS_SELECTOR, "img[src*='ocupado']"))
        offlines = len(driver.find_elements(By.CSS_SELECTOR, "img[src*='amarelo']"))
        
        total = livres + vermelhos + ocupados
        pct = (livres / total * 100) if total > 0 else 0
        
        imagem = False
        if pct < meta_alvo:
            stt = "🔴 *CRÍTICO*"
            acao = "📢 *FALTA MOTORISTA!*"
            imagem = True
        elif pct < (meta_alvo + 5):
            stt = "🟡 *ALERTA*"
            acao = "No limite."
        else:
            stt = "🟢 *ESTÁVEL*"
            acao = "Operação Ok."

        print(f"   [DADOS] LIVRES: {livres} | OCUPADOS: {vermelhos+ocupados} | TAXA: {pct:.1f}%")

        msg = (f"{stt}\n\n📊 Atual: *{pct:.1f}%* (Meta: {meta_alvo}%)\n"
               f"🟢 Livres: {livres}\n🔴 Ocupados: {vermelhos + ocupados}\n"
               f"⚠️ Offline: {offlines}\n\n{acao}")
        
        enviar_whatsapp(msg, imagem, grupo)
    except Exception as e: print(f"[ERRO] FALHA NA ANÁLISE: {e}")

def tarefa_offline(grupo):
    global driver
    try:
        driver.switch_to.window(driver.window_handles[1])
        q = len(driver.find_elements(By.CSS_SELECTOR, "img[src*='pin-amarelo.png']"))
        if q >= 10: enviar_whatsapp(f"🚨 *QUEDA REDE:* {q} offlines!", False, grupo)
    except: pass

def loop_robo(meta_man, usar_cal, grupo):
    global driver, rodando
    if driver is None:
        driver = iniciar_driver()
        driver.get("https://google.com")
        driver.execute_script("window.open('');")
        driver.switch_to.window(driver.window_handles[1])
        driver.get(URL_MAPA)
        driver.execute_script("window.open('');")
        driver.switch_to.window(driver.window_handles[2])
        driver.get(URL_WHATSAPP)
        print(">> AGUARDANDO AUTENTICAÇÃO (60s)...")
        time.sleep(60)
    
    print(">> SISTEMA OPERACIONAL. MONITORAMENTO ATIVO.")
    tm = 0
    to = 0
    while rodando:
        agora = time.time()
        meta = obter_meta_do_dia() if usar_cal else float(meta_man)
        
        if agora >= tm:
            tarefa_meta(meta, grupo)
            tm = time.time() + 300
        if agora >= to:
            tarefa_offline(grupo)
            to = time.time() + 180
        time.sleep(5)
    print(">> PROCESSO INTERROMPIDO PELO USUÁRIO.")

# ==============================================================================
# 🎮 INTERFACE GRÁFICA DARK/MATRIX
# ==============================================================================

def iniciar():
    global rodando
    if rodando: return
    g = ent_grupo.get()
    if not g: 
        messagebox.showwarning("Erro de Input", "Defina o Grupo Alvo.")
        return
    
    rodando = True
    btn_ini.config(bg="#333333", fg="gray", state="disabled")
    btn_par.config(bg=COR_ERROR, fg="white", state="normal")
    lbl_status.config(text="● EXECUTANDO", fg=COR_CONSOLE_TXT)
    
    t = threading.Thread(target=loop_robo, args=(ent_meta.get(), var_cal.get(), g))
    t.daemon = True
    t.start()

def parar():
    global rodando
    rodando = False
    lbl_status.config(text="● PARANDO SERVIÇO...", fg="orange")
    janela.after(2000, reset_ui)

def reset_ui():
    btn_ini.config(bg=COR_ACCENT, fg="black", state="normal")
    btn_par.config(bg="#333333", fg="gray", state="disabled")
    lbl_status.config(text="● AGUARDANDO COMANDO", fg="#555555")

# --- Montagem da Janela ---
janela = tk.Tk()
janela.title("Painel de Comando v7.0")
janela.geometry("700x600")
janela.configure(bg=COR_FUNDO)

# Cabeçalho
header = tk.Frame(janela, bg=COR_PAINEL, height=60)
header.pack(fill=tk.X)
tk.Label(header, text="M O B F Y   C O M M A N D   C E N T E R", font=FONTE_TITULO, bg=COR_PAINEL, fg=COR_TEXTO).pack(pady=10)

# Painel de Controle
painel = tk.Frame(janela, bg=COR_FUNDO, pady=20)
painel.pack()

# Inputs
frame_inputs = tk.Frame(painel, bg=COR_FUNDO)
frame_inputs.pack()

tk.Label(frame_inputs, text="TARGET GROUP:", font=FONTE_TEXTO, bg=COR_FUNDO, fg=COR_TEXTO_SEC).grid(row=0, column=0, padx=10, sticky="e")
ent_grupo = tk.Entry(frame_inputs, width=25, font=FONTE_TEXTO, bg=COR_PAINEL, fg=COR_TEXTO, insertbackground="white", bd=0)
ent_grupo.insert(0, "Teste")
ent_grupo.grid(row=0, column=1, ipady=3)

tk.Label(frame_inputs, text="META MANUAL (%):", font=FONTE_TEXTO, bg=COR_FUNDO, fg=COR_TEXTO_SEC).grid(row=1, column=0, padx=10, sticky="e", pady=10)
ent_meta = tk.Entry(frame_inputs, width=10, font=FONTE_TEXTO, bg=COR_PAINEL, fg=COR_TEXTO, insertbackground="white", bd=0)
ent_meta.insert(0, "20")
ent_meta.grid(row=1, column=1, ipady=3, sticky="w")

var_cal = tk.BooleanVar(value=True)
chk = tk.Checkbutton(painel, text="ATIVAR SMART CALENDAR (AUTO)", variable=var_cal, 
                     bg=COR_FUNDO, fg=COR_ACCENT, font=FONTE_TEXTO, selectcolor=COR_PAINEL, activebackground=COR_FUNDO)
chk.pack(pady=10)

# Botões Grandes
frame_btn = tk.Frame(painel, bg=COR_FUNDO)
frame_btn.pack(pady=10)

btn_ini = tk.Button(frame_btn, text="INITIALIZE", font=("Segoe UI", 11, "bold"), bg=COR_ACCENT, fg="black", 
                    width=20, height=2, bd=0, cursor="hand2", command=iniciar)
btn_ini.pack(side=tk.LEFT, padx=10)

btn_par = tk.Button(frame_btn, text="TERMINATE", font=("Segoe UI", 11, "bold"), bg="#333333", fg="gray", 
                    width=15, height=2, bd=0, cursor="hand2", command=parar, state="disabled")
btn_par.pack(side=tk.LEFT, padx=10)

lbl_status = tk.Label(painel, text="● AGUARDANDO COMANDO", font=("Segoe UI", 10, "bold"), bg=COR_FUNDO, fg="#555555")
lbl_status.pack(pady=5)

# Console Log (AQUI ESTÁ A MÁGICA VISUAL)
tk.Label(janela, text="SYSTEM LOGS:", font=("Segoe UI", 8, "bold"), bg=COR_FUNDO, fg=COR_TEXTO_SEC).pack(anchor="w", padx=20)
txt_log = scrolledtext.ScrolledText(janela, height=12, bg=COR_CONSOLE, fg=COR_CONSOLE_TXT, font=FONTE_CONSOLE, bd=0)
txt_log.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 20))

sys.stdout = RedirecionadorTexto(txt_log) # Redireciona prints

janela.mainloop()