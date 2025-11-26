from direct.showbase.ShowBase import ShowBase
from panda3d.core import Vec3, Vec4, CollisionHandlerQueue, CollisionSphere, CollisionNode, CollisionTraverser, TextNode, AmbientLight, DirectionalLight, WindowProperties
from direct.gui.OnscreenText import OnscreenText
from direct.gui.DirectGui import DirectButton
import random
import sys
import os

OBJETIVO_FRAGMENTO = 40
VELOCIDADE_FRAGMENTO = 0.10
VELOCIDADE_METEORO = 0.12
POSICAO_Y_JOGADOR = 0
VELOCIDADE_HORIZONTAL = 0.15

SLOW_MULT_JOGADOR = 0.4
SLOW_DURACAO_JOGADOR = 3.0

DURACAO_IMA = 5.0
DURACAO_SLOWMOTION = 3.0
SLOWMOTION_MULT = 0.4
RAIO_IMA = 10.0
FORCA_IMA = 6.0

MODELO_JOGADOR = "models/fighter"
MODELO_FRAGMENTO = "models/purplecrystal"
MODELO_FRAGMENTO_CORROMPIDO = "models/redcrystal"
MODELO_METEORO = "models/goldcrystal"
MODELO_PLANO = "models/square"

CAMINHO_FUNDO = os.path.join("imgs/sol", "sol_fundo.png")
CAMINHO_CHAO = os.path.join("imgs/sol", "chao_sol.png")
CAMINHO_TEXTURA_FRAGMENTO = "models/purple.png"
CAMINHO_TEXTURA_CORROMPIDO = os.path.join("imgs", "red.png")

ERUPTION_INTERVAL = 15.0
ERUPTION_WARNING_TIME = 3.0
ERUPTION_DURATION = 3.0
NUM_SHADOWS = 2
SHADOW_SCALE = 0.4  
SHADOW_RADIUS = 1.0  
BEAM_HEIGHT = 20.0

