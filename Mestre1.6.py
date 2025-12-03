import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox
import json
import os
import threading
import time
import datetime
import hashlib
import sys
import pyperclip
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

# ==============================================================================
# ⚙️ CONFIGURAÇÕES GLOBAIS E ARQUIVOS
# ==============================================================================

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("green")

ARQUIVO_CONFIG = "sistema_config.json"
ARQUIVO_USUARIOS = "sistema_users.json"
CAMINHO_PERFIL = os.path.join(os.getcwd(), "Bot_Perfil_Admin")
CAMINHO_IMAGEM = os.path.join(os.getcwd(), "atencao.jpg")

# Configuração Padrão (Caso o arquivo não exista)
DEFAULT_CONFIG = {
    "url_mapa": "https://paineladmin3.azurewebsites.net/mobfy/vermapa",
    "url_whats": "https://web.whatsapp.com",
    "grupo_whats": "Teste",
    "tempos": {
        "offline": 3,
        "meta": 5
    },
    "mensagens": {
        "critico": "🚨 *CRÍTICO*\nPrecisamos de motoristas AGORA!",
        "alerta": "🟡 *ATENÇÃO*\nEstamos chegando no limite.",
        "estavel": "🟢 *ESTÁVEL*\nOperação fluindo bem.",
        "queda_rede": "🚨 *QUEDA DE REDE DETECTADA*\nReiniciem os aparelhos."
    },
    "metas": {
        "manual": 20,
        "usar_calendario": True,
        "pagamento": 40,
        "semana": [20, 15, 15, 20, 30, 35, 25] # Seg a Dom
    }
}

# Variáveis de Controle do Robô
driver = None
rodando = False
log_widget = None

# ==============================================================================
# 🔐 SISTEMA DE LOGIN E DADOS
# ==============================================================================

def carregar_config():
    if not os.path.exists(ARQUIVO_CONFIG):
        salvar_config(DEFAULT_CONFIG)
        return DEFAULT_CONFIG
    try:
        with open(ARQUIVO_CONFIG, "r", encoding="utf-8") as f:
            return json.load(f)
    except: return DEFAULT_CONFIG

def salvar_config(dados):
    with open(ARQUIVO_CONFIG, "w", encoding="utf-8") as f:
        json.dump(dados, f, indent=4, ensure_ascii=False)

def carregar_usuarios():
    # Cria admin padrão se não existir (Senha: admin)
    default_users = {"admin": {"pass": hashlib.sha256("admin".encode()).hexdigest(), "role": "admin"}}
    if not os.path.exists(ARQUIVO_USUARIOS):
        with open(ARQUIVO_USUARIOS, "w") as f: json.dump(default_users, f)
        return default_users
    try:
        with open(ARQUIVO_USUARIOS, "r") as f: return json.load(f)
    except: return default_users

def salvar_usuarios(users):
    with open(ARQUIVO_USUARIOS, "w") as f: json.dump(users, f, indent=4)

# ==============================================================================
# 🧠 CÉREBRO DO ROBÔ (WORKER)
# ==============================================================================

class RedirecionadorLog:
    def __init__(self, widget):
        self.widget = widget
    def write(self, text):
        if self.widget:
            self.widget.configure(state="normal")
            self.widget.insert(tk.END, text)
            self.widget.see(tk.END)
            self.widget.configure(state="disabled")
    def flush(self): pass

def iniciar_driver():
    print(">> INICIANDO KERNEL DO CHROME...")
    opts = webdriver.ChromeOptions()
    opts.add_argument(f"user-data-dir={CAMINHO_PERFIL}")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_experimental_option('excludeSwitches', ['enable-logging'])
    return webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=opts)

