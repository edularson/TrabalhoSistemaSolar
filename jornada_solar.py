from ursina import *
from ursina.shaders import unlit_shader
import random
import math
import json
import os

app = Ursina()

# --- CONFIGURAÇÕES DA JANELA ---
window.title = "Jornada Solar: Lobby"
window.borderless = False
window.fullscreen = True
window.color = color.black
mouse.locked = True

# --- VARIÁVEIS DE ARQUIVO ---
ARQUIVO_SAVE = "save.json"
ARQUIVO_RESULTADO = "resultado_fase.txt"
ARQUIVO_TRANSICAO = "transicao.txt"

# --- LÓGICA DE SAVE/LOAD ---
def carregar_progresso():
    progresso = {"desbloqueados": [True] + [False]*8, "ultimo_visitado": 0}
    jogo_zerado = False
    
    # Carrega save existente
    if os.path.exists(ARQUIVO_SAVE):
        try:
            with open(ARQUIVO_SAVE, "r") as f:
                progresso = json.load(f)
        except:
            print("Erro ao carregar save. Criando novo.")

    # Processa resultado de fases anteriores
    if os.path.exists(ARQUIVO_RESULTADO):
        with open(ARQUIVO_RESULTADO, "r") as f:
            resultado = f.read().strip()
        
        if resultado == "VITORIA":
            ultimo = progresso.get("ultimo_visitado", 0)
            
            if ultimo == 8:
                jogo_zerado = True
            else:
                proximo = ultimo + 1
                if proximo < 9:
                    progresso["desbloqueados"][proximo] = True
        
        os.remove(ARQUIVO_RESULTADO)
        
        with open(ARQUIVO_SAVE, "w") as f:
            json.dump(progresso, f)
            
    return progresso, jogo_zerado

PROGRESSO, ZEROU_O_JOGO = carregar_progresso()

# --- CONFIGURAÇÃO DOS PLANETAS ---
dados_planetas = [
    {"nome": "Netuno",  "cor": color.blue,           "escala": 4,  "dist": 160, "desbloqueado": True,  "tex": "assets/Netuno.jpg", "arquivo": "fase_netuno"},
    {"nome": "Urano",   "cor": color.cyan,           "escala": 4,  "dist": 140, "desbloqueado": False, "tex": "assets/Urano.png", "arquivo": "fase_urano"},
    {"nome": "Saturno", "cor": color.rgba(240,230,140,255), "escala": 5.5, "dist": 120, "desbloqueado": False, "tex": "assets/Saturno.png", "arquivo": "fase_saturno"},
    {"nome": "Jupiter", "cor": color.orange,         "escala": 7,  "dist": 95,  "desbloqueado": False, "tex": "assets/Jupiter.png", "arquivo": "fase_jupiter"},
    {"nome": "Marte",   "cor": color.red,            "escala": 2,  "dist": 70,  "desbloqueado": False, "tex": "assets/Marte.png", "arquivo": "fase_marte"},
    {"nome": "Terra",   "cor": color.azure,          "escala": 2.2, "dist": 55,  "desbloqueado": False, "tex": "assets/Terra.png", "arquivo": "fase_terra"},
    {"nome": "Venus",   "cor": color.yellow,         "escala": 2,  "dist": 40,  "desbloqueado": False, "tex": "assets/Venus.png", "arquivo": "fase_venus"},
    {"nome": "Mercurio","cor": color.gray,           "escala": 1.5, "dist": 28,  "desbloqueado": False, "tex": "assets/Mercurio.png", "arquivo": "fase_mercurio"},
    {"nome": "Sol",     "cor": color.gold,           "escala": 15, "dist": 0,   "desbloqueado": False, "tex": "assets/Sun.jpg", "arquivo": "fase_sol"}
]

for i, estado in enumerate(PROGRESSO["desbloqueados"]):
    if i < len(dados_planetas):
        dados_planetas[i]["desbloqueado"] = estado

entidades_planetas = []

# --- AMBIENTE 3D (Background) ---
for _ in range(1000):
   direcao = Vec3(random.uniform(-1,1), random.uniform(-1,1), random.uniform(-1,1)).normalized()
   distancia = random.uniform(250, 500)
   Entity(model='quad', position=direcao*distancia, scale=random.uniform(0.5, 2), color=color.white, billboard=True, shader=unlit_shader)

