from direct.showbase.ShowBase import ShowBase
from panda3d.core import Vec3, Vec4, CollisionHandlerQueue, CollisionSphere, CollisionNode, CollisionTraverser, TextNode, AmbientLight, DirectionalLight, WindowProperties
from direct.gui.OnscreenText import OnscreenText
from direct.gui.DirectGui import DirectButton
import random
import sys
import os

OBJETIVO_FRAGMENTO = 40
VELOCIDADE_FRAGMENTO = 0.10
VELOCIDADE_LIXO = 0.12
VELOCIDADE_GOTA = 0.14
POSICAO_Y_JOGADOR = 0
VELOCIDADE_HORIZONTAL = 0.15

DURACAO_IMA = 5.0
DURACAO_SLOWMOTION = 3.0
SLOWMOTION_MULT = 0.4
RAIO_IMA = 10.0
FORCA_IMA = 6.0

DURACAO_POCA = 6.0
DURACAO_SPLASH = 0.2
INTERVALO_DANO_POCA = 0.8

MODELO_JOGADOR = "models/fighter"
MODELO_FRAGMENTO = "models/purplecrystal"
MODELO_PLANO = "models/square"

MODELO_LIXO1 = "models/boeing707"
MODELO_LIXO2 = "models/strecher"
MODELO_LIXO3 = "models/r2d2"

MODELO_ESCUDO = "models/sphere"
MODELO_POWER_PLANO = MODELO_PLANO
MODELO_GOTA = "models/sphere"
MODELO_SPLASH = "models/plants1"

CAMINHO_FUNDO = os.path.join("imgs/venus", "venus_fundo.png")
CAMINHO_CHAO = os.path.join("imgs/venus", "chao_venus.png")
CAMINHO_TEXTURA_FRAGMENTO = "models/purple.png"

CAMINHO_TEX_LIXO1 = os.path.join("imgs", "texturemap.png")
CAMINHO_TEX_LIXO2 = os.path.join("imgs", "bed-material-12-cl.png")
CAMINHO_TEX_LIXO3 = os.path.join("imgs", "r2.png")

