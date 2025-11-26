from ursina import *
# IMPORTANTE: Importar o shader simples para corrigir o bug de tela preta no Mac
from ursina.shaders import unlit_shader 
import random

app = Ursina()

# --- CONFIGURAÇÕES ---
VELOCIDADE_NAVE = 20
VELOCIDADE_ORBITA_NETUNO = 0.02
DISTANCIA_INTERACAO = 50
SENSIBILIDADE_MOUSE = 40

# --- CENA 3D (LOBBY) ---
# Adicionei unlit_shader aqui também para garantir que o Sol brilhe
sun_visual = Entity(model='sphere', 
                    scale=10, 
                    color=color.yellow, 
                    texture='assets/Sun.jpg',
                    shader=unlit_shader) 

sky = Sky(texture='assets/Estrela.jpg')

neptune = Entity(model='sphere', 
                 texture='assets/Netuno.png', 
                 scale=5, 
                 position=(60, 0, 0),
                 shader=unlit_shader) # Garante que o planeta apareça mesmo sem luz
neptune.name = 'Netuno'
neptune.orbit_angle = 0
neptune.orbit_radius = 60
neptune.unlocked = True

# Balão
interaction_bubble = Entity(enabled=False)
bubble_bg = Entity(parent=interaction_bubble, model='quad', color=color.white, scale=(8, 4), double_sided=True, shader=unlit_shader)
bubble_text = Text(parent=interaction_bubble, text=f'<black><b>{neptune.name}</b>\n[ENTER] Entrar', origin=(0, 0), scale=10, position=(0,0,-0.1))

lobby_3d = Entity(children=[sun_visual, neptune, sky, interaction_bubble])

# --- CENA 2D (MINIGAME) ---
game_2d_elements = Entity(enabled=False)

# CORREÇÃO 1: Fundo com unlit_shader (ignora luz/sombra)
bg_2d = Entity(parent=game_2d_elements, 
               model='quad', 
               color=color.hex('#000022'), 
               scale=(30, 15), # Aumentei para garantir que cubra a tela toda
               z=1, 
               shader=unlit_shader) 

# CORREÇÃO 2: Jogador com unlit_shader
catcher = Entity(parent=game_2d_elements, 
                 model='quad', 
                 texture='white_cube', 
                 color=color.cyan, 
                 scale=(0.2, 0.05), 
                 position=(0, -0.4, -1), 
                 collider='box',
                 shader=unlit_shader)

score_text = Text(parent=game_2d_elements, text='Cristais: 0 / 30', position=(-0.85, 0.45), scale=2)
win_text = Text(parent=game_2d_elements, text='FASE CONCLUÍDA!', origin=(0,0), scale=3, enabled=False, color=color.green)

# --- VARIÁVEIS ---
estado_atual = "LOBBY"
mouse.locked = True
pontuacao = 0
META_PONTOS = 30
itens_caindo = [] 
timer_spawn = 0   

# --- FUNÇÕES ---

def start_game_2d():
    global estado_atual, pontuacao, itens_caindo, timer_spawn
    print(f"INICIANDO FASE {neptune.name}!")
    
    estado_atual = "MINIGAME"
    lobby_3d.enabled = False
    interaction_bubble.enabled = False
    game_2d_elements.enabled = True
    
    camera.orthographic = True
    camera.fov = 1
    # CORREÇÃO 3: Afastar a câmera para garantir que ela veja o fundo e os itens
    camera.position = (0, 0, -20) 
    mouse.locked = False
    
    pontuacao = 0
    score_text.text = f'Cristais: {pontuacao} / {META_PONTOS}'
    win_text.enabled = False
    catcher.enabled = True
    catcher.x = 0
    
    for i in itens_caindo:
        destroy(i)
    itens_caindo = []

