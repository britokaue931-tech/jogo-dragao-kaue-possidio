# -*- coding: utf-8 -*-
"""Configurações e constantes do Dragão Py."""
from __future__ import annotations

import sys
from enum import Enum, auto
from typing import Tuple

import pygame

Color = Tuple[int, int, int]
Rect4 = Tuple[float, float, float, float]  # (x, y, largura, altura)

# Navegador (pygbag/Emscripten): celulares são mais lentos e o áudio precisa de mais folga
WEB = sys.platform == "emscripten"


# =============================================================================
# 1. CONFIGURAÇÕES
# =============================================================================
# Janela ----------------------------------------------------------------------
WIDTH, HEIGHT = 400, 640
FPS = 60
SIMULATION_STEP = 1 / 120
TITLE = "Dragão Py"

# Chão ------------------------------------------------------------------------
GROUND_HEIGHT = 100
GROUND_Y = HEIGHT - GROUND_HEIGHT   # coordenada Y onde o chão começa
GROUND_PERIOD = 24                  # largura do padrão do chão que se repete

# Personagem (valores de física em pixels e segundos) ---------------------------
BIRD_X = 110                 # posição horizontal fixa do pássaro
BIRD_START_Y = 290
BIRD_SIZE = (52, 58)         # tamanho dos sprites dos personagens
BIRD_RADIUS = 12             # raio da hitbox (menor que o sprite = mais justo)
GRAVITY = 1700.0             # aceleração para baixo (px/s²)
FLAP_VELOCITY = -460.0       # velocidade instantânea do pulo (px/s, negativo = sobe)
MAX_FALL_SPEED = 720.0       # velocidade terminal de queda

# Canos -----------------------------------------------------------------------
PIPE_WIDTH = 72
PIPE_CAP_HEIGHT = 30         # altura da "boca" do cano
PIPE_CAP_OVERHANG = 4        # quanto a boca sobra de cada lado do corpo
PIPE_CAP_WIDTH = PIPE_WIDTH + 2 * PIPE_CAP_OVERHANG
PIPE_SPACING = 245           # distância horizontal entre dois canos consecutivos
PIPE_MIN_MARGIN = 70         # espaço mínimo entre a abertura e o teto/chão
PIPE_MAX_SHIFT = 130         # variação máxima do centro da abertura entre canos (garante justiça)
FIRST_PIPE_X = WIDTH + 60    # onde nasce o primeiro cano

# Dificuldade progressiva ------------------------------------------------------
BASE_SPEED = 170.0           # velocidade inicial do mundo (px/s)
MAX_SPEED = 240.0
SPEED_PER_POINT = 2.5
BASE_GAP = 165.0             # tamanho inicial da abertura entre os canos
MIN_GAP = 135.0
GAP_SHRINK_PER_POINT = 1.0

# Modos para públicos e níveis de habilidade diferentes:
# (nome, descrição, abertura inicial, abertura mínima, velocidade, redução da abertura)
DIFFICULTIES = (
    ("APRENDIZ", "Mais espaço para aprender", 185.0, 155.0, 0.88, 0.70),
    ("CLÁSSICO", "Equilíbrio original", BASE_GAP, MIN_GAP, 1.0, 1.0),
    ("LENDÁRIO", "Rápido e com passagens estreitas", 153.0, 120.0, 1.12, 1.18),
)

# Tempos de interface (segundos) -------------------------------------------------
RESTART_DELAY = 0.45         # bloqueio curto após morrer (evita reinício acidental)
RESUME_COUNTDOWN = 1.5       # contagem 3-2-1 ao sair da pausa
FLAP_BUFFER_TIME = 0.12      # aceita um pouco antes da janela certa
SHAKE_TIME = 0.35
FLASH_TIME = 0.30
SCORE_POP_TIME = 0.15
PANEL_SLIDE_TIME = 0.55
FIRE_BREATH_TIME = 0.72
FIRE_EMIT_INTERVAL = 0.045