class VenusGame(ShowBase):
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
        self.trash = []
        self.powerups = []
        self.acid_drops = []
        self.acid_pools = []
        self.acid_splashes = []

        self.spawn_timer_fragmento = 0
        self.spawn_interval_fragmento = 1.0

        self.spawn_timer_lixo = 0
        self.spawn_interval_lixo = 1.7

        self.spawn_timer_powerup = 0
        self.spawn_interval_powerup = 6.0

        self.spawn_timer_gota = 0
        self.spawn_interval_gota = 2.0

        self.player_move_direction = 0
        self.player_move_direction_z = 0

        self.is_paused = False
        self.pause_text = None

        self.lives = 3
        self.game_over_text = None
        self.restart_button = None

        self.shield_charges = 0
        self.magnet_active = False
        self.magnet_timer = 0.0
        self.slowmotion_active = False
        self.slowmotion_timer = 0.0

        self.last_pool_damage_time = 0.0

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
        self.taskMgr.add(self.spawn_trash_task, "SpawnTrashTask")
        self.taskMgr.add(self.spawn_powerup_task, "SpawnPowerupTask")
        self.taskMgr.add(self.spawn_acid_task, "SpawnAcidTask")

        self.text_object = self.add_text("Fragmentos: 0/40", (-0.95, 0.9))
        self.lives_text = self.add_text("Vidas: 3", (-0.95, 0.8))
        self.hud_power_text = self.add_text("Power-ups: nenhum", (-0.95, 0.7))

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
        ambient_light.setColor(Vec4(0.9, 0.8, 0.4, 1))
        ambient_light_np = self.render.attachNewNode(ambient_light)
        self.render.setLight(ambient_light_np)

        directional_light = DirectionalLight("directional_light")
        directional_light.setColor(Vec4(1.0, 0.9, 0.5, 1))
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
            print(f"⚠️ Aviso: Não foi possível carregar o fundo PNG de Vênus. Usando cor sólida. Erro: {e}")
            self.setBackgroundColor(0.2, 0.15, 0.05, 1)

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
            print(f"⚠️ Aviso: Não foi possível carregar o chão de Vênus. Erro: {e}")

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
            dt = globalClock.getDt()
            dt *= SLOWMOTION_MULT if self.slowmotion_active else 1.0
            self.spawn_timer_fragmento += dt
            if self.spawn_timer_fragmento >= self.spawn_interval_fragmento:
                self.create_fragment()
                self.spawn_timer_fragmento = 0
        return task.cont

    def spawn_trash_task(self, task):
        if self.is_paused:
            return task.cont
        if self.lives > 0 and self.score < OBJETIVO_FRAGMENTO:
            dt = globalClock.getDt()
            dt *= SLOWMOTION_MULT if self.slowmotion_active else 1.0
            self.spawn_timer_lixo += dt
            if self.spawn_timer_lixo >= self.spawn_interval_lixo:
                self.create_trash()
                self.spawn_timer_lixo = 0
        return task.cont

    def spawn_powerup_task(self, task):
        if self.is_paused:
            return task.cont
        if self.lives > 0 and self.score < OBJETIVO_FRAGMENTO:
            dt = globalClock.getDt()
            dt *= SLOWMOTION_MULT if self.slowmotion_active else 1.0
            self.spawn_timer_powerup += dt
            if self.spawn_timer_powerup >= self.spawn_interval_powerup:
                self.create_powerup()
                self.spawn_timer_powerup = 0
        return task.cont

    def spawn_acid_task(self, task):
        if self.is_paused:
            return task.cont
        if self.lives > 0 and self.score < OBJETIVO_FRAGMENTO:
            dt = globalClock.getDt()
            dt *= SLOWMOTION_MULT if self.slowmotion_active else 1.0
            self.spawn_timer_gota += dt
            if self.spawn_timer_gota >= self.spawn_interval_gota:
                self.create_acid_drop()
                self.spawn_timer_gota = 0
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

    def create_trash(self):
        model_choice = random.choice([MODELO_LIXO1, MODELO_LIXO2, MODELO_LIXO3])
        lixo = self.loader.loadModel(model_choice)
        lixo.reparentTo(self.render)
        lixo.setScale(0.01)

        if model_choice == MODELO_LIXO1:
            tex_path = CAMINHO_TEX_LIXO1
        elif model_choice == MODELO_LIXO2:
            tex_path = CAMINHO_TEX_LIXO2
        else:
            tex_path = CAMINHO_TEX_LIXO3

        try:
            texture = self.loader.loadTexture(tex_path)
            lixo.setTexture(texture, 1)
        except Exception as e:
            print(f"⚠️ Aviso: Não foi possível carregar textura do lixo espacial. Erro: {e}")
            lixo.setColor(0.7, 0.7, 0.7, 1)

        x_pos = random.uniform(-15, 15)
        lixo.setPos(x_pos, POSICAO_Y_JOGADOR, 5.5)

        collider = CollisionSphere(0, 0, 0, 1.3)
        c_node = CollisionNode('trash_collider')
        c_node.addSolid(collider)
        c_node.setIntoCollideMask(0x10)
        c_node.setFromCollideMask(0)
        c_node_path = lixo.attachNewNode(c_node)
        c_node_path.setTag('type', 'trash')
        self.trash.append(lixo)

    def create_powerup(self):
        tipo = random.choice(["shield", "magnet", "slow"])
        if tipo == "shield":
            try:
                node = self.loader.loadModel(MODELO_ESCUDO)
            except Exception as e:
                print(f"⚠️ Erro ao carregar modelo do escudo, usando plano. Erro: {e}")
                node = self.loader.loadModel(MODELO_POWER_PLANO)
            node.setScale(0.2)
            node.setColor(0.2, 0.5, 1.0, 1)
        else:
            node = self.loader.loadModel(MODELO_POWER_PLANO)
            node.setScale(0.2)
            if tipo == "magnet":
                node.setColor(0.2, 1.0, 0.2, 1)
            else:
                node.setColor(1.0, 1.0, 0.3, 1)

        node.reparentTo(self.render)
        x_pos = random.uniform(-15, 15)
        node.setPos(x_pos, POSICAO_Y_JOGADOR, 5.2)

        collider = CollisionSphere(0, 0, 0, 0.8)
        c_node = CollisionNode('powerup_collider')
        c_node.addSolid(collider)
        c_node.setIntoCollideMask(0x10)
        c_node.setFromCollideMask(0)
        c_node_path = node.attachNewNode(c_node)
        c_node_path.setTag('type', 'powerup')
        node.setPythonTag("power_type", tipo)

        self.powerups.append(node)

    def create_acid_drop(self):
        try:
            drop = self.loader.loadModel(MODELO_GOTA)
        except Exception as e:
            print(f"⚠️ Erro ao carregar modelo da gota, usando plano. Erro: {e}")
            drop = self.loader.loadModel(MODELO_PLANO)
        drop.reparentTo(self.render)
        drop.setScale(0.15)
        drop.setColor(1.0, 0.9, 0.3, 1)
        x_pos = random.uniform(-15, 15)
        drop.setPos(x_pos, POSICAO_Y_JOGADOR, 7.0)

        collider = CollisionSphere(0, 0, 0, 0.6)
        c_node = CollisionNode('acid_drop_collider')
        c_node.addSolid(collider)
        c_node.setIntoCollideMask(0x10)
        c_node.setFromCollideMask(0)
        c_node_path = drop.attachNewNode(c_node)
        c_node_path.setTag('type', 'acid_drop')

        self.acid_drops.append(drop)

    def create_acid_pool(self, x_pos):
        pool = self.loader.loadModel(MODELO_PLANO)
        pool.reparentTo(self.render)
        pool.setScale(0.5, 0.5, 0.5)
        pool.setPos(x_pos, POSICAO_Y_JOGADOR, -7.95)
        pool.setColor(0.9, 1.0, 0.3, 0.9)

        collider = CollisionSphere(0, 0, 0, 2.2)
        c_node = CollisionNode('pool_collider')
        c_node.addSolid(collider)
        c_node.setIntoCollideMask(0x10)
        c_node.setFromCollideMask(0)
        c_node_path = pool.attachNewNode(c_node)
        c_node_path.setTag('type', 'pool')

        pool.setPythonTag("life", DURACAO_POCA)
        self.acid_pools.append(pool)

        self.create_acid_splash(x_pos, 1)
        self.create_acid_splash(x_pos, -1)

    def create_acid_splash(self, x_pos, direction):
        try:
            splash = self.loader.loadModel(MODELO_SPLASH)
        except Exception as e:
            print(f"⚠️ Erro ao carregar modelo do splash, usando plano. Erro: {e}")
            splash = self.loader.loadModel(MODELO_PLANO)

        splash.reparentTo(self.render)
        splash.setScale(0.01)
        splash.setPos(x_pos, POSICAO_Y_JOGADOR, -7.7)
        splash.setColor(1.0, 0.95, 0.4, 1)
        splash.setPythonTag("vx", direction * 10.0)
        splash.setPythonTag("life", DURACAO_SPLASH)
        self.acid_splashes.append(splash)

    def game_loop(self, task):
        if self.is_paused:
            return task.cont

        dt = globalClock.getDt()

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

        move_speed = VELOCIDADE_HORIZONTAL
        new_x = self.player.getX() + self.player_move_direction * move_speed
        new_x = max(min(new_x, 15), -15)
        self.player.setX(new_x)

        new_z = self.player.getZ() + self.player_move_direction_z * move_speed
        MIN_Z = -7.5
        MAX_Z = 5.0
        new_z = max(min(new_z, MAX_Z), MIN_Z)
        self.player.setZ(new_z)

        fragments_to_remove = []
        trash_to_remove = []
        powerups_to_remove = []
        drops_to_remove = []

        for fragment in self.fragments:
            fragment.setHpr(fragment.getH() + env_dt * 5, fragment.getP(), fragment.getR() + env_dt * 5)
            fragment.setZ(fragment.getZ() - VELOCIDADE_FRAGMENTO * env_dt * 20)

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

        for lixo in self.trash:
            lixo.setHpr(lixo.getH() + env_dt * 10, lixo.getP(), lixo.getR() + env_dt * 6)
            lixo.setZ(lixo.getZ() - VELOCIDADE_LIXO * env_dt * 20)
            if lixo.getZ() < -9:
                trash_to_remove.append(lixo)

        for pu in self.powerups:
            pu.setZ(pu.getZ() - VELOCIDADE_FRAGMENTO * env_dt * 15)
            if pu.getZ() < -9:
                powerups_to_remove.append(pu)

        for drop in self.acid_drops:
            drop.setZ(drop.getZ() - VELOCIDADE_GOTA * env_dt * 20)
            if drop.getZ() <= -7.8:
                x_pos = drop.getX()
                self.create_acid_pool(x_pos)
                drops_to_remove.append(drop)
            elif drop.getZ() < -9:
                drops_to_remove.append(drop)

        pools_to_remove = []
        for pool in self.acid_pools:
            life = pool.getPythonTag("life")
            life -= env_dt
            pool.setPythonTag("life", life)
            pulse = 0.5 + 0.5 * (abs((globalClock.getFrameTime() * 3) % 2 - 1))
            pool.setColor(0.9, 1.0, 0.3 * pulse + 0.2, 0.9)
            if life <= 0:
                pools_to_remove.append(pool)

        splashes_to_remove = []
        for splash in self.acid_splashes:
            life = splash.getPythonTag("life")
            vx = splash.getPythonTag("vx")
            splash.setX(splash.getX() + vx * env_dt)
            splash.setZ(splash.getZ() + 6.0 * env_dt)
            life -= env_dt
            splash.setPythonTag("life", life)
            if life <= 0:
                splashes_to_remove.append(splash)

        self.cTrav.traverse(self.render)
        for entry in self.handler.getEntries():
            node = entry.getIntoNodePath().getParent()

            if node in self.fragments:
                if node not in fragments_to_remove:
                    self.score += 1
                    self.update_score_display()
                    fragments_to_remove.append(node)

            elif node in self.trash:
                if node not in trash_to_remove:
                    if self.shield_charges > 0:
                        self.shield_charges -= 1
                        self.update_powerup_hud()
                    else:
                        self.lives -= 1
                        self.update_lives_display()
                    trash_to_remove.append(node)

            elif node in self.powerups:
                if node not in powerups_to_remove:
                    tipo = node.getPythonTag("power_type")
                    self.activate_powerup(tipo)
                    powerups_to_remove.append(node)

            elif node in self.acid_drops:
                if node not in drops_to_remove:
                    if self.shield_charges > 0:
                        self.shield_charges -= 1
                        self.update_powerup_hud()
                    else:
                        self.lives -= 1
                        self.update_lives_display()
                    drops_to_remove.append(node)

            elif node in self.acid_pools:
                now = globalClock.getFrameTime()
                if now - self.last_pool_damage_time >= INTERVALO_DANO_POCA:
                    if self.player_move_direction == 0 and self.player_move_direction_z == 0:
                        if self.shield_charges > 0:
                            self.shield_charges -= 1
                            self.update_powerup_hud()
                        else:
                            self.lives -= 1
                            self.update_lives_display()
                        self.last_pool_damage_time = now

        for fragment in fragments_to_remove:
            if fragment in self.fragments:
                self.fragments.remove(fragment)
                fragment.removeNode()

        for lixo in trash_to_remove:
            if lixo in self.trash:
                self.trash.remove(lixo)
                lixo.removeNode()

        for pu in powerups_to_remove:
            if pu in self.powerups:
                self.powerups.remove(pu)
                pu.removeNode()

        for drop in drops_to_remove:
            if drop in self.acid_drops:
                self.acid_drops.remove(drop)
                drop.removeNode()

        for pool in pools_to_remove:
            if pool in self.acid_pools:
                self.acid_pools.remove(pool)
                pool.removeNode()

        for splash in splashes_to_remove:
            if splash in self.acid_splashes:
                self.acid_splashes.remove(splash)
                splash.removeNode()

        if self.score >= OBJETIVO_FRAGMENTO and self.lives > 0:
            self.taskMgr.remove("GameLoop")
            self.taskMgr.remove("SpawnFragmentTask")
            self.taskMgr.remove("SpawnTrashTask")
            self.taskMgr.remove("SpawnPowerupTask")
            self.taskMgr.remove("SpawnAcidTask")
            self.add_text("NÍVEL 7 CONCLUÍDO! PRÓXIMO: MERCÚRIO", (0, 0), align=TextNode.ACenter)
            self.win_timer = globalClock.getFrameTime()       
            self.taskMgr.add(self.quit_delay_task, "QuitDelay")
        elif self.lives <= 0:
            self.taskMgr.remove("GameLoop")
            self.taskMgr.remove("SpawnFragmentTask")
            self.taskMgr.remove("SpawnTrashTask")
            self.taskMgr.remove("SpawnPowerupTask")
            self.taskMgr.remove("SpawnAcidTask")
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
            self.game_over_text = self.add_text("GAME OVER - VÊNUS", (0, 0.1), align=TextNode.ACenter)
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
        for lixo in self.trash:
            lixo.removeNode()
        for pu in self.powerups:
            pu.removeNode()
        for drop in self.acid_drops:
            drop.removeNode()
        for pool in self.acid_pools:
            pool.removeNode()
        for splash in self.acid_splashes:
            splash.removeNode()

        self.fragments.clear()
        self.trash.clear()
        self.powerups.clear()
        self.acid_drops.clear()
        self.acid_pools.clear()
        self.acid_splashes.clear()

        self.score = 0
        self.lives = 3
        self.spawn_timer_fragmento = 0
        self.spawn_timer_lixo = 0
        self.spawn_timer_powerup = 0
        self.spawn_timer_gota = 0
        self.player.setPos(0, POSICAO_Y_JOGADOR, -7.5)

        self.shield_charges = 0
        self.magnet_active = False
        self.slowmotion_active = False
        self.magnet_timer = 0.0
        self.slowmotion_timer = 0.0
        self.last_pool_damage_time = 0.0
        self.update_powerup_hud()

        self.update_score_display()
        self.update_lives_display()

        self.is_paused = False

        self.taskMgr.add(self.game_loop, "GameLoop")
        self.taskMgr.add(self.spawn_fragment_task, "SpawnFragmentTask")
        self.taskMgr.add(self.spawn_trash_task, "SpawnTrashTask")
        self.taskMgr.add(self.spawn_powerup_task, "SpawnPowerupTask")
        self.taskMgr.add(self.spawn_acid_task, "SpawnAcidTask")
        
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

    def update_powerup_hud(self):
        estados = []
        if self.shield_charges > 0:
            estados.append("Escudo")
        if self.magnet_active:
            estados.append("Imã")
        if self.slowmotion_active:
            estados.append("Slow-Motion")

        if not estados:
            texto = "Power-ups: nenhum"
        else:
            texto = "Power-ups: " + ", ".join(estados)

        self.hud_power_text.setText(texto)

    def add_text(self, text, pos, align=TextNode.ALeft):
        return OnscreenText(text=text, pos=pos, scale=0.07, fg=Vec4(1, 1, 1, 1), align=align)

if __name__ == '__main__':
    game = VenusGame()
    game.run()