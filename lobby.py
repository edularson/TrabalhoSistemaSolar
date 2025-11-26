from ursina import *
from ursina.shaders import unlit_shader
import random
import math
import importlib # Necessário para carregar suas fases externas
import sys # Necessário para manipulação de módulos
import os # Necessário para abrir o outro arquivo

app = Ursina()

# --- CONFIGURAÇÕES GERAIS ---
window.title = "Jornada Solar: O Retorno ao Sol"
window.borderless = False
window.fullscreen = True
window.color = color.black # Fundo preto profundo para o espaço

# ALTERADO: mouse.locked = True faz o mouse ficar preso ao centro e invisível,
# permitindo movimento "infinito" da câmera sem bater nas bordas da tela.
mouse.locked = True 

# --- DADOS DOS PLANETAS ---
# Adicionei o campo 'arquivo': o nome do seu arquivo .py (sem o .py)
dados_planetas = [
    {"nome": "Netuno",  "cor": color.blue,           "escala": 4,  "dist": 160, "desbloqueado": True,  "tex": "Netuno.jpg", "arquivo": "fase_netuno"},
    {"nome": "Urano",   "cor": color.cyan,           "escala": 4,  "dist": 140, "desbloqueado": False, "tex": "Urano.png", "arquivo": "fase_urano"},
    {"nome": "Saturno", "cor": color.rgba(240,230,140,255), "escala": 5.5, "dist": 120, "desbloqueado": False, "tex": "Saturno.png", "arquivo": "fase_saturno"},
    {"nome": "Jupiter", "cor": color.orange,         "escala": 7,  "dist": 95,  "desbloqueado": False, "tex": "Jupiter.png", "arquivo": "fase_jupiter"},
    {"nome": "Marte",   "cor": color.red,            "escala": 2,  "dist": 70,  "desbloqueado": False, "tex": "Marte.pngg", "arquivo": "fase_marte"},
    {"nome": "Terra",   "cor": color.azure,          "escala": 2.2, "dist": 55,  "desbloqueado": False, "tex": "Terra.png", "arquivo": "fase_terra"},
    {"nome": "Venus",   "cor": color.yellow,         "escala": 2,  "dist": 40,  "desbloqueado": False, "tex": "Venus.pngg", "arquivo": "fase_venus"},
    {"nome": "Mercurio","cor": color.gray,           "escala": 1.5, "dist": 28,  "desbloqueado": False, "tex": "Mercurio.pngg", "arquivo": "fase_mercurio"},
    {"nome": "Sol",     "cor": color.gold,           "escala": 15, "dist": 0,   "desbloqueado": False, "tex": "Sun.jpg", "arquivo": "fase_sol"}
]

entidades_planetas = []

# --- ESTADO DO JOGO ---
estado = "LOBBY" 
planeta_atual_index = 0
fase_atual_modulo = None # Variável para guardar o módulo da fase carregada

# --- CENA 3D: O SISTEMA SOLAR (LOBBY) ---

# GERAÇÃO DE ESTRELAS (Fundo Estrelado)
estrelas = []
for _ in range(1000): # Quantidade de estrelas
    # Gera uma direção aleatória
    direcao = Vec3(random.uniform(-1,1), random.uniform(-1,1), random.uniform(-1,1)).normalized()
    # Define uma distância longe (entre 250 e 500 unidades do centro)
    distancia = random.uniform(250, 500)
    
    e = Entity(
        model='quad', 
        position=direcao * distancia,
        scale=random.uniform(0.5, 2), # Tamanho variado
        color=color.white, 
        billboard=True, # Faz a estrela sempre olhar para a câmera (parece uma esfera de longe)
        shader=unlit_shader # Brilha mesmo sem luz
    )
    estrelas.append(e)

class CorpoCeleste(Entity):
    def __init__(self, dados, index):
        super().__init__()
        self.model = 'sphere'
        self.scale = dados['escala']
        self.nome = dados['nome']
        self.cor_original = dados['cor']
        self.textura_original = dados['tex']
        self.distancia_sol = dados['dist']
        self.index = index
        self.shader = unlit_shader
        
        angulo_aleatorio = random.uniform(0, 360)
        self.x = math.cos(math.radians(angulo_aleatorio)) * self.distancia_sol
        self.z = math.sin(math.radians(angulo_aleatorio)) * self.distancia_sol
        
        self.atualizar_visual()

        self.texto_nome = Text(text=self.nome, parent=self, y=1.5, scale=5, billboard=True, color=color.white, enabled=False)

    def atualizar_visual(self):
        # Tenta carregar a textura sempre, para ver o planeta mesmo bloqueado
        try:
            self.texture = self.textura_original
        except:
            self.texture = None

        if dados_planetas[self.index]['desbloqueado']:
            self.color = self.cor_original
        else:
            # Bloqueado: Mistura a cor original com cinza para parecer "apagado/inativo"
            # O fator 0.9 define o quão cinza ele fica (0 = cor original, 1 = cinza total)
            self.color = lerp(self.cor_original, color.gray, 0.9)

    def update(self):
        if estado == "LOBBY" and self.distancia_sol > 0:
            velocidade_orbita = 5 / self.distancia_sol
            self.rotation_y += 10 * time.dt
            angulo_atual = math.atan2(self.z, self.x)
            novo_angulo = angulo_atual + (velocidade_orbita * time.dt)
            self.x = math.cos(novo_angulo) * self.distancia_sol
            self.z = math.sin(novo_angulo) * self.distancia_sol

