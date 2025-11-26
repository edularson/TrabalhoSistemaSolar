from direct.showbase.ShowBase import ShowBase
from panda3d.core import Vec3, Vec4, CollisionHandlerQueue, CollisionSphere, CollisionNode, CollisionTraverser, TextNode, TransparencyAttrib, AmbientLight, DirectionalLight, WindowProperties
from direct.gui.OnscreenText import OnscreenText
import random
import sys
import os
import subprocess

OBJETIVO_CRISTAL = 20
VELOCIDADE_CRISTAL = 0.05
POSICAO_Y_JOGADOR = 0
VELOCIDADE_HORIZONTAL = 0.15

FORCA_VENTO = 0.05          # Intensidade do vento lateral
TEMPO_MUDANCA_VENTO = 10.0  # Tempo em segundos para inverter o vento

MODELO_JOGADOR = "models/fighter"
MODELO_CRISTAL = "models/purplecrystal"
MODELO_PLANO = "models/square"

CAMINHO_FUNDO = os.path.join("imgs/urano", "urano_fundo.png")
CAMINHO_CHAO = os.path.join("imgs/urano","chao_urano.png")
CAMINHO_TEXTURA_CRISTAL = "models/purple.png"

class UranoGame(ShowBase):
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
        self.crystals = []
        self.spawn_timer = 0
        self.spawn_interval = 1.0

        self.player_move_direction = 0
        self.player_move_direction_z = 0

        self.is_paused = False
        self.pause_text = None

        self.wind_direction = 1
        self.wind_timer = 0.0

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
        self.taskMgr.add(self.spawn_crystal_task, "SpawnCrystalTask")

        self.text_object = self.add_text("Cristais: 0/20", (-0.95, 0.9))
        self.wind_text = self.add_text("Vento: ->", (-0.95, 0.8))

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
        ambient_light.setColor(Vec4(0.4, 0.7, 0.9, 1))
        ambient_light_np = self.render.attachNewNode(ambient_light)
        self.render.setLight(ambient_light_np)

        directional_light = DirectionalLight("directional_light")
        directional_light.setColor(Vec4(0.6, 0.9, 1.0, 1))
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
            print(f"⚠️ Aviso: Não foi possível carregar o fundo PNG. Usando cor sólida. Erro: {e}")
            self.setBackgroundColor(0, 0.1, 0.2, 1)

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
            print(f"⚠️ Aviso: Não foi possível carregar o chão de Urano. Erro: {e}")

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

    def spawn_crystal_task(self, task):
        if self.is_paused:
            return task.cont
        if self.score < OBJETIVO_CRISTAL:
            self.spawn_timer += globalClock.getDt()
            if self.spawn_timer >= self.spawn_interval:
                self.create_crystal()
                self.spawn_timer = 0
        return task.cont

    def create_crystal(self):
        crystal = self.loader.loadModel(MODELO_CRISTAL)
        crystal.reparentTo(self.render)
        crystal.setScale(0.008)
        texture = self.loader.loadTexture(CAMINHO_TEXTURA_CRISTAL)
        crystal.setTexture(texture, 1)
        x_pos = random.uniform(-15, 15)
        crystal.setPos(x_pos, POSICAO_Y_JOGADOR, 5)
        collider = CollisionSphere(0, 0, 0, 1)
        c_node = CollisionNode('crystal_collider')
        c_node.addSolid(collider)
        c_node.setIntoCollideMask(0x10)
        c_node.setFromCollideMask(0)
        c_node_path = crystal.attachNewNode(c_node)
        c_node_path.setTag('type', 'crystal')
        self.crystals.append(crystal)

    def game_loop(self, task):
        if self.is_paused:
            return task.cont

        dt = globalClock.getDt()

        self.wind_timer += dt
        if self.wind_timer >= TEMPO_MUDANCA_VENTO:
            self.wind_direction *= -1
            self.wind_timer = 0.0
            if self.wind_direction > 0:
                self.wind_text.setText("Vento: ->")
            else:
                self.wind_text.setText("Vento: <-")

        new_x = self.player.getX()
        new_x += self.player_move_direction * VELOCIDADE_HORIZONTAL
        new_x += self.wind_direction * FORCA_VENTO

        new_x = max(min(new_x, 15), -15)
        self.player.setX(new_x)

        new_z = self.player.getZ() + self.player_move_direction_z * VELOCIDADE_HORIZONTAL
        MIN_Z = -7.5
        MAX_Z = 5.0
        new_z = max(min(new_z, MAX_Z), MIN_Z)
        self.player.setZ(new_z)

        crystals_to_remove = []
        for crystal in self.crystals:
            crystal.setHpr(crystal.getH() + dt * 5, crystal.getP(), crystal.getR() + dt * 5)
            crystal.setZ(crystal.getZ() - VELOCIDADE_CRISTAL)
            if crystal.getZ() < -9:
                crystals_to_remove.append(crystal)

        self.cTrav.traverse(self.render)
        for entry in self.handler.getEntries():
            crystal_node = entry.getIntoNodePath().getParent()
            if crystal_node in self.crystals:
                self.score += 1
                self.update_score_display()
                crystals_to_remove.append(crystal_node)

        for crystal in crystals_to_remove:
            if crystal in self.crystals:
                self.crystals.remove(crystal)
                crystal.removeNode()

        if self.score >= OBJETIVO_CRISTAL:
            self.taskMgr.remove("GameLoop")
            self.taskMgr.remove("SpawnCrystalTask")
            self.add_text("NÍVEL 2 CONCLUÍDO! PRÓXIMO: SATURNO", (0, 0), align=TextNode.ACenter)
            self.win_timer = globalClock.getFrameTime()
            self.taskMgr.add(self.quit_delay_task, "QuitDelay")

        return task.cont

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
        self.text_object.setText(f"Cristais: {self.score}/{OBJETIVO_CRISTAL}")

    def add_text(self, text, pos, align=TextNode.ALeft):
        return OnscreenText(text=text, pos=pos, scale=0.07, fg=Vec4(1, 1, 1, 1), align=align)

if __name__ == '__main__':
    game = UranoGame()
    game.run()