# --- CLASSE DOS CORPOS CELESTES ---
class CorpoCeleste(Entity):
   def __init__(self, dados, index):
       super().__init__()
       self.model = 'sphere'
       self.scale = dados['escala']
       self.nome = dados['nome']
       self.cor_original = dados['cor']
       self.distancia_sol = dados['dist']
       self.index = index
       self.shader = unlit_shader
       
       # Orbitais
       angulo = random.uniform(0, 360)
       self.x = math.cos(math.radians(angulo)) * self.distancia_sol
       self.z = math.sin(math.radians(angulo)) * self.distancia_sol
       
       # Aparência (Textura/Cor)
       try:
           self.texture = dados['tex']
       except:
           pass

       if dados['desbloqueado']:
           self.color = color.white 
       else:
           self.color = color.gray

       # UI do Nome
       self.texto_nome = Text(text=self.nome, parent=self, y=1.5, scale=5, billboard=True, color=color.white, enabled=False)
       self.texto_nome.eternal = True
       
       # Anéis (Saturno)
       if self.nome == "Saturno":
           self.anel = Entity(
               parent=self,
               model=Circle(resolution=64, radius=0.5, thickness=0.2),
               color=color.white,
               scale=2,
               rotation=(85, 0, 25),
               double_sided=True,
               shader=unlit_shader
           )

   def update(self):
       if self.distancia_sol > 0:
           velocidade = 5 / self.distancia_sol
           novo_angulo = math.atan2(self.z, self.x) + (velocidade * time.dt)
           self.x = math.cos(novo_angulo) * self.distancia_sol
           self.z = math.sin(novo_angulo) * self.distancia_sol

for i, dados in enumerate(dados_planetas):
   entidades_planetas.append(CorpoCeleste(dados, i))

# --- INICIALIZAÇÃO DA CÂMERA E UI ---
camera.position = (180, 20, 180)
camera.look_at(entidades_planetas[0])

texto_interacao = Text(text="", position=(0, -0.4), origin=(0, 0), scale=1.5)

# --- UI DE VITÓRIA (FIM DE JOGO) ---
painel_vitoria = Entity(parent=camera.ui, enabled=False)

if ZEROU_O_JOGO:
    painel_vitoria.enabled = True
    fundo = Entity(parent=painel_vitoria, model='quad', scale=(2, 1), color=color.rgba(0,0,0,220))
    Text(parent=painel_vitoria, text="PARABÉNS!", origin=(0,0), y=0.3, scale=3, color=color.gold)
    Text(parent=painel_vitoria, text="Você completou a Jornada Solar!", origin=(0,0), y=0.15, scale=2, color=color.white)
    Text(parent=painel_vitoria, text="O sistema solar está seguro novamente.", origin=(0,0), y=0.0, scale=1.5, color=color.light_gray)
    Text(parent=painel_vitoria, text="Pressione [ESC] para voltar ao Menu", origin=(0,0), y=-0.3, scale=1.2, color=color.white)

# --- TRANSIÇÃO DE CENAS ---
def ir_para_fase(index):
    PROGRESSO["ultimo_visitado"] = index
    with open(ARQUIVO_SAVE, "w") as f:
        json.dump(PROGRESSO, f)
    
    nome_arquivo = dados_planetas[index]['arquivo']
    with open(ARQUIVO_TRANSICAO, "w") as f:
        f.write(nome_arquivo)
    
    application.quit()

# --- LOOP PRINCIPAL (UPDATE) ---
def update():
    # Estado de Fim de Jogo
    if ZEROU_O_JOGO:
        mouse.locked = False
        if held_keys['escape']:
            with open(ARQUIVO_TRANSICAO, "w") as f:
                f.write("menu")
            application.quit()
        return 
    
    # Controles da Câmera
    vel = 40 * time.dt
    if held_keys['shift']: vel *= 2
    if held_keys['w']: camera.position += camera.forward * vel
    if held_keys['s']: camera.position += camera.back * vel
    if held_keys['a']: camera.position += camera.left * vel
    if held_keys['d']: camera.position += camera.right * vel
    
    camera.rotation_y += mouse.velocity[0] * 40
    camera.rotation_x -= mouse.velocity[1] * 40

    # Interação e Seleção de Planetas
    planeta_prox = None
    min_dist = 999
    
    for p in entidades_planetas:
        d = distance(camera.position, p.position)
        if d < 50:
            p.texto_nome.enabled = True
            p.texto_nome.look_at(camera)
            if d < 25 and d < min_dist:
                min_dist = d
                planeta_prox = p
        else:
            p.texto_nome.enabled = False
            
    if planeta_prox:
        dados = dados_planetas[planeta_prox.index]
        if dados['desbloqueado']:
            texto_interacao.text = f"[ENTER] Entrar em {dados['nome']}"
            texto_interacao.color = color.white
            if held_keys['enter']:
                ir_para_fase(planeta_prox.index)
        else:
            texto_interacao.text = f"{dados['nome']} BLOQUEADO"
            texto_interacao.color = color.red
    else:
        texto_interacao.text = ""

    # Menu Principal
    if held_keys['escape']:
        with open(ARQUIVO_TRANSICAO, "w") as f:
            f.write("menu")
        application.quit()

app.run()