class SolGame(ShowBase):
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
        self.corrupted_fragments = []
        self.meteors = []
        self.powerups = []

        self.spawn_timer_fragmento = 0
        self.spawn_interval_fragmento = 0.8
        self.spawn_timer_meteoro = 0
        self.spawn_interval_meteoro = 1.2
        self.spawn_timer_powerup = 0
        self.spawn_interval_powerup = 5.0

        self.player_move_direction = 0
        self.player_move_direction_z = 0

        self.is_paused = False
        self.pause_text = None

        self.lives = 3
        self.game_over_text = None
        self.restart_button = None

        self.is_slowed_player = False
        self.slow_player_timer = 0.0

        self.shield_charges = 0
        self.magnet_active = False
        self.magnet_timer = 0.0
        self.slowmotion_active = False
        self.slowmotion_timer = 0.0

        self.eruption_timer = 0.0
        self.in_warning = False
        self.warning_timer = 0.0
        self.in_eruption = False
        self.eruption_elapsed = 0.0
        self.beam_x = -20.0
        self.beam_speed = 0.0
        self.shadows = []
        self.warning_text = None
        self.eruption_beam_node = None
        self.eruption_flash = None
        self.already_damaged_by_eruption = False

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
        self.taskMgr.add(self.spawn_powerup_task, "SpawnPowerupTask")

        self.text_object = self.add_text("Fragmentos: 0/40", (-0.95, 0.9))
        self.lives_text = self.add_text("Vidas: 3", (-0.95, 0.8))
        self.hud_power_text = self.add_text("Power-ups: nenhum", (-0.95, 0.7))

    def toggle_pause(self):
        self.is_paused = not self.is_paused
        if self.is_paused:
            self.pause_text = self.add_text("JOGO PAUSADO", (0,0), align=TextNode.ACenter)
        else:
            if self.pause_text:
                self.pause_text.removeNode()
                self.pause_text = None

    def set_player_movement_z(self, direction):
        self.player_move_direction_z = direction

    def setup_lighting(self):
        ambient_light = AmbientLight("ambient_light")
        ambient_light.setColor(Vec4(1.0, 0.85, 0.5, 1))
        ambient_light_np = self.render.attachNewNode(ambient_light)
        self.render.setLight(ambient_light_np)

        directional_light = DirectionalLight("directional_light")
        directional_light.setColor(Vec4(1.0, 0.9, 0.6, 1))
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
            self.setBackgroundColor(0,0,0,0)
        except Exception as e:
            print(f"Aviso fundo Sol: {e}")
            self.setBackgroundColor(0.1, 0.03, 0.0, 1)

    def setup_ground(self):
        self.ground = self.loader.loadModel(MODELO_PLANO)
        self.ground.reparentTo(self.render)
        self.ground.setScale(12,10,1)
        self.ground.setPos(0, POSICAO_Y_JOGADOR, -8.0)
        self.ground.setP(-90)
        try:
            tex = self.loader.loadTexture(CAMINHO_CHAO)
            self.ground.setTexture(tex, 1)
        except Exception:
            pass

    def setup_player(self):
        self.player = self.loader.loadModel(MODELO_JOGADOR)
        self.player.reparentTo(self.render)
        self.player.setScale(0.05,0.05,0.05)
        self.player.setPos(0, POSICAO_Y_JOGADOR, -7.5)
        texture = self.loader.loadTexture("models/texturemap.png")
        self.player.setTexture(texture, 1)

        raio_colisao = 15
        collider = CollisionSphere(0,0,0, raio_colisao)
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
            dt = globalClock.getDt()
            dt *= SLOWMOTION_MULT if self.slowmotion_active else 1.0
            self.spawn_timer_fragmento += dt
            if self.spawn_timer_fragmento >= self.spawn_interval_fragmento:
                self.create_fragment_or_corrupted()
                self.spawn_timer_fragmento = 0
        return task.cont

    def spawn_meteor_task(self, task):
        if self.is_paused:
            return task.cont
        if self.lives>0 and self.score < OBJETIVO_FRAGMENTO:
            dt = globalClock.getDt()
            dt *= SLOWMOTION_MULT if self.slowmotion_active else 1.0
            self.spawn_timer_meteoro += dt
            if self.spawn_timer_meteoro >= self.spawn_interval_meteoro:
                self.create_meteor()
                self.spawn_timer_meteoro = 0
        return task.cont

    def spawn_powerup_task(self, task):
        if self.is_paused:
            return task.cont
        if self.lives>0 and self.score < OBJETIVO_FRAGMENTO:
            dt = globalClock.getDt()
            dt *= SLOWMOTION_MULT if self.slowmotion_active else 1.0
            self.spawn_timer_powerup += dt
            if self.spawn_timer_powerup >= self.spawn_interval_powerup:
                self.create_powerup()
                self.spawn_timer_powerup = 0
        return task.cont

    def create_fragment_or_corrupted(self):
        if random.random() < 0.7:
            self.create_fragment()
        else:
            self.create_corrupted_fragment()

    def create_fragment(self):
        fragment = self.loader.loadModel(MODELO_FRAGMENTO)
        fragment.reparentTo(self.render)
        fragment.setScale(0.008)
        try:
            texture = self.loader.loadTexture(CAMINHO_TEXTURA_FRAGMENTO)
            fragment.setTexture(texture, 1)
        except Exception:
            pass
        x_pos = random.uniform(-15, 15)
        fragment.setPos(x_pos, POSICAO_Y_JOGADOR, 5)
        c = CollisionSphere(0,0,0,1)
        cn = CollisionNode('fragment_collider')
        cn.addSolid(c)
        cn.setIntoCollideMask(0x10)
        fragment.attachNewNode(cn).setTag('type','fragment')
        self.fragments.append(fragment)

    def create_corrupted_fragment(self):
        fragment = self.loader.loadModel(MODELO_FRAGMENTO_CORROMPIDO)
        fragment.reparentTo(self.render)
        fragment.setScale(0.008)
        try:
            texture = self.loader.loadTexture(CAMINHO_TEXTURA_CORROMPIDO)
            fragment.setTexture(texture, 1)
        except Exception:
            fragment.setColor(1.0,0.2,0.2,1)
        x_pos = random.uniform(-15,15)
        fragment.setPos(x_pos, POSICAO_Y_JOGADOR, 5)
        c = CollisionSphere(0,0,0,1)
        cn = CollisionNode('corrupted_collider')
        cn.addSolid(c)
        cn.setIntoCollideMask(0x10)
        fragment.attachNewNode(cn).setTag('type','corrupted')
        self.corrupted_fragments.append(fragment)

    def create_meteor(self):
        meteor = self.loader.loadModel(MODELO_METEORO)
        meteor.reparentTo(self.render)
        meteor.setScale(0.01)
        meteor.setColor(0.5,0.5,0.5,1)
        x_pos = random.uniform(-15,15)
        meteor.setPos(x_pos, POSICAO_Y_JOGADOR, 5.5)
        c = CollisionSphere(0,0,0,1.2)
        cn = CollisionNode('meteor_collider')
        cn.addSolid(c)
        cn.setIntoCollideMask(0x10)
        meteor.attachNewNode(cn).setTag('type','meteor')
        self.meteors.append(meteor)

    def create_powerup(self):
        tipo = random.choice(["shield","magnet","slow"])
        if tipo == "shield":
            try:
                node = self.loader.loadModel("models/sphere")
            except Exception:
                node = self.loader.loadModel(MODELO_PLANO)
            node.setScale(0.15)  # keep powerups small-ish
            node.setColor(0.2,0.5,1.0,1)
        else:
            node = self.loader.loadModel(MODELO_PLANO)
            node.setScale(0.15)
            if tipo=="magnet":
                node.setColor(0.2,1.0,0.2,1)
            else:
                node.setColor(1.0,1.0,0.3,1)
        node.reparentTo(self.render)
        x_pos = random.uniform(-15,15)
        node.setPos(x_pos, POSICAO_Y_JOGADOR, 5.2)
        c = CollisionSphere(0,0,0,0.6)
        cn = CollisionNode('powerup_collider')
        cn.addSolid(c)
        cn.setIntoCollideMask(0x10)
        node.attachNewNode(cn).setTag('type','powerup')
        node.setPythonTag("power_type", tipo)
        self.powerups.append(node)

    def start_warning(self):
        self.in_warning = True
        self.warning_timer = 0.0
        if self.warning_text is None:
            self.warning_text = self.add_text("ERUPÇÃO IMINENTE!", (0, 0.85), align=TextNode.ACenter)

    def begin_eruption(self):
        self.in_warning = False
        if self.warning_text:
            self.warning_text.removeNode()
            self.warning_text = None
        self.in_eruption = True
        self.eruption_elapsed = 0.0
        self.beam_x = -20.0
        self.beam_speed = (40.0) / ERUPTION_DURATION
        self.already_damaged_by_eruption = False
        self.clear_shadows()
        for _ in range(NUM_SHADOWS):
            sx = random.uniform(-10, 10)
            sz = random.uniform(-6.0, -3.0)
            node = self.loader.loadModel(MODELO_PLANO)
            node.reparentTo(self.render)
            node.setScale(SHADOW_SCALE, SHADOW_SCALE, SHADOW_SCALE)
            node.setPos(sx, POSICAO_Y_JOGADOR, sz)
            node.setColor(0.03, 0.03, 0.03, 1.0)
            node.setTransparency(True)
            self.shadows.append({'node': node, 'x': sx, 'z': sz, 'r': SHADOW_RADIUS})
        # beam visual
        if self.eruption_beam_node is None:
            beam = self.loader.loadModel(MODELO_PLANO)
            beam.reparentTo(self.render)
            beam.setScale(0.8, 1.0, BEAM_HEIGHT)  # thin long plane
            beam.setHpr(0, 0, 0)
            beam.setPos(self.beam_x, POSICAO_Y_JOGADOR, 0)
            beam.setColor(1.0, 0.6, 0.0, 0.85)
            beam.setTransparency(True)
            self.eruption_beam_node = beam
        if self.eruption_flash is None:
            self.eruption_flash = self.add_text("ERUPÇÃO!", (0,0.95), align=TextNode.ACenter)

    def end_eruption(self):
        self.in_eruption = False
        self.eruption_elapsed = 0.0
        if self.eruption_beam_node:
            try:
                self.eruption_beam_node.removeNode()
            except Exception:
                pass
            self.eruption_beam_node = None
        if self.eruption_flash:
            self.eruption_flash.removeNode()
            self.eruption_flash = None
        self.clear_shadows()

    def clear_shadows(self):
        for s in self.shadows:
            try:
                s['node'].removeNode()
            except Exception:
                pass
        self.shadows.clear()

    def player_in_shadow(self):
        px = self.player.getX()
        pz = self.player.getZ()
        for s in self.shadows:
            dx = px - s['x']
            dz = pz - s['z']
            if (dx*dx + dz*dz) <= (s['r']*s['r']):
                return True
        return False

    def game_loop(self, task):
        if self.is_paused:
            return task.cont

        dt = globalClock.getDt()

        # eruption cycle
        self.eruption_timer += dt
        if not self.in_warning and not self.in_eruption and self.eruption_timer >= ERUPTION_INTERVAL:
            self.start_warning()
            self.eruption_timer = 0.0

        if self.in_warning:
            self.warning_timer += dt
            if self.warning_text:
                blink = int(self.warning_timer * 6) % 2
                self.warning_text.setFg(Vec4(1,1,0,1) if blink==0 else Vec4(1,0.4,0,1))
            if self.warning_timer >= ERUPTION_WARNING_TIME:
                self.begin_eruption()

        if self.in_eruption:
            self.eruption_elapsed += dt
            if self.eruption_beam_node:
                self.eruption_beam_node.setPos(self.beam_x, POSICAO_Y_JOGADOR, 0)
                pulse = 0.6 + 0.4 * abs((self.eruption_elapsed * 6) % 2 - 1)
                self.eruption_beam_node.setColor(1.0, 0.5 + 0.5 * pulse, 0.0, 0.6 + 0.4 * pulse)
                self.beam_x += self.beam_speed * dt
            if not self.already_damaged_by_eruption and abs(self.player.getX() - self.beam_x) < 1.2:
                if not self.player_in_shadow():
                    self.lives = 0
                    self.update_lives_display()
                    self.taskMgr.remove("GameLoop")
                    self.taskMgr.remove("SpawnFragmentTask")
                    self.taskMgr.remove("SpawnMeteorTask")
                    self.taskMgr.remove("SpawnPowerupTask")
                    self.taskMgr.remove("SpawnFragmentTask")
                    if self.eruption_beam_node:
                        try:
                            self.eruption_beam_node.removeNode()
                        except Exception:
                            pass
                        self.eruption_beam_node = None
                    self.show_game_over_menu()
                    return task.done
                else:
                    self.already_damaged_by_eruption = True
            if self.eruption_elapsed >= ERUPTION_DURATION:
                self.end_eruption()
                self.already_damaged_by_eruption = False

        if self.is_slowed_player:
            self.slow_player_timer += dt
            if self.slow_player_timer >= SLOW_DURACAO_JOGADOR:
                self.is_slowed_player = False
                self.slow_player_timer = 0.0

        if self.magnet_active:
            self.magnet_timer += dt
            if self.magnet_timer >= DURACAO_IMA:
                self.magnet_active = False
                self.magnet_timer = 0.0

        if self.slowmotion_active:
            self.slowmotion_timer += dt
            if self.slowmotion_timer >= DURACAO_SLOWMOTION:
                self.slowmotion_active = False
                self.slowmotion_timer = 0.0

        env_dt = dt * (SLOWMOTION_MULT if self.slowmotion_active else 1.0)

        speed_factor = SLOW_MULT_JOGADOR if self.is_slowed_player else 1.0
        move_speed = VELOCIDADE_HORIZONTAL * speed_factor

        new_x = self.player.getX() + self.player_move_direction * move_speed
        new_x = max(min(new_x, 15), -15)
        self.player.setX(new_x)

        new_z = self.player.getZ() + self.player_move_direction_z * move_speed
        MIN_Z = -7.5
        MAX_Z = 5.0
        new_z = max(min(new_z, MAX_Z), MIN_Z)
        self.player.setZ(new_z)

        fragments_to_remove = []
        corrupted_to_remove = []
        meteors_to_remove = []
        powerups_to_remove = []

        for fragment in self.fragments:
            fragment.setHpr(fragment.getH() + env_dt*5, fragment.getP(), fragment.getR() + env_dt*5)
            fragment.setZ(fragment.getZ() - VELOCIDADE_FRAGMENTO * env_dt * 40)
            if self.magnet_active:
                player_pos = self.player.getPos()
                frag_pos = fragment.getPos()
                vec = player_pos - frag_pos
                dist = vec.length()
                if dist < RAIO_IMA and dist > 0.01:
                    dir_norm = vec / dist
                    fragment.setPos(frag_pos + dir_norm * FORCA_IMA * env_dt)
            if fragment.getZ() < -9:
                fragments_to_remove.append(fragment)

        blink = int(globalClock.getFrameTime() * 8) % 2
        for fragment in self.corrupted_fragments:
            fragment.setZ(fragment.getZ() - VELOCIDADE_FRAGMENTO * env_dt * 40)
            fragment.setHpr(fragment.getH() + env_dt*6, fragment.getP(), fragment.getR() + env_dt*6)
            if blink==0:
                fragment.setColor(1.0,0.2,0.2,1)
            else:
                fragment.setColor(1.0,0.6,0.6,1)
            if fragment.getZ() < -9:
                corrupted_to_remove.append(fragment)

        for meteor in self.meteors:
            meteor.setHpr(meteor.getH() - env_dt*7, meteor.getP(), meteor.getR() + env_dt*7)
            meteor.setZ(meteor.getZ() - VELOCIDADE_METEORO * env_dt * 40)
            if meteor.getZ() < -9:
                meteors_to_remove.append(meteor)

        for pu in self.powerups:
            pu.setZ(pu.getZ() - VELOCIDADE_FRAGMENTO * env_dt * 30)
            if pu.getZ() < -9:
                powerups_to_remove.append(pu)

        self.cTrav.traverse(self.render)
        for entry in self.handler.getEntries():
            node = entry.getIntoNodePath().getParent()
            if node in self.fragments:
                if node not in fragments_to_remove:
                    self.score += 1
                    self.update_score_display()
                    fragments_to_remove.append(node)
            elif node in self.corrupted_fragments:
                if node not in corrupted_to_remove:
                    self.is_slowed_player = True
                    self.slow_player_timer = 0.0
                    corrupted_to_remove.append(node)
            elif node in self.meteors:
                if node not in meteors_to_remove:
                    if self.shield_charges > 0:
                        self.shield_charges -= 1
                        self.update_powerup_hud()
                    else:
                        self.lives -= 1
                        self.update_lives_display()
                    meteors_to_remove.append(node)
            elif node in self.powerups:
                if node not in powerups_to_remove:
                    tipo = node.getPythonTag("power_type")
                    self.activate_powerup(tipo)
                    powerups_to_remove.append(node)

        for f in fragments_to_remove:
            if f in self.fragments:
                self.fragments.remove(f)
                f.removeNode()
        for f in corrupted_to_remove:
            if f in self.corrupted_fragments:
                self.corrupted_fragments.remove(f)
                f.removeNode()
        for m in meteors_to_remove:
            if m in self.meteors:
                self.meteors.remove(m)
                m.removeNode()
        for p in powerups_to_remove:
            if p in self.powerups:
                self.powerups.remove(p)
                p.removeNode()

        if self.score >= OBJETIVO_FRAGMENTO and self.lives > 0:
            self.taskMgr.remove("GameLoop")
            self.taskMgr.remove("SpawnFragmentTask")
            self.taskMgr.remove("SpawnMeteorTask")
            self.taskMgr.remove("SpawnPowerupTask")
            self.add_text("NÍVEL FINAL CONCLUÍDO! VOCÊ VENCEU!", (0,0), align=TextNode.ACenter)
            
            self.win_timer = globalClock.getFrameTime()
            self.taskMgr.add(self.quit_delay_task, "QuitDelay")
            
        elif self.lives <= 0:
            self.taskMgr.remove("GameLoop")
            self.taskMgr.remove("SpawnFragmentTask")
            self.taskMgr.remove("SpawnMeteorTask")
            self.taskMgr.remove("SpawnPowerupTask")
            self.show_game_over_menu()

        return task.cont

    def activate_powerup(self, tipo):
        if tipo == "shield":
            self.shield_charges = 1
        elif tipo == "magnet":
            self.magnet_active = True
            self.magnet_timer = 0.0
        elif tipo == "slow":
            self.slowmotion_active = True
            self.slowmotion_timer = 0.0
        self.update_powerup_hud()

    def show_game_over_menu(self):
        if self.game_over_text is None:
            self.game_over_text = self.add_text("GAME OVER - SOL", (0,0.1), align=TextNode.ACenter)
        if self.restart_button is None:
            self.restart_button = DirectButton(text="Reiniciar fase", scale=0.07, pos=(0,0,-0.1), command=self.restart_level)

    def restart_level(self):
        if self.game_over_text:
            self.game_over_text.removeNode()
            self.game_over_text = None
        if self.restart_button:
            self.restart_button.destroy()
            self.restart_button = None

        for f in self.fragments: f.removeNode()
        for f in self.corrupted_fragments: f.removeNode()
        for m in self.meteors: m.removeNode()
        for p in self.powerups: p.removeNode()
        self.fragments.clear()
        self.corrupted_fragments.clear()
        self.meteors.clear()
        self.powerups.clear()

        self.score = 0
        self.lives = 3
        self.spawn_timer_fragmento = 0
        self.spawn_timer_meteoro = 0
        self.spawn_timer_powerup = 0
        self.player.setPos(0, POSICAO_Y_JOGADOR, -7.5)

        self.is_slowed_player = False
        self.slow_player_timer = 0.0

        self.shield_charges = 0
        self.magnet_active = False
        self.slowmotion_active = False
        self.magnet_timer = 0.0
        self.slowmotion_timer = 0.0
        self.update_powerup_hud()

        self.eruption_timer = 0.0
        self.in_warning = False
        self.in_eruption = False
        self.warning_timer = 0.0
        self.eruption_elapsed = 0.0
        if self.warning_text:
            self.warning_text.removeNode()
            self.warning_text = None
        if self.eruption_beam_node:
            try:
                self.eruption_beam_node.removeNode()
            except Exception:
                pass
            self.eruption_beam_node = None
        if self.eruption_flash:
            self.eruption_flash.removeNode()
            self.eruption_flash = None
        self.clear_shadows()

        self.update_score_display()
        self.update_lives_display()

        self.is_paused = False

        self.taskMgr.add(self.game_loop, "GameLoop")
        self.taskMgr.add(self.spawn_fragment_task, "SpawnFragmentTask")
        self.taskMgr.add(self.spawn_meteor_task, "SpawnMeteorTask")
        self.taskMgr.add(self.spawn_powerup_task, "SpawnPowerupTask")
    
    def quit_delay_task(self, task):
       if globalClock.getFrameTime() - self.win_timer > 3:
          
           with open("resultado_fase.txt", "w") as f:
               f.write("VITORIA")
          
           with open("transicao.txt", "w") as f:
               f.write("lobby")
          
          
           try:
               self.userExit()
           except:
               pass
          
           os._exit(0)
         
       return task.cont


    def update_score_display(self):
        self.text_object.setText(f"Fragmentos: {self.score}/{OBJETIVO_FRAGMENTO}")

    def update_lives_display(self):
        self.lives_text.setText(f"Vidas: {self.lives}")

    def update_powerup_hud(self):
        estados = []
        if self.shield_charges > 0: estados.append("Escudo")
        if self.magnet_active: estados.append("Imã")
        if self.slowmotion_active: estados.append("Slow-Motion")
        texto = "Power-ups: nenhum" if not estados else "Power-ups: " + ", ".join(estados)
        self.hud_power_text.setText(texto)

    def add_text(self, text, pos, align=TextNode.ALeft):
        return OnscreenText(text=text, pos=pos, scale=0.07, fg=Vec4(1,1,1,1), align=align)

if __name__ == '__main__':
    game = SolGame()
    game.run()