# Áudio -------------------------------------------------------------------------
SAMPLE_RATE = 22050 if WEB else 44100        # o navegador faz menos trabalho com taxa menor
AUDIO_BUFFER = 2048 if WEB else 512         # buffer maior no navegador evita falhas em celulares lentos

# Cores -------------------------------------------------------------------------
WHITE: Color = (255, 255, 255)
OUTLINE: Color = (72, 38, 110)        # roxo-escuro usado nos contornos
YELLOW: Color = (255, 230, 50)
ORANGE: Color = (240, 120, 40)
RED: Color = (225, 70, 55)
SKY_TOP: Color = (116, 171, 202)
SKY_BOTTOM: Color = (224, 226, 218)
DIRT_TOP: Color = (195, 167, 119)
DIRT_BOTTOM: Color = (146, 123, 98)
GRASS_A: Color = (106, 156, 111)
GRASS_B: Color = (135, 178, 129)
GRASS_DARK: Color = (70, 117, 86)
PANEL_BG: Color = (255, 238, 250)

# Climas progressivos: o índice muda a cada 10 pontos.
WEATHER_STAGES = (
    ("CÉU DE DOCES", SKY_TOP, SKY_BOTTOM, 0.0, "none", 0.0),
    ("VENTO SUAVE", (131, 174, 190), (207, 218, 211), 0.10, "none", 11.0),
    ("TEMPO FECHADO", (113, 140, 159), (184, 194, 197), 0.22, "none", 5.0),
    ("CHUVOSO", (75, 105, 126), (146, 168, 177), 0.75, "rain", 8.0),
    ("TROVOADA", (50, 62, 82), (107, 124, 141), 1.00, "rain", 14.0),
    ("PÔR DO SOL", (107, 112, 148), (214, 163, 125), 0.15, "none", 3.0),
    ("NEVE", (144, 174, 190), (222, 229, 226), 0.85, "snow", -6.0),
    ("LAVA", (61, 47, 57), (179, 105, 76), 1.00, "embers", 9.0),
)

# Desafios opcionais de uma partida: (tipo, texto, meta, bônus em pontos).
CHALLENGES = (
    ("stars", "Colete 3 estrelas", 3, 5),
    ("score", "Alcance 15 pontos", 15, 5),
    ("pipes", "Passe por 12 canos", 12, 5),
)
STAR_BONUS = 3
STAR_PIPE_INTERVAL = 2
STAR_PULL_SPEED = 760.0
STAR_PULL_DURATION = 1.35
STAR_PULL_COOLDOWN = 3.5
STAR_PULL_RANGE = 280.0
BIRD_DASH_STAR_COST = 3
BIRD_DASH_DISTANCE = 200.0       # o dash precisa chegar até o chefe (que fica à direita)
BIRD_DASH_DURATION = 2.5
MAX_ABILITY_CHARGES = 2
DRAGON_SHIELD_STAR_COST = 3
DRAGON_SHIELD_FLASH_TIME = 0.65
DRAGON_BREATH_STAR_COST = 3
DRAGON_BREATH_DURATION = 1.5
DRAGON_BREATH_RANGE = 300.0
CHARACTER_NAMES = ("DRAGÃO", "SAPO", "PÁSSARO", "FANTASMA", "CORUJA",
                   "FÊNIX", "BAIACU", "GATO NINJA", "ROBÔ")
CHARACTER_IDS = ("dragon", "frog", "bird", "ghost", "owl",
                 "phoenix", "puffer", "ninja", "robot")