for i, dados in enumerate(dados_planetas):
    entidades_planetas.append(CorpoCeleste(dados, i))

camera.position = (180, 20, 180)
camera.look_at(entidades_planetas[0])

texto_interacao = Text(text="", position=(0, -0.4), origin=(0, 0), scale=1.5, color=color.white)
texto_objetivo = Text(text="Voe até Netuno para começar!", position=(-0.85, 0.45), scale=1)

# --- MINIGAME GENÉRICO (FALLBACK) ---
# Usado apenas se o arquivo da fase não for encontrado
minigame_group = Entity(enabled=False)
bg_2d = Entity(parent=minigame_group, model='quad', color=color.hex('#000022'), scale=(30, 20), z=1, shader=unlit_shader)
catcher = Entity(parent=minigame_group, model='quad', color=color.cyan, scale=(2, 0.5), position=(0, -3.5, -0.1), collider='box', shader=unlit_shader)
win_msg = Text(parent=minigame_group, text='FASE GENÉRICA CONCLUÍDA!', origin=(0,0), scale=2, enabled=False, color=color.green)
pontuacao_generica = 0
META_PONTOS = 5
itens_caindo = []
timer_spawn = 0

# --- GERENCIAMENTO DE FASES ---

def callback_fase_concluida(vitoria):
    """ Esta função é passada para o arquivo da fase. 
        A fase deve chamar essa função passando True (ganhou) ou False (saiu/perdeu). """
    print(f"Callback recebido da fase. Vitória: {vitoria}")
    if vitoria:
        voltar_ao_lobby(vitoria=True)
    else:
        voltar_ao_lobby(vitoria=False)

def entrar_na_fase(index_planeta):
    global estado, planeta_atual_index, fase_atual_modulo
    
    nome_arquivo = dados_planetas[index_planeta]['arquivo']
    print(f"Tentando carregar fase: {nome_arquivo}")
    
    estado = "CARREGANDO"
    planeta_atual_index = index_planeta
    
    # Esconde Lobby
    for p in entidades_planetas: p.enabled = False
    for s in estrelas: s.enabled = False # Esconde estrelas
    texto_interacao.text = ""
    
    # Tenta importar o módulo externo
    sucesso_importacao = False
    try:
        # Importa dinamicamente (ex: import fase_netuno)
        if nome_arquivo in sys.modules:
            fase_atual_modulo = importlib.reload(sys.modules[nome_arquivo]) # Recarrega se já foi jogado
        else:
            fase_atual_modulo = importlib.import_module(nome_arquivo)
            
        # Verifica se o arquivo tem a função padrão 'iniciar'
        if hasattr(fase_atual_modulo, 'iniciar'):
            estado = "FASE_EXTERNA"
            # Chama a função iniciar do seu arquivo, passando o callback
            fase_atual_modulo.iniciar(callback_fase_concluida)
            sucesso_importacao = True
        else:
            print(f"ERRO: O arquivo {nome_arquivo}.py não tem a função 'iniciar(callback)'.")
            
    except ImportError:
        print(f"AVISO: Arquivo '{nome_arquivo}.py' não encontrado. Usando Minigame Genérico.")
    except Exception as e:
        print(f"ERRO CRÍTICO ao carregar fase: {e}")

    # Se não conseguiu carregar o arquivo, usa o genérico
    if not sucesso_importacao:
        iniciar_minigame_generico()

def iniciar_minigame_generico():
    global estado, pontuacao_generica, itens_caindo
    estado = "MINIGAME_GENERICO"
    minigame_group.enabled = True
    catcher.enabled = True
    win_msg.enabled = False
    pontuacao_generica = 0
    camera.orthographic = True
    camera.fov = 10
    camera.position = (0, 0, -20)
    for i in itens_caindo: destroy(i)
    itens_caindo = []

