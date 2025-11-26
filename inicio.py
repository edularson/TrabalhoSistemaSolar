import pygame
import sys
import os 

# --- INICIALIZAÇÃO ---
pygame.init()

# --- INICIALIZAÇÃO ---
pygame.init()

# --- MUDANÇA PARA TELA CHEIA ---
# O comando (0, 0) junto com pygame.FULLSCREEN faz ele usar a resolução nativa do monitor
TELA = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)

# Atualizamos as variáveis de largura e altura para o tamanho real do monitor
# Assim seus botões continuarão centralizados automaticamente!
LARGURA = TELA.get_width()
ALTURA = TELA.get_height()

pygame.display.set_caption("Jornada Solar: Menu")

# --- CORES ---
BRANCO = (255, 255, 255)
PRETO = (10, 10, 20) # Um preto azulado para o espaço
CINZA_BOTAO = (50, 50, 50)
CINZA_CLARO = (170, 170, 170)
AMARELO_SOL = (255, 200, 0)

# Cores dos Planetas
C_NETUNO = (0, 0, 139)       # Azul escuro
C_URANO = (0, 255, 255)      # Ciano
C_SATURNO = (240, 230, 140)  # Amarelo pálido
C_JUPITER = (210, 105, 30)   # Laranja/Chocolate
C_MARTE = (178, 34, 34)      # Vermelho ferrugem
C_TERRA = (0, 100, 255)      # Azul
C_VENUS = (218, 165, 32)     # Amarelo Enxofre
C_MERCURIO = (169, 169, 169) # Cinza escuro
C_SOL = (255, 69, 0)         # Laranja avermelhado brilhante

# --- FONTES ---
FONTE_TITULO = pygame.font.SysFont("arial", 60, bold=True)
FONTE_BOTAO = pygame.font.SysFont("arial", 30)
FONTE_TEXTO = pygame.font.SysFont("arial", 18)
FONTE_SUBTITULO = pygame.font.SysFont("arial", 22, bold=True)
FONTE_CREDITOS_TITULO = pygame.font.SysFont("arial", 26, bold=True)
FONTE_CREDITOS_TEXTO = pygame.font.SysFont("arial", 20)
FONTE_CREDITOS_RODAPE = pygame.font.SysFont("arial", 16, italic=True)

# --- DADOS PLANETAS (Resumido para o menu) ---
PLANETAS = [
    {"nome": "1. Netuno", "cor": C_NETUNO, "fase": "Queda de Cristais", "obj": "Pegar 20 cristais.", "mec": "Introdução básica. Lento."},
    {"nome": "2. Urano", "cor": C_URANO, "fase": "Ventos Laterais", "obj": "20 cristais c/ vento.", "mec": "Vento empurra a nave lateralmente."},
    {"nome": "3. Saturno", "cor": C_SATURNO, "fase": "Chuva de Detritos", "obj": "20 fragmentos.", "mec": "Desviar de Meteoritos."},
    {"nome": "4. Júpiter", "cor": C_JUPITER, "fase": "Tempestade Elétrica", "obj": "20 fragmentos no caos.", "mec": "Raios se movem na horizontal."},
    {"nome": "5. Marte", "cor": C_MARTE, "fase": "Coleta Seletiva", "obj": "20 fragmentos reais.", "mec": "Itens falsos piscam e dão slow."},
    {"nome": "6. Terra", "cor": C_TERRA, "fase": "Defesa Orbital", "obj": "Usar Power-ups.", "mec": "Escudo, Imã e Slow-motion vs Lixo."},
    {"nome": "7. Vênus", "cor": C_VENUS, "fase": "Chuva Ácida", "obj": "Sobreviver e coletar.", "mec": "Poças de ácido dão dano no chão."},
    {"nome": "8. Mercúrio", "cor": C_MERCURIO, "fase": "Inferno de Velocidade", "obj": "Reflexos rápidos.", "mec": "Tudo cai 2x mais rápido."},
    {"nome": "9. O Sol", "cor": C_SOL, "fase": "Onda de Erupção (BOSS)", "obj": "Sobreviver ao Boss.", "mec": "Esconder-se nas sombras durante erupções."},
]

class Botao:
   def __init__(self, x, y, largura, altura, texto):
       self.rect = pygame.Rect(x, y, largura, altura)
       self.texto = texto
       self.cor_normal = CINZA_BOTAO
       self.cor_hover = (80, 80, 100)
  
   def desenhar(self, superficie):
       pos_mouse = pygame.mouse.get_pos()
       cor = self.cor_hover if self.rect.collidepoint(pos_mouse) else self.cor_normal
       pygame.draw.rect(superficie, cor, self.rect, border_radius=12)
       pygame.draw.rect(superficie, BRANCO, self.rect, 2, border_radius=12)
       txt_surf = FONTE_BOTAO.render(self.texto, True, BRANCO)
       txt_rect = txt_surf.get_rect(center=self.rect.center)
       superficie.blit(txt_surf, txt_rect)

   def checar_clique(self):
       if self.rect.collidepoint(pygame.mouse.get_pos()):
           return True
       return False

