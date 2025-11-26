from direct.showbase.ShowBase import ShowBase
from panda3d.core import Vec3, Vec4, CollisionHandlerQueue, CollisionSphere, CollisionNode, CollisionTraverser, TextNode, TransparencyAttrib, AmbientLight, DirectionalLight, WindowProperties
from direct.gui.OnscreenText import OnscreenText
from direct.gui.DirectGui import DirectButton
import random
import sys
import os
import subprocess

OBJETIVO_FRAGMENTO = 20
VELOCIDADE_FRAGMENTO = 0.05
VELOCIDADE_METEORO = 0.06
VELOCIDADE_RAIO = 0.07
POSICAO_Y_JOGADOR = 0
VELOCIDADE_HORIZONTAL = 0.15

MODELO_JOGADOR = "models/fighter"
MODELO_FRAGMENTO = "models/purplecrystal"
MODELO_METEORO = "models/goldcrystal"
MODELO_RAIO = "models/lightning"  # ajuste para o nome do seu modelo
MODELO_PLANO = "models/square"

CAMINHO_FUNDO = os.path.join("imgs/jupiter", "jupiter_fundo.png")
CAMINHO_CHAO = os.path.join("imgs/jupiter", "chao_jupiter.png")
CAMINHO_TEXTURA_FRAGMENTO = "models/purple.png"