def start_lobby():
    global estado_atual
    print("VOLTANDO PARA O LOBBY!")
    
    estado_atual = "LOBBY"
    lobby_3d.enabled = True
    game_2d_elements.enabled = False
    
    camera.orthographic = False
    camera.fov = 90
    mouse.locked = True
    
    # Reposiciona a nave perto de Netuno, mas olhando para ele
    camera.position = neptune.world_position + Vec3(-20, 0, -20)
    camera.look_at(neptune)

def spawn_item():
    # CORREÇÃO 4: Itens com unlit_shader
    novo_item = Entity(parent=game_2d_elements,
                       model='circle', 
                       color=color.white,
                       scale=0.04,
                       position=(random.uniform(-0.8, 0.8), 0.6, -1), 
                       collider='box',
                       shader=unlit_shader)
    itens_caindo.append(novo_item)

# --- UPDATE ---

def update():
    global timer_spawn, pontuacao, itens_caindo
    
    # LOBBY
    if lobby_3d.enabled:
        neptune.orbit_angle += time.dt * VELOCIDADE_ORBITA_NETUNO
        neptune.x = neptune.orbit_radius * cos(neptune.orbit_angle)
        neptune.z = neptune.orbit_radius * sin(neptune.orbit_angle)

        if estado_atual == "LOBBY":
            # Mouse Look
            camera.rotation_y += mouse.velocity[0] * SENSIBILIDADE_MOUSE
            camera.rotation_x -= mouse.velocity[1] * SENSIBILIDADE_MOUSE
            
            # Movimento
            input_frente = held_keys['w'] or held_keys['left mouse']
            input_tras = held_keys['s'] or held_keys['right mouse']
            
            if input_frente: camera.position += camera.forward * VELOCIDADE_NAVE * time.dt
            if input_tras: camera.position += camera.back * VELOCIDADE_NAVE * time.dt
            if held_keys['d']: camera.position += camera.right * VELOCIDADE_NAVE * time.dt
            if held_keys['a']: camera.position += camera.left * VELOCIDADE_NAVE * time.dt
            if held_keys['space']: camera.position += camera.up * VELOCIDADE_NAVE * time.dt
            if held_keys['shift']: camera.position += camera.down * VELOCIDADE_NAVE * time.dt

            # Balão
            dist = distance(camera.position, neptune.world_position)
            interaction_bubble.position = neptune.world_position + Vec3(0, 7, 0)
            
            if dist < DISTANCIA_INTERACAO and neptune.unlocked:
                interaction_bubble.enabled = True
                interaction_bubble.look_at(camera)
                interaction_bubble.rotation_y += 180
                interaction_bubble.rotation_x = 0
                interaction_bubble.rotation_z = 0
            else:
                interaction_bubble.enabled = False

    # MINIGAME
    if estado_atual == "MINIGAME" and not win_text.enabled:
        catcher.x += held_keys['d'] * time.dt * 0.8
        catcher.x -= held_keys['a'] * time.dt * 0.8
        catcher.x = clamp(catcher.x, -0.8, 0.8) 

        timer_spawn += time.dt
        if timer_spawn > 0.8: 
            spawn_item()
            timer_spawn = 0

        for item in itens_caindo[:]: 
            item.y -= time.dt * 0.4 
            
            if item.intersects(catcher).hit:
                pontuacao += 1
                score_text.text = f'Cristais: {pontuacao} / {META_PONTOS}'
                destroy(item)
                itens_caindo.remove(item)
                
                if pontuacao >= META_PONTOS:
                    win_text.enabled = True
                    catcher.enabled = False 
                    for i in itens_caindo: destroy(i)
                    itens_caindo = []
                    invoke(start_lobby, delay=3) 
            
            elif item.y < -0.6:
                destroy(item)
                itens_caindo.remove(item)

    if held_keys['q'] and estado_atual == "MINIGAME":
        start_lobby()

def input(key):
    if key == 'escape':
        mouse.locked = not mouse.locked
    if interaction_bubble.enabled and key == 'enter':
        start_game_2d()

app.run()