# (dica da habilidade, cor de destaque no menu)
CHARACTER_INFO = {
    "dragon": ("SOPRO EXPLOSIVO", (192, 151, 255)),
    "frog": ("PUXE ESTRELAS", (140, 223, 142)),
    "bird": ("ULTRA-DASH", (255, 211, 96)),
    "ghost": ("ATRAVESSA CANOS", (190, 220, 255)),
    "owl": ("VISÃO NOTURNA", (214, 168, 110)),
    "phoenix": ("PULSO SOLAR + RENASCE", (255, 140, 70)),
    "puffer": ("MODO MINI", (110, 214, 232)),
    "ninja": ("SHURIKEN", (236, 90, 90)),
    "robot": ("CÂMERA LENTA", (130, 226, 240)),
}
# Como desbloquear: (tipo, valor, texto exibido). Os três primeiros são livres.
CHARACTER_UNLOCKS = {
    "dragon": ("free", 0, ""),
    "frog": ("free", 0, ""),
    "bird": ("free", 0, ""),
    "ghost": ("score", 15, "Faça 15 pontos em uma partida"),
    "owl": ("stars", 25, "Colete 25 estrelas no total"),
    "phoenix": ("dragon_gold", 30, "Faça 30 pontos com o Dragão"),
    "puffer": ("bosses", 1, "Derrote 1 chefe (modo Aventura)"),
    "ninja": ("challenges", 3, "Conclua 3 desafios"),
    "robot": ("games", 25, "Jogue 25 partidas"),
}

# Habilidades dos personagens novos ---------------------------------------------
ABILITY_STAR_COST = 3
GHOST_PHASE_DURATION = 2.2
OWL_VISION_DURATION = 5.0
PHOENIX_PULSE_RADIUS = 230.0
PHOENIX_PULSE_TIME = 0.55
PHOENIX_REVIVE_INVULN = 1.6
PUFFER_MINI_DURATION = 3.0
PUFFER_MINI_RADIUS = 6.0
NINJA_BLINK_RANGE = 150.0
NINJA_COOLDOWN = 5.0
SHURIKEN_SPEED = 520.0
SHURIKEN_RADIUS = 10.0
SHURIKEN_LIFETIME = 2.5
SHURIKEN_BOSS_DAMAGE = 0.22
ROBOT_SLOW_DURATION = 2.5
ROBOT_SLOW_FACTOR = 0.6
FROG_BUBBLE_ABSORBS = 1          # o Sapo começa com uma bolha que salva do chão
BIRD_GLIDE_TIME = 1.0            # segundos de planeio (segurando o pulo)
BIRD_GLIDE_GRAVITY = 0.45        # fração da gravidade durante o planeio
HIT_INVULN_TIME = 0.7            # proteção curta depois de absorver um golpe
DRAGON_FREEZE_DURATION = 2.5     # SOPRO GÉLIDO (tecla Q, gasta 2 cargas): o mundo congela
DRAGON_FREEZE_COST = 2
BOSS_DAMAGE_FREEZE = 0.35

# Power-ups coletáveis (aparecem entre os canos) ----------------------------------
POWERUP_KINDS = ("magnet", "mini", "slow", "heart", "gold")
POWERUP_INFO = {
    # tipo: (nome, duração em segundos (0 = instantâneo), cor)
    "magnet": ("ÍMÃ", 8.0, (235, 90, 90)),
    "mini": ("MINI", 5.0, (110, 214, 232)),
    "slow": ("RELÓGIO", 4.0, (160, 140, 255)),
    "heart": ("CORAÇÃO", 0.0, (255, 100, 140)),
    "gold": ("PONTO DUPLO", 10.0, (255, 214, 70)),
}
POWERUP_PAIR_INTERVAL = 3        # um power-up a cada N pares de canos
MAGNET_RANGE = 210.0
MINI_RADIUS = 7.0
SLOW_FACTOR = 0.65
MAX_HEARTS = 3

# Combo de passagens perfeitas: bônus = 1 + combo // COMBO_STEP (máximo COMBO_MAX_BONUS)
COMBO_STEP = 3
COMBO_MAX_BONUS = 4

# Modos de jogo ------------------------------------------------------------------
MODES = (
    ("classic", "ORIGINAL", "Regras originais + power-ups"),
    ("adventure", "AVENTURA", "Obstáculos, clima e chefes"),
    ("zen", "ZEN", "Sem morrer, só relaxe"),
    ("daily", "DIÁRIO", "A mesma fase para todos hoje"),
    ("ghost", "FANTASMA", "Corra contra o seu recorde"),
    ("duo", "DUPLO", "2 jogadores, um de cada vez"),
)
GHOST_TRACK_SEED = 20240607      # pista fixa do modo Fantasma
GHOST_SAMPLE_INTERVAL = 0.1
ZEN_SPEED_SCALE = 0.8