def enviar_zap(cfg, msg, imagem=False):
    global driver
    try:
        driver.switch_to.window(driver.window_handles[2])
        if "WhatsApp" not in driver.title:
            driver.get(cfg["url_whats"])
            time.sleep(10)
        
        wait = WebDriverWait(driver, 30)
        try:
            busca = wait.until(EC.element_to_be_clickable((By.XPATH, '//div[@contenteditable="true"][@data-tab="3"]')))
            busca.click()
            busca.send_keys(Keys.CONTROL + "a")
            busca.send_keys(Keys.BACKSPACE)
            busca.send_keys(cfg["grupo_whats"])
            time.sleep(1.5)
            busca.send_keys(Keys.ENTER)
        except:
            print(f"[ERRO] Grupo '{cfg['grupo_whats']}' não encontrado.")
            return

        if imagem and os.path.exists(CAMINHO_IMAGEM):
            try:
                driver.find_element(By.CSS_SELECTOR, "div[title='Anexar']").click()
                time.sleep(1)
                driver.find_element(By.CSS_SELECTOR, "input[type='file']").send_keys(CAMINHO_IMAGEM)
                time.sleep(2)
            except: pass

        pyperclip.copy(msg)
        try:
            webdriver.ActionChains(driver).key_down(Keys.CONTROL).send_keys('v').key_up(Keys.CONTROL).perform()
            time.sleep(1)
            driver.find_element(By.XPATH, "//span[@data-icon='send']").click()
            print(">> MENSAGEM ENVIADA.")
        except:
            webdriver.ActionChains(driver).send_keys(Keys.ENTER).perform()

    except Exception as e: print(f"[ERRO ZAP] {e}")

def loop_robo(cfg):
    global driver, rodando
    if driver is None:
        driver = iniciar_driver()
        driver.get("https://google.com")
        driver.execute_script("window.open('');")
        driver.switch_to.window(driver.window_handles[1])
        driver.get(cfg["url_mapa"])
        driver.execute_script("window.open('');")
        driver.switch_to.window(driver.window_handles[2])
        driver.get(cfg["url_whats"])
        print(">> AGUARDANDO LOGIN (60s)...")
        time.sleep(60)

    print(">> SISTEMA ONLINE. MONITORAMENTO INICIADO.")
    
    t_meta = 0
    t_off = 0
    dias_pgto = [5, 6, 7, 10, 20, 30, 31]

    while rodando:
        now = time.time()
        
        # Recarrega config em tempo real (permite alteração durante execução)
        cfg_atual = carregar_config()
        
        # Tarefa Meta
        if now >= t_meta:
            try:
                # Calcula Meta
                hoje = datetime.datetime.now()
                meta_alvo = cfg_atual["metas"]["manual"]
                if cfg_atual["metas"]["usar_calendario"]:
                    if hoje.day in dias_pgto: meta_alvo = cfg_atual["metas"]["pagamento"]
                    else: meta_alvo = cfg_atual["metas"]["semana"][hoje.weekday()]

                print(f"\n>> ANALISANDO META (Alvo: {meta_alvo}%)...")
                driver.switch_to.window(driver.window_handles[1])
                if "vermapa" not in driver.current_url: driver.get(cfg_atual["url_mapa"])
                
                livres = len(driver.find_elements(By.CSS_SELECTOR, "img[src*='verde']"))
                ocupados = len(driver.find_elements(By.CSS_SELECTOR, "img[src*='vermelho']")) + \
                           len(driver.find_elements(By.CSS_SELECTOR, "img[src*='ocupado']"))
                off = len(driver.find_elements(By.CSS_SELECTOR, "img[src*='amarelo']"))
                
                total = livres + ocupados
                pct = (livres / total * 100) if total > 0 else 0
                
                img_flag = False
                msgs = cfg_atual["mensagens"]
                
                if pct < meta_alvo:
                    status_txt = msgs["critico"]
                    img_flag = True
                elif pct < (meta_alvo + 5):
                    status_txt = msgs["alerta"]
                else:
                    status_txt = msgs["estavel"]
                
                txt_final = (f"{status_txt}\n\n📊 Atual: *{pct:.1f}%* (Meta: {meta_alvo}%)\n"
                             f"🟢 Livres: {livres}\n🔴 Ocupados: {ocupados}\n⚠️ Offline: {off}")
                
                enviar_zap(cfg_atual, txt_final, img_flag)
                
            except Exception as e: print(f"[ERRO META] {e}")
            
            t_meta = time.time() + (cfg_atual["tempos"]["meta"] * 60)

        # Tarefa Offline
        if now >= t_off:
            try:
                driver.switch_to.window(driver.window_handles[1])
                q = len(driver.find_elements(By.CSS_SELECTOR, "img[src*='pin-amarelo.png']"))
                if q >= 10:
                    enviar_zap(cfg_atual, f"{cfg_atual['mensagens']['queda_rede']}\n(Total: {q})", False)
            except: pass
            
            t_off = time.time() + (cfg_atual["tempos"]["offline"] * 60)
            
        time.sleep(5)
    print(">> ROBÔ PARADO.")