def desenhar_estrelas_fundo():
   import random
   for _ in range(30):
       x = random.randint(0, LARGURA); y = random.randint(0, ALTURA)
       pygame.draw.circle(TELA, (200, 200, 255), (x, y), 1)

def tela_menu():
    # --- CÁLCULOS DE POSICIONAMENTO ---
    largura_botao = 200
    altura_botao = 50
    espacamento = 20 # Espaço entre botões
    
    # O X central é a metade da tela menos a metade do botão
    centro_x = LARGURA // 2 - largura_botao // 2
    
    # O Y inicial dos botões: começa um pouco abaixo do meio da tela
    inicio_y_botoes = ALTURA // 2 - 50 

    # Criamos os botões usando posições relativas
    btn_jogar = Botao(centro_x, inicio_y_botoes, largura_botao, altura_botao, "START GAME")
    btn_objetivos = Botao(centro_x, inicio_y_botoes + (altura_botao + espacamento), largura_botao, altura_botao, "OBJETIVOS")
    btn_creditos = Botao(centro_x, inicio_y_botoes + (altura_botao + espacamento) * 2, largura_botao, altura_botao, "CRÉDITOS")
    btn_sair = Botao(centro_x, inicio_y_botoes + (altura_botao + espacamento) * 3, largura_botao, altura_botao, "SAIR")
   
    rodando = True
    while rodando:
        TELA.fill(PRETO)
        desenhar_estrelas_fundo()
       
        # --- TÍTULOS CENTRALIZADOS ---
        # Renderiza os textos
        titulo = FONTE_TITULO.render("JORNADA SOLAR", True, AMARELO_SOL)
        subtitulo = FONTE_SUBTITULO.render("Drop & Catch Adventure", True, BRANCO)
        
        # Define a posição usando o centro da tela
        # rect.center = (X, Y) -> X é meio da tela, Y é 15% e 25% da altura
        rect_titulo = titulo.get_rect(center=(LARGURA // 2, ALTURA * 0.15))
        rect_subtitulo = subtitulo.get_rect(center=(LARGURA // 2, ALTURA * 0.25))
        
        # Desenha na tela usando os Rects calculados
        TELA.blit(titulo, rect_titulo)
        TELA.blit(subtitulo, rect_subtitulo)
       
        # Desenhar Botões
        btn_jogar.desenhar(TELA)
        btn_objetivos.desenhar(TELA)
        btn_creditos.desenhar(TELA)
        btn_sair.desenhar(TELA)
       
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                solicitar_transicao("sair")
            
            # Atalho ESC para sair
            if evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_ESCAPE:
                    solicitar_transicao("sair")

            if evento.type == pygame.MOUSEBUTTONDOWN:
                if btn_jogar.checar_clique():
                    solicitar_transicao("lobby")
                if btn_objetivos.checar_clique():
                    tela_objetivos()
                if btn_creditos.checar_clique():
                    tela_creditos()
                if btn_sair.checar_clique():
                    solicitar_transicao("sair")
       
        pygame.display.flip()

def solicitar_transicao(destino):
    """Escreve o destino no arquivo e fecha o Pygame"""
    with open("transicao.txt", "w") as f:
        f.write(destino)
    pygame.quit()
    sys.exit()

def tela_objetivos():
    # Botão voltar posicionado no canto inferior esquerdo (margem de 50px)
    # ou calculado dinamicamente (ex: 10% do fim da tela)
    btn_voltar = Botao(50, ALTURA - 80, 150, 50, "VOLTAR")
   
    rodando = True
    while rodando:
        TELA.fill(PRETO)
       
        # 1. TÍTULO CENTRALIZADO
        titulo = FONTE_TITULO.render("PLANETAS & MISSÕES", True, BRANCO)
        rect_titulo = titulo.get_rect(center=(LARGURA//2, ALTURA * 0.08)) # 8% do topo
        TELA.blit(titulo, rect_titulo)
       
        # 2. DEFINIÇÃO DAS COLUNAS (Porcentagem da Largura)
        # Coluna 1 (Nome): começa em 5% da largura
        x_coluna1 = LARGURA * 0.05
        # Coluna 2 (Fase): começa em 25% da largura
        x_coluna2 = LARGURA * 0.25
        # Coluna 3 (Descrição): começa em 50% da largura
        x_coluna3 = LARGURA * 0.50
        
        # 3. CÁLCULO DE ESPAÇAMENTO VERTICAL
        # Começa a desenhar em 15% da altura
        y_start = ALTURA * 0.15
        
        # Calcula quanto espaço cada linha pode ocupar
        # (Altura total - margem topo - margem baixo) / número de planetas
        espaco_disponivel = ALTURA * 0.75 
        padding = espaco_disponivel / len(PLANETAS)
        
        # Limita o tamanho máximo para não ficar muito espalhado em monitores gigantes
        if padding > 60: padding = 60
       
        for i, p in enumerate(PLANETAS):
            y_pos = y_start + (i * padding)
           
            # --- COLUNA 1: NOME DO PLANETA ---
            nome_surf = FONTE_SUBTITULO.render(p['nome'], True, p['cor'])
            # Alinha à esquerda na posição da coluna 1
            TELA.blit(nome_surf, (x_coluna1, y_pos))
           
            # --- COLUNA 2: NOME DA FASE ---
            fase_surf = FONTE_TEXTO.render(f"Fase: {p['fase']}", True, CINZA_CLARO)
            TELA.blit(fase_surf, (x_coluna2, y_pos))
           
            # --- COLUNA 3: OBJETIVO E MECÂNICA ---
            desc_texto = f"Obj: {p['obj']} | Mecânica: {p['mec']}"
            desc_surf = FONTE_TEXTO.render(desc_texto, True, BRANCO)
            TELA.blit(desc_surf, (x_coluna3, y_pos))
           
            # --- LINHA DIVISÓRIA ---
            # Vai de 5% da tela até 95% da tela
            linha_y = y_pos + padding - 5
            pygame.draw.line(TELA, (30, 30, 30), (LARGURA * 0.05, linha_y), (LARGURA * 0.95, linha_y), 1)

        btn_voltar.desenhar(TELA)
       
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                solicitar_transicao("sair")
            
            # Atalho ESC para voltar ao menu
            if evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_ESCAPE:
                    rodando = False

            if evento.type == pygame.MOUSEBUTTONDOWN:
                if btn_voltar.checar_clique():
                    rodando = False # Sai do loop e volta pro menu
       
        pygame.display.flip()

def tela_creditos():
    # Botão voltar no canto inferior esquerdo ou centralizado embaixo
    btn_voltar = Botao(50, ALTURA - 100, 150, 50, "VOLTAR")
   
    # (Sua lista de créditos continua igual...)
    linhas_creditos = [
       ("DESENVOLVIMENTO", 0),
       ("Eduardo Larson — Criação do menu e implementação do lobby", 1),
       ("João Samuel Luy — Desenvolvimento das fases dos planetas", 1),
       ("", 1),
       ("FERRAMENTAS UTILIZADAS", 0),
       ("Python | Panda3D | Pygame", 1),
       ("", 1),
       ("RECURSOS EXTERNOS", 0),
       ("Documentação e recursos do Panda3D (formato EGG)", 1),
       ("", 1),
       ("DISCIPLINA", 0),
       ("Computação Gráfica e Processamento Digital de Imagens", 1),
       ("Professor Jotair Elio Kwiatkowski Junior", 1),
       ("", 1),
       ("AGRADECIMENTOS", 0),
       ("Aos colegas que testaram e deram feedback.", 2),
       ("À instituição pela infraestrutura.", 2),
    ]

    rodando = True
    while rodando:
        TELA.fill(PRETO)
       
        titulo = FONTE_TITULO.render("CRÉDITOS", True, AMARELO_SOL)
        # Título a 10% da altura da tela
        rect_titulo = titulo.get_rect(center=(LARGURA // 2, ALTURA * 0.1))
        TELA.blit(titulo, rect_titulo)
       
        # Começa a desenhar os créditos a partir de 20% da tela
        y_atual = ALTURA * 0.20
        
        for texto, tipo in linhas_creditos:
            if tipo == 0: # Título de seção
                surf = FONTE_CREDITOS_TITULO.render(texto, True, (0, 200, 255))
                incremento = 40
            elif tipo == 1: # Texto normal
                surf = FONTE_CREDITOS_TEXTO.render(texto, True, BRANCO)
                incremento = 30
            elif tipo == 2: # Rodapé
                surf = FONTE_CREDITOS_RODAPE.render(texto, True, CINZA_CLARO)
                incremento = 25
            
            # Mágica da centralização:
            rect = surf.get_rect(center=(LARGURA // 2, y_atual))
            TELA.blit(surf, rect)
            y_atual += incremento
       
        btn_voltar.desenhar(TELA)
       
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                solicitar_transicao("sair")
            if evento.type == pygame.MOUSEBUTTONDOWN:
                if btn_voltar.checar_clique():
                    rodando = False
       
        pygame.display.flip()

if __name__ == "__main__":
   tela_menu()