# Obstáculos do modo Aventura ----------------------------------------------------
MOVING_PIPE_MIN_PIPES = 6         # a partir do 6º cano criado (conta canos, não pontos)
MOVING_PIPE_CHANCE = 0.4
MOVING_PIPE_MAX_AMP = 26.0
BLADE_MIN_PAIRS = 12             # hélices só depois de 12 pares de canos
BLADE_CHANCE = 0.22
BLADE_LENGTH = 62.0
BAT_MIN_SCORE = 6
BAT_RADIUS = 11.0
BAT_INTERVAL = (5.5, 9.0)
LIGHTNING_WARN = 1.0
LIGHTNING_STRIKE = 0.28
LIGHTNING_INTERVAL = (4.5, 7.5)
LAVA_BUBBLE_INTERVAL = (1.6, 3.0)
BOSS_EVERY = 100
BOSS_DURATION = 13.0             # tempo para o chefe se cansar
BOSS_DAMAGE_BREATH = 0.30        # fração da vida perdida pelo sopro do dragão
BOSS_DAMAGE_PULSE = 0.30
BOSS_DAMAGE_DASH = 0.22
BOSS_DAMAGE_STRIKE = 0.25        # golpe em linha reta (língua, garra, laser, espectro): fração da vida
BOSS_STRIKE_RANGE = 300.0        # alcance dos golpes em linha reta (chega até o chefe)
BOSS_STRIKE_HALF_HEIGHT = 26.0   # metade da altura de um golpe em linha
BOSS_BEAM_TIME = 0.34            # tempo em que o golpe em linha fica visível
PUFFER_SPIKE_RADIUS = 190.0      # alcance dos espinhos do Baiacu (chega até o chefe)
BOSS_REWARD = 10
WEATHER_THUNDER = 4              # índices em WEATHER_STAGES
WEATHER_SNOW = 6
WEATHER_LAVA = 7
SNOW_GRAVITY_SCALE = 0.86
SNOW_FLAP_SCALE = 0.92

# Moedas e loja ------------------------------------------------------------------
SKINS = (("NORMAL", 0), ("DOURADO", 40), ("GELO", 40), ("ROSA", 30), ("SOMBRIO", 50))
HATS = (("NENHUM", 0), ("COROA", 40), ("CARTOLA", 30), ("FESTA", 25))
TRAILS = (("NENHUM", 0), ("ARCO-ÍRIS", 50), ("FOGO", 40), ("ESTRELAS", 40), ("BOLHAS", 30))
# (id, nome, descrição, preços de cada nível)
UPGRADES = (
    ("cooldown", "RECARGA RÁPIDA", "Sapo e Gato recarregam 15% mais rápido", (30, 60, 100)),
    ("charges", "CARGA EXTRA", "+1 carga máxima de habilidade", (80,)),
    ("start", "ENERGIA INICIAL", "Começa com cargas de habilidade", (40, 90)),
    ("stars", "ESTRELAS BRILHANTES", "Cada estrela vale +1 ponto", (50, 100, 150)),
)
COINS_PER_STAR = 1
COINS_PER_SCORE = 4              # 1 moeda a cada N pontos

# Missões diárias: (id, texto, meta, recompensa em moedas)
MISSION_POOL = (
    ("pipes", "Passe por 30 canos", 30, 15),
    ("stars", "Colete 10 estrelas", 10, 15),
    ("perfect", "Faça 8 passagens perfeitas", 8, 20),
    ("score", "Marque 20 pontos em uma partida", 20, 20),
    ("powerups", "Pegue 4 power-ups", 4, 15),
    ("abilities", "Use habilidades 6 vezes", 6, 15),
    ("bats", "Derrote 3 inimigos", 3, 25),
    ("bosses", "Derrote 1 chefe", 1, 40),
    ("games", "Jogue 5 partidas", 5, 10),
)