class JupiterGame(ShowBase):
    def __init__(self):
        ShowBase.__init__(self)
        props = WindowProperties()
        props.setFullscreen(True)
        props.setSize(self.pipe.getDisplayWidth(), self.pipe.getDisplayHeight())
        self.win.requestProperties(props)
        self.disableMouse()
        self.render.setShaderAuto()
        self.render.setAntialias(1)

        self.camera.setPos(0, -30, 5)
        self.camera.lookAt(0, 0, 0)

        self.setup_lighting()
        self.setup_background()
        self.setup_player()
        self.setup_collisions()
        self.setup_ground()

        self.score = 0
        self.fragments = []
        self.meteors = []
        self.bolts = []

        self.spawn_timer_fragmento = 0
        self.spawn_interval_fragmento = 1.0
        self.spawn_timer_meteoro = 0
        self.spawn_interval_meteoro = 1.6
        self.spawn_timer_raio = 0
        self.spawn_interval_raio = 4.0

        self.player_move_direction = 0
        self.player_move_direction_z = 0

        self.is_paused = False
        self.pause_text = None

        self.lives = 3
        self.game_over_text = None
        self.restart_button = None

        self.accept('escape', sys.exit)
        self.accept('a', self.set_player_movement, [-1])
        self.accept('d', self.set_player_movement, [1])
        self.accept('a-up', self.set_player_movement, [0])
        self.accept('d-up', self.set_player_movement, [0])
        self.accept('w', self.set_player_movement_z, [1])
        self.accept('s', self.set_player_movement_z, [-1])
        self.accept('w-up', self.set_player_movement_z, [0])
        self.accept('s-up', self.set_player_movement_z, [0])
        self.accept('p', self.toggle_pause)

        self.taskMgr.add(self.game_loop, "GameLoop")
        self.taskMgr.add(self.spawn_fragment_task, "SpawnFragmentTask")
        self.taskMgr.add(self.spawn_meteor_task, "SpawnMeteorTask")
        self.taskMgr.add(self.spawn_raio_task, "SpawnRaioTask")

        self.text_object = self.add_text("Fragmentos: 0/20", (-0.95, 0.9))
        self.lives_text = self.add_text("Vidas: 3", (-0.95, 0.8))

    def toggle_pause(self):
        self.is_paused = not self.is_paused
        if self.is_paused:
            self.pause_text = self.add_text("JOGO PAUSADO", (0, 0), align=TextNode.ACenter)
        else:
            if self.pause_text:
                self.pause_text.removeNode()
                self.pause_text = None

    def set_player_movement_z(self, direction):
        self.player_move_direction_z = direction

    def setup_lighting(self):
        ambient_light = AmbientLight("ambient_light")
        ambient_light.setColor(Vec4(0.9, 0.6, 0.3, 1))
        ambient_light_np = self.render.attachNewNode(ambient_light)
        self.render.setLight(ambient_light_np)

        directional_light = DirectionalLight("directional_light")
        directional_light.setColor(Vec4(1.0, 0.8, 0.5, 1))
        directional_light_np = self.render.attachNewNode(directional_light)
        directional_light_np.setHpr(30, -60, 0)
        self.render.setLight(directional_light_np)

    def setup_background(self):
        try:
            texture = self.loader.loadTexture(CAMINHO_FUNDO)
            bg = self.loader.loadModel(MODELO_PLANO)
            bg.reparentTo(self.render2d)
            bg.setScale(self.getAspectRatio(), 1, 1)
            bg.setPos(0, 0, 0)
            bg.setTexture(texture)
            self.camNode.getDisplayRegion(0).setSort(20)
            self.setBackgroundColor(0, 0, 0, 0)
        except Exception as e:
            print(f"⚠️ Aviso: Não foi possível carregar o fundo PNG de Júpiter. Usando cor sólida. Erro: {e}")
            self.setBackgroundColor(0.2, 0.1, 0.0, 1)

    def setup_ground(self):
        self.ground = self.loader.loadModel(MODELO_PLANO)
        self.ground.reparentTo(self.render)
        self.ground.setScale(12, 10, 1)
        self.ground.setPos(0, POSICAO_Y_JOGADOR, -8.0)
        self.ground.setP(-90)
        try:
            texture = self.loader.loadTexture(CAMINHO_CHAO)
            self.ground.setTexture(texture, 1)
        except Exception as e:
            print(f"⚠️ Aviso: Não foi possível carregar o chão de Júpiter. Erro: {e}")

    def setup_player(self):
        self.player = self.loader.loadModel(MODELO_JOGADOR)
        self.player.reparentTo(self.render)
        self.player.setScale(0.05, 0.05, 0.05)
        self.player.setPos(0, POSICAO_Y_JOGADOR, -7.5)
        texture = self.loader.loadTexture("models/texturemap.png")
        self.player.setTexture(texture, 1)

        raio_colisao = 15
        collider = CollisionSphere(0, 0, 0, raio_colisao)
        c_node = CollisionNode('player_collider')
        c_node.addSolid(collider)
        c_node.setFromCollideMask(0x10)
        c_node.setIntoCollideMask(0)
        self.player_c_node_path = self.player.attachNewNode(c_node)

    def set_player_movement(self, direction):
        self.player_move_direction = direction

    def setup_collisions(self):
        self.cTrav = CollisionTraverser()
        self.handler = CollisionHandlerQueue()
        self.cTrav.addCollider(self.player_c_node_path, self.handler)

    def spawn_fragment_task(self, task):
        if self.is_paused:
            return task.cont
        if self.score < OBJETIVO_FRAGMENTO:
            self.spawn_timer_fragmento += globalClock.getDt()
            if self.spawn_timer_fragmento >= self.spawn_interval_fragmento:
                self.create_fragment()
                self.spawn_timer_fragmento = 0
        return task.cont

    def spawn_meteor_task(self, task):
        if self.is_paused:
            return task.cont
        if self.lives > 0 and self.score < OBJETIVO_FRAGMENTO:
            self.spawn_timer_meteoro += globalClock.getDt()
            if self.spawn_timer_meteoro >= self.spawn_interval_meteoro:
                self.create_meteor()
                self.spawn_timer_meteoro = 0
        return task.cont

    def spawn_raio_task(self, task):
        if self.is_paused:
            return task.cont
        if self.lives > 0 and self.score < OBJETIVO_FRAGMENTO:
            self.spawn_timer_raio += globalClock.getDt()
            if self.spawn_timer_raio >= self.spawn_interval_raio:
                self.create_raio()
                self.spawn_timer_raio = 0
        return task.cont

    def create_fragment(self):
        fragment = self.loader.loadModel(MODELO_FRAGMENTO)
        fragment.reparentTo(self.render)
        fragment.setScale(0.008)
        texture = self.loader.loadTexture(CAMINHO_TEXTURA_FRAGMENTO)
        fragment.setTexture(texture, 1)
        x_pos = random.uniform(-15, 15)
        fragment.setPos(x_pos, POSICAO_Y_JOGADOR, 5)
        collider = CollisionSphere(0, 0, 0, 1)
        c_node = CollisionNode('fragment_collider')
        c_node.addSolid(collider)
        c_node.setIntoCollideMask(0x10)
        c_node.setFromCollideMask(0)
        c_node_path = fragment.attachNewNode(c_node)
        c_node_path.setTag('type', 'fragment')
        self.fragments.append(fragment)

    def create_meteor(self):
        meteor = self.loader.loadModel(MODELO_METEORO)
        meteor.reparentTo(self.render)
        meteor.setScale(0.01)
        meteor.setColor(0.5, 0.5, 0.5, 1)
        x_pos = random.uniform(-15, 15)
        meteor.setPos(x_pos, POSICAO_Y_JOGADOR, 5.5)
        collider = CollisionSphere(0, 0, 0, 1.2)
        c_node = CollisionNode('meteor_collider')
        c_node.addSolid(collider)
        c_node.setIntoCollideMask(0x10)
        c_node.setFromCollideMask(0)
        c_node_path = meteor.attachNewNode(c_node)
        c_node_path.setTag('type', 'meteor')
        self.meteors.append(meteor)

    def create_raio(self):
        try:
            raio = self.loader.loadModel(MODELO_RAIO)
        except Exception as e:
            print(f"⚠️ Aviso: Não foi possível carregar o modelo de raio. Usando meteoro como fallback. Erro: {e}")
            raio = self.loader.loadModel(MODELO_METEORO)

        raio.reparentTo(self.render)

        # >>> AQUI: deixamos o raio bem comprido no eixo Z para ocupar a tela inteira verticalmente
        raio.setScale(0.1, 0.012, 25)

        raio.setColor(1.0, 1.0, 0.4, 1)

        x_pos = random.uniform(-15, 15)
        raio.setPos(x_pos, POSICAO_Y_JOGADOR, 6.0)

        vx = random.uniform(-0.18, 0.18)
        if -0.05 < vx < 0.05:
            vx = 0.1 if random.random() < 0.5 else -0.1
        raio.setPythonTag("vx", vx)

        collider = CollisionSphere(0, 0, 0, 1.1)
        c_node = CollisionNode('raio_collider')
        c_node.addSolid(collider)
        c_node.setIntoCollideMask(0x10)
        c_node.setFromCollideMask(0)
        c_node_path = raio.attachNewNode(c_node)
        c_node_path.setTag('type', 'raio')
        self.bolts.append(raio)

    def game_loop(self, task):
        if self.is_paused:
            return task.cont

        dt = globalClock.getDt()

        new_x = self.player.getX() + self.player_move_direction * VELOCIDADE_HORIZONTAL
        new_x = max(min(new_x, 15), -15)
        self.player.setX(new_x)

        new_z = self.player.getZ() + self.player_move_direction_z * VELOCIDADE_HORIZONTAL
        MIN_Z = -7.5
        MAX_Z = 5.0
        new_z = max(min(new_z, MAX_Z), MIN_Z)
        self.player.setZ(new_z)

        fragments_to_remove = []
        meteors_to_remove = []
        bolts_to_remove = []

        for fragment in self.fragments:
            fragment.setHpr(fragment.getH() + dt * 5, fragment.getP(), fragment.getR() + dt * 5)
            fragment.setZ(fragment.getZ() - VELOCIDADE_FRAGMENTO)
            if fragment.getZ() < -9:
                fragments_to_remove.append(fragment)

        for meteor in self.meteors:
            meteor.setHpr(meteor.getH() - dt * 7, meteor.getP(), meteor.getR() + dt * 7)
            meteor.setZ(meteor.getZ() - VELOCIDADE_METEORO)
            if meteor.getZ() < -9:
                meteors_to_remove.append(meteor)

        for raio in self.bolts:
            vx = raio.getPythonTag("vx")
            raio.setZ(raio.getZ() - VELOCIDADE_RAIO)
            raio.setX(raio.getX() + vx)
            if random.random() < 0.03:
                raio.setPythonTag("vx", -vx)
            if raio.getZ() < -9 or raio.getX() < -18 or raio.getX() > 18:
                bolts_to_remove.append(raio)

        self.cTrav.traverse(self.render)
        for entry in self.handler.getEntries():
            node = entry.getIntoNodePath().getParent()
            if node in self.fragments:
                if node not in fragments_to_remove:
                    self.score += 1
                    self.update_score_display()
                    fragments_to_remove.append(node)
            elif node in self.meteors:
                if node not in meteors_to_remove:
                    self.lives -= 1
                    self.update_lives_display()
                    meteors_to_remove.append(node)
            elif node in self.bolts:
                if node not in bolts_to_remove:
                    self.lives -= 1
                    self.update_lives_display()
                    bolts_to_remove.append(node)

        for fragment in fragments_to_remove:
            if fragment in self.fragments:
                self.fragments.remove(fragment)
                fragment.removeNode()

        for meteor in meteors_to_remove:
            if meteor in self.meteors:
                self.meteors.remove(meteor)
                meteor.removeNode()

        for raio in bolts_to_remove:
            if raio in self.bolts:
                self.bolts.remove(raio)
                raio.removeNode()

        # VERIFICAÇÃO DE VITÓRIA
        if self.score >= OBJETIVO_FRAGMENTO and self.lives > 0:
            self.taskMgr.remove("GameLoop")
            self.taskMgr.remove("SpawnFragmentTask")
            self.taskMgr.remove("SpawnMeteorTask")
            self.taskMgr.remove("SpawnRaioTask")
            self.add_text("NÍVEL 4 CONCLUÍDO! PRÓXIMO: MARTE", (0, 0), align=TextNode.ACenter)
            
            # --- ADICIONE ESTAS DUAS LINHAS AQUI ---
            self.win_timer = globalClock.getFrameTime()       # Marca a hora da vitória
            self.taskMgr.add(self.quit_delay_task, "QuitDelay") # Inicia a contagem pra fechar
            # ---------------------------------------
            
        elif self.lives <= 0:
            self.taskMgr.remove("GameLoop")
            self.taskMgr.remove("SpawnFragmentTask")
            self.taskMgr.remove("SpawnMeteorTask")
            self.taskMgr.remove("SpawnRaioTask")
            self.show_game_over_menu()

        return task.cont

    def show_game_over_menu(self):
        if self.game_over_text is None:
            self.game_over_text = self.add_text("GAME OVER - JÚPITER", (0, 0.1), align=TextNode.ACenter)
        if self.restart_button is None:
            self.restart_button = DirectButton(
                text="Reiniciar fase",
                scale=0.07,
                pos=(0, 0, -0.1),
                command=self.restart_level
            )

    def restart_level(self):
        if self.game_over_text:
            self.game_over_text.removeNode()
            self.game_over_text = None
        if self.restart_button:
            self.restart_button.destroy()
            self.restart_button = None

        for fragment in self.fragments:
            fragment.removeNode()
        for meteor in self.meteors:
            meteor.removeNode()
        for raio in self.bolts:
            raio.removeNode()
        self.fragments.clear()
        self.meteors.clear()
        self.bolts.clear()

        self.score = 0
        self.lives = 3
        self.spawn_timer_fragmento = 0
        self.spawn_timer_meteoro = 0
        self.spawn_timer_raio = 0
        self.player.setPos(0, POSICAO_Y_JOGADOR, -7.5)

        self.update_score_display()
        self.update_lives_display()

        self.is_paused = False

        self.taskMgr.add(self.game_loop, "GameLoop")
        self.taskMgr.add(self.spawn_fragment_task, "SpawnFragmentTask")
        self.taskMgr.add(self.spawn_meteor_task, "SpawnMeteorTask")
        self.taskMgr.add(self.spawn_raio_task, "SpawnRaioTask")
        
    def quit_delay_task(self, task):
       if globalClock.getFrameTime() - self.win_timer > 3:
           # --- CORREÇÃO AQUI ---
          
           # 1. Avisa o sistema de Save que houve vitória (para desbloquear Urano)
           with open("resultado_fase.txt", "w") as f:
               f.write("VITORIA")
          
           # 2. Avisa o Main.py para voltar pro Lobby
           with open("transicao.txt", "w") as f:
               f.write("lobby")
          
           # 3. NÃO abre o subprocesso manualmente. Apenas fecha este jogo.
           # O main.py vai detectar o fechamento e abrir o lobby sozinho.
          
           try:
               self.userExit() # Fecha janela do Panda3D
           except:
               pass
          
           # Mata o processo Python atual para garantir que o main.py prossiga
           os._exit(0)
         
       return task.cont

    def update_score_display(self):
        self.text_object.setText(f"Fragmentos: {self.score}/{OBJETIVO_FRAGMENTO}")

    def update_lives_display(self):
        self.lives_text.setText(f"Vidas: {self.lives}")

    def add_text(self, text, pos, align=TextNode.ALeft):
        return OnscreenText(text=text, pos=pos, scale=0.07, fg=Vec4(1, 1, 1, 1), align=align)

if __name__ == '__main__':
    game = JupiterGame()
    game.run()