def voltar_ao_lobby(vitoria=False):
    global estado, fase_atual_modulo
    
    # Se estava numa fase externa, tenta chamar o finalizador dela para limpar a memória
    if estado == "FASE_EXTERNA" and fase_atual_modulo and hasattr(fase_atual_modulo, 'finalizar'):
        try:
            fase_atual_modulo.finalizar()
        except Exception as e:
            print(f"Erro ao finalizar módulo: {e}")

    # Lógica de desbloqueio
    if vitoria:
        proximo_index = planeta_atual_index + 1
        if proximo_index < len(dados_planetas):
            dados_planetas[proximo_index]['desbloqueado'] = True
            entidades_planetas[proximo_index].atualizar_visual()
            texto_objetivo.text = f"Sucesso! Próxima parada: {dados_planetas[proximo_index]['nome']}"
        else:
            texto_objetivo.text = "PARABÉNS! VOCÊ CONQUISTOU O SISTEMA SOLAR!"
    
    estado = "LOBBY"
    
    # Restaura Lobby
    for p in entidades_planetas: p.enabled = True
    for s in estrelas: s.enabled = True # Mostra estrelas
    minigame_group.enabled = False
    
    # Câmera 3D
    camera.orthographic = False
    camera.fov = 90
    p_atual = entidades_planetas[planeta_atual_index]
    camera.position = (p_atual.x + 20, 10, p_atual.z + 20)
    camera.look_at(p_atual)

# --- UPDATE ---
def update():
    global estado, timer_spawn, pontuacao_generica

    # 1. LÓGICA DO LOBBY
    if estado == "LOBBY":
        movimento_nave_lobby()
        checar_interacao_planetas()
        
        # --- NOVO: Voltar para inicio.py ao pressionar ESC ---
        if held_keys['escape']:
            print("Voltando para o início...")
            # Fecha a janela atual
            application.quit()
            # Tenta executar o arquivo inicio.py usando o mesmo interpretador python
            os.system(f'{sys.executable} inicio.py')

    # 2. LÓGICA DO MINIGAME GENÉRICO (Só roda se não achar seu arquivo)
    elif estado == "MINIGAME_GENERICO":
        update_minigame_generico()
    
    # 3. LÓGICA DA FASE EXTERNA
    # Se estado == "FASE_EXTERNA", o update é controlado pelo seu arquivo importado
    # (assumindo que suas entidades lá são criadas via Ursina, elas atualizam sozinhas)

def movimento_nave_lobby():
    velocidade = 40 * time.dt
    if held_keys['shift']: velocidade *= 2
    if held_keys['w']: camera.position += camera.forward * velocidade
    if held_keys['s']: camera.position += camera.back * velocidade
    if held_keys['a']: camera.position += camera.left * velocidade
    if held_keys['d']: camera.position += camera.right * velocidade
    
    # Com mouse.locked = True, mouse.velocity continua funcionando perfeitamente
    camera.rotation_y += mouse.velocity[0] * 40
    camera.rotation_x -= mouse.velocity[1] * 40

def checar_interacao_planetas():
    planeta_proximo = None
    distancia_minima = 25
    for i, p in enumerate(entidades_planetas):
        dist = distance(camera.position, p.position)
        if dist < 50:
            p.texto_nome.enabled = True
            p.texto_nome.look_at(camera)
        else:
            p.texto_nome.enabled = False
        if dist < distancia_minima:
            planeta_proximo = i
    
    if planeta_proximo is not None:
        dados = dados_planetas[planeta_proximo]
        if dados['desbloqueado']:
            texto_interacao.text = f"[ENTER] Entrar em {dados['nome']}"
            if held_keys['enter']:
                entrar_na_fase(planeta_proximo)
        else:
            texto_interacao.text = "BLOQUEADO"
            texto_interacao.color = color.gray
    else:
        texto_interacao.text = ""

def update_minigame_generico():
    global timer_spawn, pontuacao_generica
    if win_msg.enabled: return
    
    if held_keys['d']: catcher.x += 10 * time.dt
    if held_keys['a']: catcher.x -= 10 * time.dt
    
    timer_spawn += time.dt
    if timer_spawn > 0.5:
        itens_caindo.append(Entity(parent=minigame_group, model='circle', color=color.white, scale=0.5, position=(random.uniform(-6,6), 5, -0.1), collider='box', shader=unlit_shader))
        timer_spawn = 0
        
    for item in itens_caindo[:]:
        item.y -= 7 * time.dt
        if item.intersects(catcher).hit:
            pontuacao_generica += 1
            destroy(item)
            itens_caindo.remove(item)
            if pontuacao_generica >= META_PONTOS:
                win_msg.enabled = True
                invoke(voltar_ao_lobby, vitoria=True, delay=2)
        elif item.y < -6:
            destroy(item)
            itens_caindo.remove(item)
            
    if held_keys['escape']: voltar_ao_lobby(False)

app.run()