# ==============================================================================
# 🖥️ INTERFACE GRÁFICA (GUI)
# ==============================================================================

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("MobFY Bot Master - Painel de Controle")
        self.geometry("900x650")
        
        # Variável de Sessão
        self.usuario_atual = None # {"role": "admin"}
        
        self.container = ctk.CTkFrame(self)
        self.container.pack(fill="both", expand=True)
        
        self.mostrar_login()

    def mostrar_login(self):
        for widget in self.container.winfo_children(): widget.destroy()
        
        frame = ctk.CTkFrame(self.container, width=350, height=400)
        frame.place(relx=0.5, rely=0.5, anchor="center")
        
        ctk.CTkLabel(frame, text="ACESSO RESTRITO", font=("Roboto", 24, "bold")).pack(pady=30)
        
        self.user_entry = ctk.CTkEntry(frame, placeholder_text="Usuário", width=250)
        self.user_entry.pack(pady=10)
        
        self.pass_entry = ctk.CTkEntry(frame, placeholder_text="Senha", show="*", width=250)
        self.pass_entry.pack(pady=10)
        
        ctk.CTkButton(frame, text="ENTRAR", command=self.fazer_login, width=250, height=40, fg_color="#00e676", text_color="black").pack(pady=20)
        ctk.CTkLabel(frame, text="Padrão: admin / admin", text_color="gray").pack(pady=5)

    def fazer_login(self):
        users = carregar_usuarios()
        u = self.user_entry.get()
        p = hashlib.sha256(self.pass_entry.get().encode()).hexdigest()
        
        if u in users and users[u]["pass"] == p:
            self.usuario_atual = {"user": u, "role": users[u]["role"]}
            self.mostrar_dashboard()
        else:
            messagebox.showerror("Erro", "Usuário ou senha incorretos.")

    def mostrar_dashboard(self):
        for widget in self.container.winfo_children(): widget.destroy()
        
        # --- MENU LATERAL ---
        sidebar = ctk.CTkFrame(self.container, width=200, corner_radius=0)
        sidebar.pack(side="left", fill="y")
        
        ctk.CTkLabel(sidebar, text="PAINEL V8", font=("Roboto", 20, "bold")).pack(pady=30)
        
        btn_home = ctk.CTkButton(sidebar, text="🏠  Monitoramento", fg_color="transparent", anchor="w", command=lambda: self.mudar_aba("home"))
        btn_home.pack(fill="x", pady=5, padx=10)
        
        # Botões restritos para Admin
        state_admin = "normal" if self.usuario_atual["role"] == "admin" else "disabled"
        
        btn_config = ctk.CTkButton(sidebar, text="⚙️  Configurações", fg_color="transparent", anchor="w", state=state_admin, command=lambda: self.mudar_aba("config"))
        btn_config.pack(fill="x", pady=5, padx=10)
        
        btn_msg = ctk.CTkButton(sidebar, text="💬  Mensagens", fg_color="transparent", anchor="w", state=state_admin, command=lambda: self.mudar_aba("msg"))
        btn_msg.pack(fill="x", pady=5, padx=10)
        
        btn_users = ctk.CTkButton(sidebar, text="👥  Usuários", fg_color="transparent", anchor="w", state=state_admin, command=lambda: self.mudar_aba("users"))
        btn_users.pack(fill="x", pady=5, padx=10)
        
        ctk.CTkButton(sidebar, text="🚪  Sair", fg_color="#ff5252", anchor="w", command=self.mostrar_login).pack(side="bottom", fill="x", pady=20, padx=10)
        
        # --- ÁREA PRINCIPAL ---
        self.main_area = ctk.CTkFrame(self.container, fg_color="transparent")
        self.main_area.pack(side="right", fill="both", expand=True, padx=20, pady=20)
        
        self.mudar_aba("home")

    def mudar_aba(self, aba):
        for widget in self.main_area.winfo_children(): widget.destroy()
        
        if aba == "home": self.render_home()
        elif aba == "config": self.render_config()
        elif aba == "msg": self.render_msg()
        elif aba == "users": self.render_users()

    # --- ABA HOME ---
    def render_home(self):
        ctk.CTkLabel(self.main_area, text="STATUS DO SISTEMA", font=("Roboto", 24, "bold")).pack(anchor="w")
        
        frame_status = ctk.CTkFrame(self.main_area)
        frame_status.pack(fill="x", pady=20)
        
        self.btn_iniciar = ctk.CTkButton(frame_status, text="INICIAR ROBÔ", fg_color="#00e676", text_color="black", height=50, font=("Roboto", 14, "bold"), command=self.toggle_robo)
        self.btn_iniciar.pack(side="left", padx=20, pady=20)
        
        self.lbl_status = ctk.CTkLabel(frame_status, text="● PARADO", font=("Roboto", 16, "bold"), text_color="#ff5252")
        self.lbl_status.pack(side="left")
        
        # Log Area
        ctk.CTkLabel(self.main_area, text="Logs de Execução:", text_color="gray").pack(anchor="w")
        self.log_txt = ctk.CTkTextbox(self.main_area, height=300, font=("Consolas", 12))
        self.log_txt.pack(fill="both", expand=True)
        self.log_txt.configure(state="disabled")
        
        # Redireciona print
        sys.stdout = RedirecionadorLog(self.log_txt)

    def toggle_robo(self):
        global rodando
        if not rodando:
            rodando = True
            self.btn_iniciar.configure(text="PARAR ROBÔ", fg_color="#ff5252")
            self.lbl_status.configure(text="● RODANDO", text_color="#00e676")
            cfg = carregar_config()
            t = threading.Thread(target=loop_robo, args=(cfg,))
            t.daemon = True
            t.start()
        else:
            rodando = False
            self.btn_iniciar.configure(text="INICIAR ROBÔ", fg_color="#00e676")
            self.lbl_status.configure(text="● PARANDO...", text_color="orange")

    # --- ABA CONFIGURAÇÕES (ADMIN) ---
    def render_config(self):
        cfg = carregar_config()
        
        ctk.CTkLabel(self.main_area, text="CONFIGURAÇÕES GERAIS", font=("Roboto", 24, "bold")).pack(anchor="w", pady=(0,20))
        
        scroll = ctk.CTkScrollableFrame(self.main_area)
        scroll.pack(fill="both", expand=True)
        
        # Tempos
        ctk.CTkLabel(scroll, text="⏱️ Intervalos (Minutos)", font=("Roboto", 16, "bold")).pack(anchor="w", pady=10)
        self.in_tempo_meta = self.criar_input(scroll, "Verificar Metas:", str(cfg["tempos"]["meta"]))
        self.in_tempo_off = self.criar_input(scroll, "Verificar Offline:", str(cfg["tempos"]["offline"]))
        
        # Metas
        ctk.CTkLabel(scroll, text="🎯 Metas (%)", font=("Roboto", 16, "bold")).pack(anchor="w", pady=10)
        self.in_meta_manual = self.criar_input(scroll, "Meta Manual (Padrão):", str(cfg["metas"]["manual"]))
        self.in_meta_pgto = self.criar_input(scroll, "Meta Dia Pagamento:", str(cfg["metas"]["pagamento"]))
        
        # Whats
        ctk.CTkLabel(scroll, text="📱 WhatsApp", font=("Roboto", 16, "bold")).pack(anchor="w", pady=10)
        self.in_grupo = self.criar_input(scroll, "Nome do Grupo:", cfg["grupo_whats"])
        
        ctk.CTkButton(self.main_area, text="SALVAR ALTERAÇÕES", height=40, command=lambda: self.salvar_configs_gerais(cfg)).pack(fill="x", pady=20)

    def criar_input(self, parent, label, valor):
        f = ctk.CTkFrame(parent, fg_color="transparent")
        f.pack(fill="x", pady=2)
        ctk.CTkLabel(f, text=label, width=150, anchor="w").pack(side="left")
        e = ctk.CTkEntry(f)
        e.insert(0, valor)
        e.pack(side="right", expand=True, fill="x")
        return e

    def salvar_configs_gerais(self, cfg_original):
        try:
            cfg_original["tempos"]["meta"] = int(self.in_tempo_meta.get())
            cfg_original["tempos"]["offline"] = int(self.in_tempo_off.get())
            cfg_original["metas"]["manual"] = float(self.in_meta_manual.get())
            cfg_original["metas"]["pagamento"] = float(self.in_meta_pgto.get())
            cfg_original["grupo_whats"] = self.in_grupo.get()
            
            salvar_config(cfg_original)
            messagebox.showinfo("Sucesso", "Configurações salvas! Entrarão em vigor no próximo ciclo.")
        except Exception as e:
            messagebox.showerror("Erro", f"Valor inválido: {e}")

    # --- ABA MENSAGENS (ADMIN) ---
    def render_msg(self):
        cfg = carregar_config()
        ctk.CTkLabel(self.main_area, text="PERSONALIZAR MENSAGENS", font=("Roboto", 24, "bold")).pack(anchor="w", pady=(0,20))
        
        scroll = ctk.CTkScrollableFrame(self.main_area)
        scroll.pack(fill="both", expand=True)
        
        self.txt_critico = self.criar_area_texto(scroll, "🔴 Crítico (Abaixo da Meta):", cfg["mensagens"]["critico"])
        self.txt_alerta = self.criar_area_texto(scroll, "🟡 Alerta (Perto da Meta):", cfg["mensagens"]["alerta"])
        self.txt_estavel = self.criar_area_texto(scroll, "🟢 Estável (Meta Batida):", cfg["mensagens"]["estavel"])
        self.txt_rede = self.criar_area_texto(scroll, "🚨 Queda de Rede:", cfg["mensagens"]["queda_rede"])
        
        ctk.CTkButton(self.main_area, text="SALVAR MENSAGENS", height=40, command=lambda: self.salvar_msgs(cfg)).pack(fill="x", pady=20)

    def criar_area_texto(self, parent, label, texto):
        ctk.CTkLabel(parent, text=label, font=("Roboto", 14, "bold")).pack(anchor="w", pady=(10,0))
        t = ctk.CTkTextbox(parent, height=60)
        t.insert("0.0", texto)
        t.pack(fill="x", pady=(5,10))
        return t

    def salvar_msgs(self, cfg):
        cfg["mensagens"]["critico"] = self.txt_critico.get("0.0", "end").strip()
        cfg["mensagens"]["alerta"] = self.txt_alerta.get("0.0", "end").strip()
        cfg["mensagens"]["estavel"] = self.txt_estavel.get("0.0", "end").strip()
        cfg["mensagens"]["queda_rede"] = self.txt_rede.get("0.0", "end").strip()
        salvar_config(cfg)
        messagebox.showinfo("Sucesso", "Mensagens atualizadas!")

    # --- ABA USUÁRIOS (ADMIN) ---
    def render_users(self):
        ctk.CTkLabel(self.main_area, text="GERENCIAR ACESSOS", font=("Roboto", 24, "bold")).pack(anchor="w", pady=(0,20))
        
        # Criar Novo
        frame_novo = ctk.CTkFrame(self.main_area)
        frame_novo.pack(fill="x", pady=10)
        
        self.novo_user = ctk.CTkEntry(frame_novo, placeholder_text="Novo Usuário")
        self.novo_user.pack(side="left", padx=5, expand=True, fill="x")
        self.novo_pass = ctk.CTkEntry(frame_novo, placeholder_text="Senha")
        self.novo_pass.pack(side="left", padx=5, expand=True, fill="x")
        
        self.role_var = ctk.StringVar(value="user")
        ctk.CTkComboBox(frame_novo, values=["user", "admin"], variable=self.role_var, width=100).pack(side="left", padx=5)
        
        ctk.CTkButton(frame_novo, text="+ Adicionar", width=100, command=self.add_user).pack(side="left", padx=5)
        
        # Lista
        self.lista_users = ctk.CTkScrollableFrame(self.main_area)
        self.lista_users.pack(fill="both", expand=True, pady=10)
        self.atualizar_lista_users()

    def add_user(self):
        u, p = self.novo_user.get(), self.novo_pass.get()
        if not u or not p: return
        
        users = carregar_usuarios()
        users[u] = {"pass": hashlib.sha256(p.encode()).hexdigest(), "role": self.role_var.get()}
        salvar_usuarios(users)
        self.atualizar_lista_users()
        self.novo_user.delete(0, "end")
        self.novo_pass.delete(0, "end")

    def del_user(self, user_to_del):
        if user_to_del == "admin": 
            messagebox.showerror("Erro", "Não pode deletar o admin principal.")
            return
        users = carregar_usuarios()
        del users[user_to_del]
        salvar_usuarios(users)
        self.atualizar_lista_users()

    def atualizar_lista_users(self):
        for w in self.lista_users.winfo_children(): w.destroy()
        users = carregar_usuarios()
        for u, dados in users.items():
            f = ctk.CTkFrame(self.lista_users)
            f.pack(fill="x", pady=2)
            ctk.CTkLabel(f, text=f"{u} ({dados['role']})", anchor="w").pack(side="left", padx=10)
            if u != "admin":
                ctk.CTkButton(f, text="X", width=30, fg_color="#ff5252", command=lambda x=u: self.del_user(x)).pack(side="right")

if __name__ == "__main__":
    app = App()
    app.mainloop()