# Conquistas: (id, nome, descrição, estatística, valor necessário)
ACHIEVEMENTS = (
    ("first", "Primeiro voo", "Complete uma partida", "games", 1),
    ("bronze", "Medalha de Bronze", "Faça 10 pontos", "best_score", 10),
    ("silver", "Medalha de Prata", "Faça 20 pontos", "best_score", 20),
    ("gold", "Medalha de Ouro", "Faça 30 pontos", "best_score", 30),
    ("platinum", "Medalha de Platina", "Faça 40 pontos", "best_score", 40),
    ("collector", "Colecionador", "Colete 100 estrelas", "stars", 100),
    ("perfect", "Perfeccionista", "Combo de 10 passagens perfeitas", "best_combo", 10),
    ("slayer", "Caçador de chefes", "Derrote um chefe", "bosses", 1),
    ("hunter", "Caçador de monstros", "Derrote 10 inimigos", "bats", 10),
    ("champion", "Campeão", "Conclua a campanha da Aventura", "campaigns", 1),
    ("zoo", "Zoológico completo", "Desbloqueie todos os personagens", "unlocked", 9),
    ("rich", "Cofre cheio", "Ganhe 300 moedas no total", "lifetime_coins", 300),
    ("marathon", "Maratonista", "Voe por 30 minutos no total", "time", 1800),
    ("traveler", "Viajante do tempo", "Jogue o modo Diário", "daily_played", 1),
)
# Medalhas: (pontos mínimos, nome, cor base, cor de brilho) — da maior para a menor
MEDALS = (
    (40, "Platina", (200, 225, 235), (245, 252, 255)),
    (30, "Ouro", (240, 190, 40), (255, 232, 130)),
    (20, "Prata", (190, 195, 205), (240, 242, 248)),
    (10, "Bronze", (205, 127, 60), (240, 180, 120)),
)


PAUSE_BUTTON = pygame.Rect(10, 10, 44, 44)
SOUND_BUTTON = pygame.Rect(WIDTH - 54, 10, 44, 44)
# Vez do jogador 2 no Duplo: painel e setas que trocam o personagem (desenho e toque usam as mesmas posições).
DUO_TURN_PANEL = pygame.Rect(40, 170, WIDTH - 80, 300)
DUO_PREV_BUTTON = pygame.Rect(DUO_TURN_PANEL.x + 16, DUO_TURN_PANEL.y + 170, 40, 40)
DUO_NEXT_BUTTON = pygame.Rect(DUO_TURN_PANEL.right - 56, DUO_TURN_PANEL.y + 170, 40, 40)
ABILITY_BUTTON = pygame.Rect(WIDTH - 72, HEIGHT - 80, 58, 58)
PERFECT_MARGIN = 22          # distância do centro que conta como passagem perfeita

FINGERDOWN = getattr(pygame, "FINGERDOWN", -1)
FINGERUP = getattr(pygame, "FINGERUP", -3)
FINGERMOTION = getattr(pygame, "FINGERMOTION", -4)
WINDOWFOCUSLOST = getattr(pygame, "WINDOWFOCUSLOST", -2)

# Controle (gamepad): botão -> tecla equivalente do teclado. Os nomes seguem o layout
# Xbox; controles de outras marcas podem numerar os botões de outra forma.
GAMEPAD_BUTTON_KEYS = {
    0: pygame.K_SPACE,   # A: pular e confirmar
    1: pygame.K_ESCAPE,  # B: pausar e voltar
    2: pygame.K_e,       # X: habilidade
    3: pygame.K_b,       # Y: loja (nos menus)
    7: pygame.K_p,       # Start: pausar e continuar
}
GAMEPAD_STICK_DEADZONE = 0.5    # quanto o analógico precisa ser empurrado para contar como direção

# Eventos que podem não existir em versões antigas do Pygame.

