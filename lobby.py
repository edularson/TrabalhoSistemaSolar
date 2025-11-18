from ursina import *
import random

# 1. Configuração Inicial
app = Ursina()

# --- VARIÁVEIS DE CONFIGURAÇÃO ---
VELOCIDADE_NAVE = 20
VELOCIDADE_ORBITA = 0.02
DISTANCIA_INTERACAO = 25 # Aumentei um pouco para facilitar
SENSIBILIDADE_MOUSE = 40 # <-- NOVO: Controla a velocidade do giro da visão

# --- ELEMENTOS DA CENA 3D (LOBBY) ---

# O Sol
sun_visual = Entity(model='sphere', 
                    scale=10,
                    texture='assets/Sun.jpg',
                    color=color.yellow, 
                    shader='unlit')

# Planeta 1: Netuno
neptune = Entity(model='sphere',
                 texture='assets/Netuno.png', 
                 scale=5, 
                 position=(60, 0, 0))

# Propriedades do Planeta
neptune.name = 'Netuno'
neptune.orbit_angle = 0
neptune.orbit_radius = 60
neptune.unlocked = True

# O céu
sky = Sky(texture='assets/Estrela.jpg')

# --- SISTEMA DE BALÃO DE FALA (GIBI) ---
# Criamos um objeto pai para o balão ser o "container"
interaction_bubble = Entity(enabled=False, billboard=True) 

# O fundo branco (o papel do balão)
bubble_bg = Entity(parent=interaction_bubble,
                   model='quad',
                   color=color.white,
                   scale=(6, 3)) 

# O texto preto dentro do balão
bubble_text = Text(parent=interaction_bubble,
                   text=f'<black><b>{neptune.name}</b>\n[ENTER] Entrar', 
                   origin=(0, 0),
                   scale=8, 
                   position=(0,0,-0.1)) 


# Agrupador LOBBY
lobby_3d = Entity(children=[sun_visual, neptune, sky, interaction_bubble])

# --- ELEMENTOS DA FASE 2D (DROP-AND-CATCH) ---
game_2d_elements = Entity(enabled=False)

catcher = Entity(parent=game_2d_elements,
                 model='quad', color=color.white, scale=(0.2, 0.05),
                 position=(0, -0.4, 0), collider='box')

item = Entity(parent=game_2d_elements,
              model='circle', color=color.cyan, scale=0.05,
              position=(0, 0.5), collider='box')

# --- GERENCIAMENTO DE ESTADO ---
estado_atual = "LOBBY" 

# <-- NOVO: Trava o mouse no centro da tela ao iniciar
mouse.locked = True 

def start_game_2d():
    global estado_atual
    print("INICIANDO FASE NETUNO!")
    estado_atual = "MINIGAME"
    
    lobby_3d.enabled = False
    interaction_bubble.enabled = False 
    
    game_2d_elements.enabled = True
    camera.orthographic = True
    camera.fov = 1
    
    mouse.locked = False # <-- NOVO: Solta o mouse para o minigame

def start_lobby():
    global estado_atual
    print("VOLTANDO PARA O LOBBY!")
    estado_atual = "LOBBY"
    
    lobby_3d.enabled = True
    
    game_2d_elements.enabled = False
    camera.orthographic = False
    camera.fov = 90
    
    mouse.locked = True # <-- NOVO: Prende o mouse de volta no lobby

# --- LÓGICA PRINCIPAL ---

def update():
    # 1. LÓGICA DE ÓRBITA
    if lobby_3d.enabled:
        neptune.orbit_angle += time.dt * VELOCIDADE_ORBITA
        neptune.x = neptune.orbit_radius * cos(neptune.orbit_angle)
        neptune.z = neptune.orbit_radius * sin(neptune.orbit_angle)

    # 2. CONTROLES DA NAVE (LOBBY)
    if estado_atual == "LOBBY":
        
        # --- NOVO: MIRA COM O MOUSE ---
        # Gira a câmera baseado no movimento do mouse
        camera.rotation_y += mouse.velocity[0] * SENSIBILIDADE_MOUSE
        camera.rotation_x -= mouse.velocity[1] * SENSIBILIDADE_MOUSE
        
        # --- NOVO: MOVIMENTAÇÃO HÍBRIDA ---
        # Frente: W ou Botão Esquerdo do Mouse
        input_frente = held_keys['w'] or held_keys['left mouse']
        # Trás: S ou Botão Direito do Mouse
        input_tras = held_keys['s'] or held_keys['right mouse']
        
        # Aplica o movimento na direção que a câmera está olhando
        if input_frente:
            camera.position += camera.forward * VELOCIDADE_NAVE * time.dt
        if input_tras:
            camera.position += camera.back * VELOCIDADE_NAVE * time.dt
            
        # Lados e Vertical (Teclado)
        if held_keys['d']: camera.position += camera.right * VELOCIDADE_NAVE * time.dt
        if held_keys['a']: camera.position += camera.left * VELOCIDADE_NAVE * time.dt
        if held_keys['space']: camera.position += camera.up * VELOCIDADE_NAVE * time.dt
        if held_keys['shift']: camera.position += camera.down * VELOCIDADE_NAVE * time.dt

        # 3. SISTEMA DE INTERAÇÃO E BALÃO
        dist = distance(camera.position, neptune.world_position)
        
        # Ajustamos a posição do balão
        interaction_bubble.position = neptune.world_position + Vec3(0, 6, 0) # Subi um pouco mais a altura
        
        # Força o balão a olhar para o jogador (correção do billboard)
        interaction_bubble.look_at(camera, axis='forward')
        interaction_bubble.rotation_y += 180 # Corrige o espelhamento se necessário
        
        if dist < DISTANCIA_INTERACAO and neptune.unlocked:
            interaction_bubble.enabled = True
        else:
            interaction_bubble.enabled = False

    # 4. LÓGICA DO MINIGAME 2D
    if estado_atual == "MINIGAME":
        catcher.x += held_keys['d'] * time.dt * 0.5
        catcher.x -= held_keys['a'] * time.dt * 0.5
        
        item.y -= time.dt * 0.2
        if item.y < -0.5: 
            item.y = 0.5
            item.x = random.uniform(-0.4, 0.4)
        
        if item.intersects(catcher).hit:
            item.y = 0.5
            item.x = random.uniform(-0.4, 0.4)
            
        if held_keys['q']: 
            start_lobby()

def input(key):
    # Tecla de emergência para soltar o mouse (ESC)
    if key == 'escape':
        mouse.locked = not mouse.locked

    if interaction_bubble.enabled and key == 'enter':
        start_game_2d()

app.run()