import customtkinter as ctk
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
# ⚙️ CONFIGURAÇÕES
# ==============================================================================

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("green")

ARQUIVO_CONFIG = "sistema_config_v4.json"
ARQUIVO_USUARIOS = "sistema_users_v5.json" # V5 para novas permissões
CAMINHO_PERFIL = os.path.join(os.getcwd(), "Bot_Perfil_Admin_V5")
CAMINHO_IMAGEM = os.path.join(os.getcwd(), "atencao.jpg")

DEFAULT_CONFIG = {
    "url_mapa": "https://paineladmin3.azurewebsites.net/mobfy/vermapa",
    "url_whats": "https://web.whatsapp.com",
    "tarefas": {
        "meta": {"tempo": 5, "grupo": "Diretoria", "ativo": True},
        "frota": {"tempo": 30, "grupo": "Operacional", "ativo": True},
        "offline": {"tempo": 3, "grupo": "Suporte TI", "ativo": True}
    },
    "parametros_meta": {
        "manual": 20, "usar_calendario": True, "pagamento": 40,
        "semana": [20, 15, 15, 20, 30, 35, 25]
    },
    "mensagens": {
        "critico": "🚨 *CRÍTICO*\nPrecisamos de motoristas AGORA!",
        "alerta": "🟡 *ATENÇÃO*\nEstamos chegando no limite.",
        "estavel": "🟢 *ESTÁVEL*\nOperação fluindo bem.",
        "queda_rede": "🚨 *QUEDA DE REDE DETECTADA*\nReiniciem os aparelhos."
    }
}

driver = None
rodando = False

# ==============================================================================
# 🔐 BACKEND
# ==============================================================================

def carregar_config():
    if not os.path.exists(ARQUIVO_CONFIG):
        salvar_config(DEFAULT_CONFIG)
        return DEFAULT_CONFIG
    try:
        with open(ARQUIVO_CONFIG, "r", encoding="utf-8") as f: return json.load(f)
    except: return DEFAULT_CONFIG

def salvar_config(dados):
    with open(ARQUIVO_CONFIG, "w", encoding="utf-8") as f: json.dump(dados, f, indent=4, ensure_ascii=False)

def carregar_usuarios():
    # Admin padrão tem permissão TOTAL ("*")
    default = {"admin": {"pass": hashlib.sha256("admin".encode()).hexdigest(), "perms": ["*"]}}
    if not os.path.exists(ARQUIVO_USUARIOS):
        with open(ARQUIVO_USUARIOS, "w") as f: json.dump(default, f)
        return default
    try:
        with open(ARQUIVO_USUARIOS, "r") as f: return json.load(f)
    except: return default

def salvar_usuarios(users):
    with open(ARQUIVO_USUARIOS, "w") as f: json.dump(users, f, indent=4)

# ==============================================================================
# 🤖 ROBÔ
# ==============================================================================

class RedirecionadorLog:
    def __init__(self, widget): self.widget = widget
    def write(self, text):
        if self.widget:
            self.widget.configure(state="normal")
            self.widget.insert("end", text)
            self.widget.see("end")
            self.widget.configure(state="disabled")
    def flush(self): pass

def iniciar_driver():
    print(">> INICIANDO KERNEL V5...")
    opts = webdriver.ChromeOptions()
    opts.add_argument(f"user-data-dir={CAMINHO_PERFIL}")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_experimental_option('excludeSwitches', ['enable-logging'])
    return webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=opts)

def enviar_zap(url_whats, nome_grupo, msg, imagem=False):
    global driver
    try:
        driver.switch_to.window(driver.window_handles[2])
        if "WhatsApp" not in driver.title:
            driver.get(url_whats)
            time.sleep(10)
        
        wait = WebDriverWait(driver, 30)
        try:
            busca = wait.until(EC.element_to_be_clickable((By.XPATH, '//div[@contenteditable="true"][@data-tab="3"]')))
            busca.click()
            busca.send_keys(Keys.CONTROL + "a")
            busca.send_keys(Keys.BACKSPACE)
            busca.send_keys(nome_grupo)
            time.sleep(1.5)
            busca.send_keys(Keys.ENTER)
        except:
            print(f"[ERRO] Grupo '{nome_grupo}' não encontrado.")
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
            print(f">> ENVIADO PARA: {nome_grupo}")
        except:
            webdriver.ActionChains(driver).send_keys(Keys.ENTER).perform()

    except Exception as e: print(f"[ERRO ZAP] {e}")