class State(Enum):
    """Estados possíveis do jogo (máquina de estados)."""
    MENU = auto()       # tela inicial
    READY = auto()      # partida preparada, aguardando o primeiro comando
    PLAYING = auto()    # partida em andamento
    PAUSED = auto()     # partida congelada
    DYING = auto()      # pássaro bateu em um cano e está caindo
    GAME_OVER = auto()  # painel final com pontuação e opção de reiniciar
    HUB = auto()        # loja, missões, conquistas e estatísticas
    SELECT = auto()     # preparar a partida: personagem, modo, dificuldade e desafio
    SETTINGS = auto()   # configurações (áudio, qualidade, tela, acessibilidade)
    VICTORY = auto()    # campanha concluída (modo Aventura)
    TURN = auto()       # troca de jogador no modo Duplo
    HELP = auto()       # como jogar: comandos de teclado, controle e toque, com dicas


# =============================================================================
# Qualidade gráfica, interface e remasterização
# =============================================================================
QUALITY_NAMES = ("BAIXA", "MÉDIA", "ALTA")
# Cada nível liga ou desliga recursos caros; o jogo escolhe o nível salvo nas configurações.
QUALITY_PRESETS = (
    # BAIXA: para computadores mais fracos
    {"particles": 60, "glow": False, "shadows": False, "decor": False, "vignette": False,
     "weather": 0.4, "layers": 2},
    # MÉDIA
    {"particles": 160, "glow": True, "shadows": True, "decor": True, "vignette": True,
     "weather": 0.75, "layers": 3},
    # ALTA
    {"particles": 360, "glow": True, "shadows": True, "decor": True, "vignette": True,
     "weather": 1.0, "layers": 4},
)
MAX_FRAME_TIME = 0.1             # evita o "efeito bola de neve" depois de travadas (arrastar a janela)
HIT_STOP_TIME = 0.06             # congelamento de impacto (segundos)

# Transições de tela
TRANSITION_OUT = 0.16
TRANSITION_IN = 0.24
TRANSITION_COLOR = (8, 14, 32)

# Chefes e campanha (modo Aventura)
BOSS_TIERS = 3                   # ao derrotar o 3º chefe a campanha termina em VITÓRIA
VICTORY_COINS = 40

# Inimigos extras do modo Aventura
DIVER_MIN_SCORE = 12
DIVER_INTERVAL = (7.0, 11.0)
DIVER_WARN = 0.9                 # tempo do aviso antes do mergulho
WISP_MIN_SCORE = 20
WISP_INTERVAL = (11.0, 16.0)
WISP_LIFETIME = 7.0

# Música: volumes padrão (0 a 1)
DEFAULT_MUSIC_VOLUME = 0.7
DEFAULT_SFX_VOLUME = 0.9

# Cor que "pinta" as camadas do cenário em cada clima (multiplica as cores originais).
STAGE_TINTS = (
    (255, 255, 255), (236, 246, 246), (212, 222, 232), (176, 192, 208),
    (138, 152, 176), (255, 206, 176), (232, 244, 255), (214, 152, 132),
)
# Velocidade de cada camada de paralaxe, como fração da velocidade do mundo.
PARALLAX_FACTORS = {"mountains": 0.03, "city": 0.08, "hills": 0.22, "trees": 0.40, "bushes": 0.62}

# Descrição curta de cada personagem (mostrada na seleção).
CHARACTER_DESC = {
    "dragon": ("Escudo automático contra batidas e", "sopro de fogo que queima canos (Q: gelo)."),
    "frog": ("Língua que puxa estrelas de longe e", "bolha que salva da primeira queda."),
    "bird": ("Ultra-dash que quebra obstáculos e", "planeio ao segurar o pulo."),
    "ghost": ("Atravessa canos por alguns segundos", "e tem a hitbox menor."),
    "owl": ("Visão noturna: mostra a rota ideal", "pelas próximas aberturas."),
    "phoenix": ("Pulso solar que queima tudo em volta;", "renasce uma vez por partida."),
    "puffer": ("Encolhe para passar nos vãos mais", "apertados (modo mini)."),
    "ninja": ("Arremessa uma shuriken que quebra canos", "e elimina inimigos no caminho."),
    "robot": ("Câmera lenta: o mundo desacelera", "e dá tempo de respirar."),
}