# LOOP PRINCIPAL DO ROBÔ (Igual V4)
def loop_robo(cfg_inicial):
    global driver, rodando
    cfg = carregar_config()
    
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

    print(">> ROBÔ ONLINE V5.")
    t_meta = 0
    t_frota = 0
    t_offline = 0
    dias_pgto = [5, 6, 7, 10, 20, 30, 31]

    while rodando:
        now = time.time()
        cfg = carregar_config()
        
        # TAREFA META
        if cfg["tarefas"]["meta"]["ativo"] and now >= t_meta:
            try:
                hoje = datetime.datetime.now()
                meta_alvo = cfg["parametros_meta"]["manual"]
                if cfg["parametros_meta"]["usar_calendario"]:
                    if hoje.day in dias_pgto: meta_alvo = cfg["parametros_meta"]["pagamento"]
                    else: meta_alvo = cfg["parametros_meta"]["semana"][hoje.weekday()]

                print(f"\n>> [META] Analisando (Alvo: {meta_alvo}%)...")
                driver.switch_to.window(driver.window_handles[1])
                if "vermapa" not in driver.current_url: driver.get(cfg["url_mapa"])
                
                livres = len(driver.find_elements(By.CSS_SELECTOR, "img[src*='verde']"))
                ocupados = len(driver.find_elements(By.CSS_SELECTOR, "img[src*='vermelho']")) + \
                           len(driver.find_elements(By.CSS_SELECTOR, "img[src*='ocupado']"))
                pct = (livres / (livres+ocupados) * 100) if (livres+ocupados) > 0 else 0
                
                img_flag = False
                msgs = cfg["mensagens"]
                if pct < meta_alvo:
                    stt, img_flag = msgs["critico"], True
                elif pct < (meta_alvo + 5):
                    stt = msgs["alerta"]
                else:
                    stt = msgs["estavel"]
                
                txt = f"{stt}\n\n📊 *META*: {pct:.1f}% (Alvo: {meta_alvo}%)\n🟢 Livres: {livres} | 🔴 Ocupados: {ocupados}"
                enviar_zap(cfg["url_whats"], cfg["tarefas"]["meta"]["grupo"], txt, img_flag)
                
            except: pass
            t_meta = time.time() + (cfg["tarefas"]["meta"]["tempo"] * 60)

        # TAREFA FROTA
        if cfg["tarefas"]["frota"]["ativo"] and now >= t_frota:
            try:
                print("\n>> [FROTA] Status...")
                driver.switch_to.window(driver.window_handles[1])
                livres = len(driver.find_elements(By.CSS_SELECTOR, "img[src*='verde']"))
                ocupados = len(driver.find_elements(By.CSS_SELECTOR, "img[src*='vermelho']")) + len(driver.find_elements(By.CSS_SELECTOR, "img[src*='ocupado']"))
                off = len(driver.find_elements(By.CSS_SELECTOR, "img[src*='amarelo']"))
                txt = f"🚗 *STATUS*\n🟢 Livres: {livres}\n🔴 Ocupados: {ocupados}\n⚠️ Offline: {off}"
                enviar_zap(cfg["url_whats"], cfg["tarefas"]["frota"]["grupo"], txt, False)
            except: pass
            t_frota = time.time() + (cfg["tarefas"]["frota"]["tempo"] * 60)

        # TAREFA OFFLINE
        if cfg["tarefas"]["offline"]["ativo"] and now >= t_offline:
            try:
                driver.switch_to.window(driver.window_handles[1])
                q = len(driver.find_elements(By.CSS_SELECTOR, "img[src*='pin-amarelo.png']"))
                if q >= 10:
                    enviar_zap(cfg["url_whats"], cfg["tarefas"]["offline"]["grupo"], f"{cfg['mensagens']['queda_rede']}\n(Total: {q})", False)
            except: pass
            t_offline = time.time() + (cfg["tarefas"]["offline"]["tempo"] * 60)

        time.sleep(5)
    print(">> ROBÔ PARADO.")

# ==============================================================================
# 🖥️ INTERFACE V5 (COM PERMISSÕES GRANULARES)
# ==============================================================================

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("MobFY Admin V5 - Gestão de Permissões")
        self.geometry("1100x750")
        self.usuario_atual = None
        self.container = ctk.CTkFrame(self)
        self.container.pack(fill="both", expand=True)
        self.mostrar_login()

    # --- LOGIN ---
    def mostrar_login(self):
        for w in self.container.winfo_children(): w.destroy()
        frame = ctk.CTkFrame(self.container, width=350, height=450)
        frame.place(relx=0.5, rely=0.5, anchor="center")
        ctk.CTkLabel(frame, text="MOBFY V5", font=("Roboto", 24, "bold")).pack(pady=40)
        self.u_entry = ctk.CTkEntry(frame, placeholder_text="Usuário", width=250)
        self.u_entry.pack(pady=10)
        self.p_entry = ctk.CTkEntry(frame, placeholder_text="Senha", show="*", width=250)
        self.p_entry.pack(pady=10)
        ctk.CTkButton(frame, text="ENTRAR", command=self.fazer_login, width=250, height=40, fg_color="#00e676", text_color="black").pack(pady=20)

    def fazer_login(self):
        users = carregar_usuarios()
        u, p = self.u_entry.get(), hashlib.sha256(self.p_entry.get().encode()).hexdigest()
        if u in users and users[u]["pass"] == p:
            self.usuario_atual = {"user": u, "perms": users[u]["perms"]}
            self.mostrar_dashboard()
        else: messagebox.showerror("Erro", "Login Inválido")

    # --- DASHBOARD DINÂMICO ---
    def mostrar_dashboard(self):
        for w in self.container.winfo_children(): w.destroy()
        
        # Sidebar
        sidebar = ctk.CTkFrame(self.container, width=220, corner_radius=0)
        sidebar.pack(side="left", fill="y")
        ctk.CTkLabel(sidebar, text="PAINEL V5", font=("Roboto", 22, "bold")).pack(pady=30)
        
        perms = self.usuario_atual["perms"]
        
        # MENU SEMPRE VISÍVEL
        self.criar_btn(sidebar, "🏠 Monitoramento", "home")
        
        # MENUS CONDICIONAIS (Só aparece se tiver permissão ou for Admin total "*")
        if "config" in perms or "*" in perms:
            self.criar_btn(sidebar, "⚙️ Configurações", "config")
            
        if "msg" in perms or "*" in perms:
            self.criar_btn(sidebar, "💬 Mensagens", "msg")
            
        if "users" in perms or "*" in perms:
            self.criar_btn(sidebar, "👥 Usuários", "users")
        
        ctk.CTkButton(sidebar, text="Sair", fg_color="#ff5252", command=self.mostrar_login).pack(side="bottom", fill="x", padx=10, pady=10)
        
        self.main_area = ctk.CTkFrame(self.container, fg_color="transparent")
        self.main_area.pack(side="right", fill="both", expand=True, padx=20, pady=20)
        self.mudar_aba("home")

    def criar_btn(self, parent, txt, aba):
        ctk.CTkButton(parent, text=txt, fg_color="transparent", anchor="w", command=lambda: self.mudar_aba(aba)).pack(fill="x", pady=5, padx=10)

    def mudar_aba(self, aba):
        for w in self.main_area.winfo_children(): w.destroy()
        if aba == "home": self.render_home()
        elif aba == "config": self.render_config()
        elif aba == "msg": self.render_msg()
        elif aba == "users": self.render_users()

    # --- ABA USUÁRIOS (COM PERMISSÕES EM CHECKBOX) ---
    def render_users(self):
        ctk.CTkLabel(self.main_area, text="GERENCIAR PERMISSÕES", font=("Roboto", 24, "bold")).pack(anchor="w", pady=(0,20))
        
        # Criar Novo
        f_new = ctk.CTkFrame(self.main_area)
        f_new.pack(fill="x", pady=10)
        
        self.n_user = ctk.CTkEntry(f_new, placeholder_text="Novo Login", width=120)
        self.n_user.pack(side="left", padx=5)
        self.n_pass = ctk.CTkEntry(f_new, placeholder_text="Senha", width=120)
        self.n_pass.pack(side="left", padx=5)
        
        # Checkboxes de Permissão
        self.var_p_config = ctk.BooleanVar()
        self.var_p_msg = ctk.BooleanVar()
        self.var_p_users = ctk.BooleanVar()
        
        ctk.CTkCheckBox(f_new, text="Config", variable=self.var_p_config, width=60).pack(side="left", padx=5)
        ctk.CTkCheckBox(f_new, text="Msgs", variable=self.var_p_msg, width=60).pack(side="left", padx=5)
        ctk.CTkCheckBox(f_new, text="Users", variable=self.var_p_users, width=60).pack(side="left", padx=5)
        
        ctk.CTkButton(f_new, text="+ Criar", width=80, command=self.add_user, fg_color="#00e676", text_color="black").pack(side="left", padx=10)
        
        # Lista
        self.scroll_u = ctk.CTkScrollableFrame(self.main_area)
        self.scroll_u.pack(fill="both", expand=True)
        self.update_u_list()

    def update_u_list(self):
        for w in self.scroll_u.winfo_children(): w.destroy()
        users = carregar_usuarios()
        
        # Header
        h = ctk.CTkFrame(self.scroll_u, fg_color="transparent")
        h.pack(fill="x")
        ctk.CTkLabel(h, text="USUÁRIO", width=100, anchor="w", font=("bold", 12)).pack(side="left", padx=5)
        ctk.CTkLabel(h, text="PERMISSÕES ATIVAS", width=300, anchor="w", font=("bold", 12)).pack(side="left", padx=5)

        for u, d in users.items():
            row = ctk.CTkFrame(self.scroll_u)
            row.pack(fill="x", pady=2)
            ctk.CTkLabel(row, text=u, width=100, anchor="w").pack(side="left", padx=5)
            
            perms_str = ", ".join(d["perms"]) if "*" not in d["perms"] else "ACESSO TOTAL (ADMIN)"
            ctk.CTkLabel(row, text=perms_str, width=300, anchor="w", text_color="#00e676").pack(side="left", padx=5)
            
            if "*" not in d["perms"]: # Não deixa deletar admin supremo
                ctk.CTkButton(row, text="🗑️", width=40, fg_color="red", command=lambda x=u: self.del_user(x)).pack(side="right", padx=5)

    def add_user(self):
        u, p = self.n_user.get(), self.n_pass.get()
        if u and p:
            users = carregar_usuarios()
            perms = []
            if self.var_p_config.get(): perms.append("config")
            if self.var_p_msg.get(): perms.append("msg")
            if self.var_p_users.get(): perms.append("users")
            
            users[u] = {"pass": hashlib.sha256(p.encode()).hexdigest(), "perms": perms}
            salvar_usuarios(users)
            self.update_u_list()
            self.n_user.delete(0, "end")
            self.n_pass.delete(0, "end")

    def del_user(self, u):
        if messagebox.askyesno("Confirmar", f"Excluir {u}?"):
            users = carregar_usuarios()
            del users[u]
            salvar_usuarios(users)
            self.update_u_list()

    # --- DEMAIS ABAS (IGUAIS V4) ---
    def render_home(self):
        ctk.CTkLabel(self.main_area, text="MONITORAMENTO", font=("Roboto", 24, "bold")).pack(anchor="w")
        f = ctk.CTkFrame(self.main_area)
        f.pack(fill="x", pady=20)
        self.btn_run = ctk.CTkButton(f, text="INICIAR", fg_color="#00e676", text_color="black", height=50, command=self.toggle)
        self.btn_run.pack(side="left", padx=20, pady=20)
        self.lbl_s = ctk.CTkLabel(f, text="PARADO", text_color="red", font=("bold", 16))
        self.lbl_s.pack(side="left")
        self.log = ctk.CTkTextbox(self.main_area)
        self.log.pack(fill="both", expand=True)
        sys.stdout = RedirecionadorLog(self.log)

    def toggle(self):
        global rodando
        if not rodando:
            rodando = True
            self.btn_run.configure(text="PARAR", fg_color="red")
            self.lbl_s.configure(text="RODANDO", text_color="green")
            t = threading.Thread(target=loop_robo, args=(carregar_config(),))
            t.daemon = True
            t.start()
        else:
            rodando = False
            self.btn_run.configure(text="INICIAR", fg_color="#00e676")
            self.lbl_s.configure(text="PARANDO...", text_color="orange")

    def render_config(self):
        cfg = carregar_config()
        ctk.CTkLabel(self.main_area, text="CONFIGURAÇÕES", font=("Roboto", 24, "bold")).pack(anchor="w", pady=(0,20))
        scroll = ctk.CTkScrollableFrame(self.main_area)
        scroll.pack(fill="both", expand=True)
        self.f_meta = self.block_task(scroll, "📊 META", cfg["tarefas"]["meta"])
        self.f_frota = self.block_task(scroll, "🚗 FROTA", cfg["tarefas"]["frota"])
        self.f_off = self.block_task(scroll, "🚨 OFFLINE", cfg["tarefas"]["offline"])
        self.in_meta = self.add_inp(scroll, "Meta (%):", cfg["parametros_meta"]["manual"])
        ctk.CTkButton(self.main_area, text="SALVAR", command=lambda: self.save_all(cfg)).pack(fill="x", pady=20)

    def block_task(self, p, t, d):
        f = ctk.CTkFrame(p)
        f.pack(fill="x", pady=5)
        ctk.CTkLabel(f, text=t, font=("bold", 12)).pack(anchor="w", padx=10)
        fin = ctk.CTkFrame(f, fg_color="transparent")
        fin.pack(fill="x", padx=10, pady=5)
        ctk.CTkLabel(fin, text="Min:").pack(side="left")
        tm = ctk.CTkEntry(fin, width=50); tm.insert(0, d["tempo"]); tm.pack(side="left", padx=5)
        ctk.CTkLabel(fin, text="Grupo:").pack(side="left")
        gr = ctk.CTkEntry(fin, width=150); gr.insert(0, d["grupo"]); gr.pack(side="left", padx=5)
        at = ctk.BooleanVar(value=d["ativo"])
        ctk.CTkCheckBox(fin, text="On", variable=at).pack(side="right")
        return {"t": tm, "g": gr, "a": at}

    def add_inp(self, p, l, v):
        f = ctk.CTkFrame(p, fg_color="transparent")
        f.pack(fill="x", pady=5)
        ctk.CTkLabel(f, text=l).pack(side="left")
        e = ctk.CTkEntry(f); e.insert(0, str(v)); e.pack(side="right", fill="x", expand=True)
        return e

    def save_all(self, cfg):
        try:
            cfg["tarefas"]["meta"]["tempo"] = int(self.f_meta["t"].get())
            cfg["tarefas"]["meta"]["grupo"] = self.f_meta["g"].get()
            cfg["tarefas"]["meta"]["ativo"] = self.f_meta["a"].get()
            cfg["tarefas"]["frota"]["tempo"] = int(self.f_frota["t"].get())
            cfg["tarefas"]["frota"]["grupo"] = self.f_frota["g"].get()
            cfg["tarefas"]["frota"]["ativo"] = self.f_frota["a"].get()
            cfg["tarefas"]["offline"]["tempo"] = int(self.f_off["t"].get())
            cfg["tarefas"]["offline"]["grupo"] = self.f_off["g"].get()
            cfg["tarefas"]["offline"]["ativo"] = self.f_off["a"].get()
            cfg["parametros_meta"]["manual"] = float(self.in_meta.get())
            salvar_config(cfg)
            messagebox.showinfo("OK", "Salvo!")
        except: messagebox.showerror("Erro", "Dados inválidos")

    def render_msg(self):
        cfg = carregar_config()
        ctk.CTkLabel(self.main_area, text="MENSAGENS", font=("Roboto", 24, "bold")).pack(anchor="w")
        scroll = ctk.CTkScrollableFrame(self.main_area)
        scroll.pack(fill="both", expand=True)
        self.t_c = self.add_txt(scroll, "Crítico:", cfg["mensagens"]["critico"])
        self.t_a = self.add_txt(scroll, "Alerta:", cfg["mensagens"]["alerta"])
        self.t_e = self.add_txt(scroll, "Estável:", cfg["mensagens"]["estavel"])
        ctk.CTkButton(self.main_area, text="SALVAR", command=lambda: self.save_msg(cfg)).pack(fill="x", pady=20)

    def add_txt(self, p, l, v):
        ctk.CTkLabel(p, text=l).pack(anchor="w", pady=(10,0))
        t = ctk.CTkTextbox(p, height=60); t.insert("0.0", v); t.pack(fill="x")
        return t

    def save_msg(self, cfg):
        cfg["mensagens"]["critico"] = self.t_c.get("0.0", "end").strip()
        cfg["mensagens"]["alerta"] = self.t_a.get("0.0", "end").strip()
        cfg["mensagens"]["estavel"] = self.t_e.get("0.0", "end").strip()
        salvar_config(cfg)
        messagebox.showinfo("OK", "Salvo!")

if __name__ == "__main__":
    app = App()
    app.mainloop()