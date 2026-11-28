# -*- coding: utf-8 -*-
"""
SOLDADO ESTELAR - Shooter en primera persona (raycasting) con pygame

Requisitos:   pip install pygame
Ejecutar:     python3 soldado_estelar.py   (en Geany: tecla F5)

CONTROLES
  W/S o flechas arriba/abajo ... avanzar / retroceder
  A/D ......................... moverse de lado
  Ratón o flechas izq/der ..... girar
  Clic izquierdo o ESPACIO .... disparar
  M ........................... mostrar/ocultar minimapa
  ESC ......................... pausa
"""
import math
import random
import sys
from collections import deque

import pygame

# ----------------------------------------------------------------------
# CONFIGURACIÓN
# ----------------------------------------------------------------------
SCREEN_W, SCREEN_H = 960, 600
RENDER_W, RENDER_H = 320, 200          # resolución interna (se escala a pantalla)
FOV = math.radians(66)
FPS = 60
MAP_SIZE = 24
MAX_LEVEL = 10

PLAYER_SPEED = 3.2                      # casillas por segundo
TURN_SPEED = 2.4                        # radianes por segundo (teclado)
MOUSE_SENS = 0.0025
FIRE_DELAY = 0.28                       # segundos entre disparos

# Velocidad de los proyectiles (casillas por segundo).
# El tiempo de llegada = distancia / velocidad.
BULLET_SPEED = 18.0                     # bala del jugador
ENEMY_BULLET_SPEED = 6.0                # plasma enemigo (más lento: se puede esquivar)
PLAYER_DAMAGE = 25

# Planetas: (nombre, color pared 1, color pared 2, color techo, color suelo)
PLANETS = [
    ("Kepler-9",       (120, 70, 50),  (150, 100, 60),  (40, 20, 30),  (60, 35, 25)),
    ("Xerión",         (60, 110, 90),  (80, 150, 110),  (15, 40, 40),  (25, 60, 45)),
    ("Nébula Prime",   (100, 70, 140), (140, 100, 180), (30, 15, 50),  (45, 30, 70)),
    ("Titán Rojo",     (150, 50, 45),  (180, 80, 60),   (50, 15, 15),  (70, 25, 20)),
    ("Zeta Reticuli",  (70, 100, 150), (100, 140, 190), (15, 25, 50),  (30, 45, 70)),
    ("Gliese 581",     (130, 130, 60), (170, 160, 80),  (45, 45, 20),  (70, 65, 30)),
    ("Ónix",           (90, 90, 100),  (130, 130, 140), (20, 20, 30),  (40, 40, 50)),
    ("Helios Gamma",   (180, 110, 40), (210, 150, 60),  (60, 35, 10),  (90, 55, 20)),
    ("Abismo Violeta", (110, 50, 120), (150, 80, 160),  (35, 10, 45),  (55, 25, 65)),
    ("Núcleo Omega",   (60, 140, 60),  (90, 180, 90),   (10, 45, 15),  (25, 70, 25)),
]

# Tipos de enemigos: más fuertes = más vida, daño y cadencia
ENEMY_TYPES = {
    "larva":      dict(nombre="Larva",      hp=30,  speed=1.3, damage=6,  fire=2.0, radius=0.35, scale=0.7,  score=100),
    "guerrero":   dict(nombre="Guerrero",   hp=70,  speed=1.5, damage=10, fire=1.6, radius=0.40, scale=0.9,  score=200),
    "bruto":      dict(nombre="Bruto",      hp=160, speed=1.1, damage=18, fire=1.9, radius=0.50, scale=1.15, score=400),
    "comandante": dict(nombre="Comandante", hp=280, speed=1.7, damage=24, fire=1.0, radius=0.55, scale=1.3,  score=800),
}

# Escala y elevación de cada sprite: (escala, elevación sobre el suelo)
SPRITE_INFO = {
    "larva": (0.7, 0.0), "guerrero": (0.9, 0.0), "bruto": (1.15, 0.0), "comandante": (1.3, 0.0),
    "rehen": (0.95, 0.0), "colono": (0.9, 0.0), "criatura": (0.6, 0.0),
    "ammo": (0.4, 0.0), "armor": (0.45, 0.0), "medkit": (0.4, 0.0),
    "bala_p": (0.12, 0.42), "bala_e": (0.22, 0.40),
}


# ----------------------------------------------------------------------
# SPRITES (se dibujan por código, no hacen falta imágenes)
# ----------------------------------------------------------------------
def oscurecer(c, v):
    return tuple(max(0, x - v) for x in c)


def sprite_alien(color, cuernos=False, ojos=(255, 30, 30)):
    s = pygame.Surface((64, 64), pygame.SRCALPHA)
    d = oscurecer(color, 70)
    pygame.draw.rect(s, d, (8, 32, 8, 22))
    pygame.draw.rect(s, d, (48, 32, 8, 22))
    pygame.draw.rect(s, d, (20, 54, 9, 10))
    pygame.draw.rect(s, d, (35, 54, 9, 10))
    pygame.draw.ellipse(s, d, (14, 26, 36, 34))
    pygame.draw.ellipse(s, color, (16, 28, 32, 28))
    pygame.draw.ellipse(s, color, (18, 4, 28, 28))
    pygame.draw.ellipse(s, ojos, (22, 14, 9, 6))
    pygame.draw.ellipse(s, ojos, (34, 14, 9, 6))
    if cuernos:
        pygame.draw.polygon(s, (230, 230, 200), [(20, 10), (14, 0), (26, 6)])
        pygame.draw.polygon(s, (230, 230, 200), [(44, 10), (50, 0), (38, 6)])
    return s


def sprite_humano(traje, marcador=False):
    s = pygame.Surface((64, 64), pygame.SRCALPHA)
    pygame.draw.rect(s, oscurecer(traje, 60), (22, 44, 8, 20))
    pygame.draw.rect(s, oscurecer(traje, 60), (34, 44, 8, 20))
    pygame.draw.rect(s, traje, (20, 20, 24, 28))
    pygame.draw.rect(s, traje, (12, 22, 8, 22))
    pygame.draw.rect(s, traje, (44, 22, 8, 22))
    pygame.draw.circle(s, (235, 190, 150), (32, 13), 9)
    pygame.draw.rect(s, (60, 40, 20), (24, 4, 16, 5))
    if marcador:   # cuerda y rombo amarillo sobre el rehén
        pygame.draw.rect(s, (200, 200, 200), (20, 34, 24, 3))
        pygame.draw.polygon(s, (255, 230, 0), [(32, 0), (37, 4), (32, 8), (27, 4)])
    return s


def sprite_animal():
    s = pygame.Surface((64, 64), pygame.SRCALPHA)
    pelo = (150, 105, 60)
    pygame.draw.rect(s, oscurecer(pelo, 50), (14, 46, 6, 18))
    pygame.draw.rect(s, oscurecer(pelo, 50), (24, 46, 6, 18))
    pygame.draw.rect(s, oscurecer(pelo, 50), (38, 46, 6, 18))
    pygame.draw.rect(s, oscurecer(pelo, 50), (48, 46, 6, 18))
    pygame.draw.ellipse(s, pelo, (8, 26, 48, 26))
    pygame.draw.circle(s, pelo, (54, 26), 9)
    pygame.draw.polygon(s, pelo, [(50, 20), (52, 10), (56, 19)])
    pygame.draw.circle(s, (0, 0, 0), (57, 25), 2)
    pygame.draw.line(s, pelo, (8, 32), (0, 20), 4)
    return s


def sprite_ammo():
    s = pygame.Surface((64, 64), pygame.SRCALPHA)
    pygame.draw.rect(s, (200, 170, 30), (10, 34, 44, 28))
    pygame.draw.rect(s, (90, 70, 10), (10, 34, 44, 28), 3)
    for i in range(4):
        pygame.draw.rect(s, (230, 230, 230), (16 + i * 10, 24, 6, 14))
        pygame.draw.rect(s, (200, 120, 30), (16 + i * 10, 20, 6, 6))
    return s


def sprite_armor():
    s = pygame.Surface((64, 64), pygame.SRCALPHA)
    pygame.draw.polygon(s, (70, 130, 230), [(10, 20), (54, 20), (50, 48), (32, 62), (14, 48)])
    pygame.draw.polygon(s, (170, 210, 255), [(10, 20), (54, 20), (50, 48), (32, 62), (14, 48)], 3)
    pygame.draw.rect(s, (170, 210, 255), (29, 26, 6, 24))
    return s


def sprite_medkit():
    s = pygame.Surface((64, 64), pygame.SRCALPHA)
    pygame.draw.rect(s, (240, 240, 240), (10, 30, 44, 32))
    pygame.draw.rect(s, (150, 150, 150), (10, 30, 44, 32), 3)
    pygame.draw.rect(s, (220, 30, 30), (28, 36, 8, 20))
    pygame.draw.rect(s, (220, 30, 30), (22, 42, 20, 8))
    return s


def sprite_bala(color):
    s = pygame.Surface((64, 64), pygame.SRCALPHA)
    for r, a in ((30, 60), (22, 120), (14, 200)):
        pygame.draw.circle(s, color + (a,), (32, 32), r)
    pygame.draw.circle(s, (255, 255, 255), (32, 32), 8)
    return s


def construir_sprites():
    spr = {
        "larva": sprite_alien((120, 220, 90)),
        "guerrero": sprite_alien((200, 90, 220), ojos=(255, 220, 0)),
        "bruto": sprite_alien((200, 70, 50), cuernos=True),
        "comandante": sprite_alien((60, 60, 90), cuernos=True, ojos=(0, 255, 255)),
        "rehen": sprite_humano((240, 130, 20), marcador=True),
        "colono": sprite_humano((70, 110, 200)),
        "criatura": sprite_animal(),
        "ammo": sprite_ammo(), "armor": sprite_armor(), "medkit": sprite_medkit(),
        "bala_p": sprite_bala((255, 230, 80)),
        "bala_e": sprite_bala((80, 255, 120)),
    }
    for k in ("larva", "guerrero", "bruto", "comandante"):   # versión "herido" en rojo
        h = spr[k].copy()
        h.fill((140, 0, 0, 0), special_flags=pygame.BLEND_RGB_ADD)
        spr[k + "_hit"] = h
    return spr


# ----------------------------------------------------------------------
# GENERACIÓN DE NIVELES
# ----------------------------------------------------------------------
def generar_nivel(nivel):
    """Devuelve (rejilla, inicio, celdas_alcanzables)."""
    g = [[0] * MAP_SIZE for _ in range(MAP_SIZE)]
    for i in range(MAP_SIZE):
        g[0][i] = g[MAP_SIZE - 1][i] = g[i][0] = g[i][MAP_SIZE - 1] = 1
    # obstáculos sueltos
    dens = min(0.06 + 0.008 * nivel, 0.14)
    for y in range(2, MAP_SIZE - 2):
        for x in range(2, MAP_SIZE - 2):
            if random.random() < dens:
                g[y][x] = random.choice((1, 2))
    # muros cortos
    for _ in range(6 + nivel // 2):
        x, y = random.randint(3, MAP_SIZE - 4), random.randint(3, MAP_SIZE - 4)
        dx, dy = random.choice(((1, 0), (0, 1)))
        t = random.choice((1, 2))
        for _ in range(random.randint(3, 6)):
            if 1 < x < MAP_SIZE - 2 and 1 < y < MAP_SIZE - 2:
                g[y][x] = t
            x += dx
            y += dy
    # zona libre de inicio
    for y in range(1, 5):
        for x in range(1, 5):
            g[y][x] = 0
    # celdas alcanzables desde el inicio; las demás se rellenan
    inicio = (2, 2)
    visto = {inicio}
    cola = deque([inicio])
    while cola:
        cx, cy = cola.popleft()
        for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
            if (nx, ny) not in visto and g[ny][nx] == 0:
                visto.add((nx, ny))
                cola.append((nx, ny))
    for y in range(MAP_SIZE):
        for x in range(MAP_SIZE):
            if g[y][x] == 0 and (x, y) not in visto:
                g[y][x] = 1
    return g, inicio, list(visto)


# ----------------------------------------------------------------------
# ENTIDADES
# ----------------------------------------------------------------------
class Jugador:
    def __init__(self, x, y, ang):
        self.x, self.y, self.angle = x, y, ang
        self.health = 100
        self.armor = 0
        self.ammo = 60
        self.cooldown = 0.0
        self.recoil = 0.0
        self.hurt = 0.0
        self.caminando = 0.0


class Enemigo:
    def __init__(self, x, y, tipo, nivel):
        d = ENEMY_TYPES[tipo]
        self.tipo = tipo
        self.x, self.y = x, y
        self.hp = d["hp"] * (1 + 0.12 * (nivel - 1))
        self.speed = d["speed"] * (1 + 0.03 * (nivel - 1))
        self.damage = d["damage"] * (1 + 0.10 * (nivel - 1))
        self.fire = d["fire"] / (1 + 0.05 * (nivel - 1))
        self.radius = d["radius"]
        self.score = d["score"]
        self.cool = random.uniform(0.5, 2.0)
        self.alerta = 0.0
        self.hurt = 0.0
        self.wander_t = 0.0
        self.wander_a = random.uniform(0, math.tau)


class Neutral:
    """Colonos y criaturas inocentes: NO hay que dispararles."""
    def __init__(self, x, y, tipo):
        self.x, self.y, self.tipo = x, y, tipo
        self.hp = 20
        self.wander_t = 0.0
        self.wander_a = random.uniform(0, math.tau)


class Rehen:
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.salvado = False


class Objeto:
    def __init__(self, x, y, tipo):
        self.x, self.y, self.tipo = x, y, tipo


class Bala:
    def __init__(self, x, y, ang, vel, dueno, dano):
        self.x, self.y = x, y
        self.dx, self.dy = math.cos(ang), math.sin(ang)
        self.vel = vel
        self.dueno = dueno
        self.dano = dano
        self.recorrido = 0.0
        self.viva = True


# ----------------------------------------------------------------------
# JUEGO
# ----------------------------------------------------------------------
class Juego:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
        pygame.display.set_caption("Soldado Estelar")
        self.clock = pygame.time.Clock()
        self.render = pygame.Surface((RENDER_W, RENDER_H))
        self.f_chica = pygame.font.SysFont("consolas,dejavusansmono,monospace", 16, bold=True)
        self.f_media = pygame.font.SysFont("consolas,dejavusansmono,monospace", 22, bold=True)
        self.f_grande = pygame.font.SysFont("consolas,dejavusansmono,monospace", 48, bold=True)
        self.sprites = construir_sprites()
        self.estado = "menu"
        self.nivel = 1
        self.puntos = 0
        self.minimapa = True
        self.msgs = []
        self.motivo = ""
        self.zbuf = [0.0] * RENDER_W

    # ------------------------------------------------------------ niveles
    def nuevo_juego(self):
        self.nivel = 1
        self.puntos = 0
        self.jugador = None
        self.iniciar_nivel(1)

    def iniciar_nivel(self, nivel):
        self.nivel = nivel
        viejo = getattr(self, "jugador", None)
        self.grid, inicio, celdas = generar_nivel(nivel)
        self.planeta = PLANETS[(nivel - 1) % len(PLANETS)]
        ang = math.atan2(MAP_SIZE / 2 - 2.5, MAP_SIZE / 2 - 2.5)
        p = Jugador(inicio[0] + 0.5, inicio[1] + 0.5, ang)
        if viejo:   # se conserva parte del equipo entre niveles
            p.health = min(100, viejo.health + 30)
            p.armor = viejo.armor
            p.ammo = viejo.ammo + 20
        self.jugador = p

        random.shuffle(celdas)

        def tomar(dist_min):
            for i, (cx, cy) in enumerate(celdas):
                if math.hypot(cx - inicio[0], cy - inicio[1]) >= dist_min:
                    celdas.pop(i)
                    return cx + 0.5, cy + 0.5
            cx, cy = celdas.pop()
            return cx + 0.5, cy + 0.5

        self.n_rehenes = min(2 + nivel // 2, 6)
        self.rehenes = [Rehen(*tomar(8)) for _ in range(self.n_rehenes)]
        self.rescatados = 0
        self.enemigos = [Enemigo(*tomar(6), self.tipo_enemigo(nivel), nivel)
                         for _ in range(min(3 + 2 * nivel, 24))]
        self.neutrales = [Neutral(*tomar(4), random.choice(("colono", "criatura")))
                          for _ in range(2 + nivel // 3)]
        self.objetos = ([Objeto(*tomar(3), "ammo") for _ in range(4 + nivel // 2)]
                        + [Objeto(*tomar(3), "armor") for _ in range(1 + nivel // 3)]
                        + [Objeto(*tomar(3), "medkit") for _ in range(2)])
        self.balas = []
        self.inocentes = 0
        self.msgs = []
        self.mensaje("Misión: rescata a %d rehenes en %s" % (self.n_rehenes, self.planeta[0]), 5)
        self.fondo = self.crear_fondo()
        self.estado = "play"
        self.capturar_raton(True)

    @staticmethod
    def tipo_enemigo(nivel):
        pool = ["larva"] * max(1, 6 - nivel) + ["guerrero"] * (2 + nivel // 2)
        if nivel >= 3:
            pool += ["bruto"] * (nivel // 2)
        if nivel >= 6:
            pool += ["comandante"] * (nivel - 4)
        return random.choice(pool)

    def crear_fondo(self):
        s = pygame.Surface((RENDER_W, RENDER_H))
        techo, suelo = self.planeta[3], self.planeta[4]
        mitad = RENDER_H // 2
        for y in range(mitad):
            t = 0.5 + 0.5 * y / mitad
            pygame.draw.line(s, tuple(min(255, int(c * t)) for c in techo), (0, y), (RENDER_W, y))
        for y in range(mitad, RENDER_H):
            t = 0.4 + 0.8 * (y - mitad) / mitad
            pygame.draw.line(s, tuple(min(255, int(c * t)) for c in suelo), (0, y), (RENDER_W, y))
        return s

    def capturar_raton(self, on):
        pygame.event.set_grab(on)
        pygame.mouse.set_visible(not on)
        pygame.mouse.get_rel()

    def mensaje(self, texto, seg=3, color=(255, 255, 255)):
        self.msgs.append([texto, seg, color])
        self.msgs = self.msgs[-5:]

    # ------------------------------------------------------------ colisiones
    def libre(self, x, y, r):
        for cx, cy in ((x - r, y - r), (x + r, y - r), (x - r, y + r), (x + r, y + r)):
            if self.grid[int(cy)][int(cx)]:
                return False
        return True

    def mover(self, e, dx, dy, r=0.3):
        if self.libre(e.x + dx, e.y, r):
            e.x += dx
        if self.libre(e.x, e.y + dy, r):
            e.y += dy

    def linea_vision(self, x0, y0, x1, y1):
        d = math.hypot(x1 - x0, y1 - y0)
        n = int(d / 0.2) + 1
        for i in range(1, n):
            t = i / n
            if self.grid[int(y0 + (y1 - y0) * t)][int(x0 + (x1 - x0) * t)]:
                return False
        return True

    # ------------------------------------------------------------ actualización
    def update(self, dt):
        p = self.jugador
        self.actualizar_jugador(dt)
        for e in self.enemigos:
            self.actualizar_enemigo(e, dt)
        for n in self.neutrales:
            self.vagar(n, dt, 0.6)
        self.actualizar_balas(dt)
        self.recoger_objetos()
        for r in self.rehenes:
            if not r.salvado and math.hypot(r.x - p.x, r.y - p.y) < 0.9:
                r.salvado = True
                self.rescatados += 1
                self.puntos += 300
                self.mensaje("¡Rehén a salvo! (%d/%d)" % (self.rescatados, self.n_rehenes), 3, (255, 230, 80))
        for m in self.msgs:
            m[1] -= dt
        self.msgs = [m for m in self.msgs if m[1] > 0]
        p.recoil = max(0, p.recoil - dt * 6)
        p.hurt = max(0, p.hurt - dt * 2)
        for e in self.enemigos:
            e.hurt = max(0, e.hurt - dt)

        if p.health <= 0:
            self.estado = "gameover"
            self.capturar_raton(False)
        elif self.inocentes >= 3 and self.estado == "play":
            self.fallar("Mataste a demasiados inocentes")
        elif self.rescatados >= self.n_rehenes and self.estado == "play":
            self.puntos += 500 * self.nivel
            self.estado = "victoria" if self.nivel >= MAX_LEVEL else "nivel_ok"
            self.capturar_raton(False)

    def fallar(self, motivo):
        self.motivo = motivo
        self.estado = "fallida"
        self.capturar_raton(False)

    def actualizar_jugador(self, dt):
        p = self.jugador
        k = pygame.key.get_pressed()
        rel = pygame.mouse.get_rel()
        p.angle += rel[0] * MOUSE_SENS
        if k[pygame.K_LEFT]:
            p.angle -= TURN_SPEED * dt
        if k[pygame.K_RIGHT]:
            p.angle += TURN_SPEED * dt
        dx, dy = math.cos(p.angle), math.sin(p.angle)
        mx = my = 0.0
        if k[pygame.K_w] or k[pygame.K_UP]:
            mx += dx; my += dy
        if k[pygame.K_s] or k[pygame.K_DOWN]:
            mx -= dx; my -= dy
        if k[pygame.K_d]:
            mx -= dy; my += dx
        if k[pygame.K_a]:
            mx += dy; my -= dx
        n = math.hypot(mx, my)
        if n > 0:
            p.caminando += dt
            self.mover(p, mx / n * PLAYER_SPEED * dt, my / n * PLAYER_SPEED * dt, 0.25)
        p.cooldown -= dt
        if (k[pygame.K_SPACE] or pygame.mouse.get_pressed()[0]) and p.cooldown <= 0:
            if p.ammo > 0:
                p.ammo -= 1
                p.cooldown = FIRE_DELAY
                p.recoil = 1.0
                self.balas.append(Bala(p.x + dx * 0.4, p.y + dy * 0.4, p.angle,
                                       BULLET_SPEED, "jugador", PLAYER_DAMAGE))
            else:
                p.cooldown = 0.5
                self.mensaje("¡Sin munición!", 1.5, (255, 90, 90))

    def vagar(self, e, dt, vel):
        e.wander_t -= dt
        if e.wander_t <= 0:
            e.wander_a = random.uniform(0, math.tau)
            e.wander_t = random.uniform(1, 3)
            e.quieto = random.random() < 0.3
        if not getattr(e, "quieto", False):
            ox, oy = e.x, e.y
            self.mover(e, math.cos(e.wander_a) * vel * dt, math.sin(e.wander_a) * vel * dt, 0.3)
            if abs(e.x - ox) + abs(e.y - oy) < 1e-4:
                e.wander_t = 0

    def actualizar_enemigo(self, e, dt):
        p = self.jugador
        dx, dy = p.x - e.x, p.y - e.y
        dist = math.hypot(dx, dy)
        e.cool -= dt
        ve = dist < 12 and self.linea_vision(e.x, e.y, p.x, p.y)
        if ve:
            e.alerta = 4.0
        else:
            e.alerta -= dt
        if e.alerta > 0:
            ang = math.atan2(dy, dx)
            if dist > 3.0 or not ve:
                self.mover(e, math.cos(ang) * e.speed * dt, math.sin(ang) * e.speed * dt, e.radius)
            else:   # a media distancia se mueve de lado para ser difícil de acertar
                lado = math.sin(pygame.time.get_ticks() / 700.0 + id(e) % 7)
                self.mover(e, -math.sin(ang) * lado * e.speed * 0.6 * dt,
                           math.cos(ang) * lado * e.speed * 0.6 * dt, e.radius)
            if ve and e.cool <= 0:
                e.cool = e.fire * random.uniform(0.8, 1.3)
                dispersion = max(0.02, 0.12 - 0.008 * self.nivel)
                a = ang + random.uniform(-dispersion, dispersion)
                vel = ENEMY_BULLET_SPEED * (1 + 0.05 * self.nivel)
                self.balas.append(Bala(e.x, e.y, a, vel, "enemigo", e.damage))
        else:
            self.vagar(e, dt, e.speed * 0.35)

    def dano_jugador(self, dano):
        p = self.jugador
        if p.armor > 0:
            absorbe = min(p.armor, dano * 0.6)
            p.armor -= absorbe
            dano -= absorbe
        p.health -= dano
        p.hurt = 1.0

    def actualizar_balas(self, dt):
        p = self.jugador
        for b in self.balas:
            mov = b.vel * dt
            pasos = int(mov / 0.12) + 1
            sd = mov / pasos
            for _ in range(pasos):
                b.x += b.dx * sd
                b.y += b.dy * sd
                b.recorrido += sd
                if self.grid[int(b.y)][int(b.x)]:
                    b.viva = False
                    break
                if b.dueno == "jugador":
                    if self.impacto_jugador(b):
                        break
                elif math.hypot(b.x - p.x, b.y - p.y) < 0.35:
                    self.dano_jugador(b.dano)
                    b.viva = False
                    break
            if b.recorrido > 40:
                b.viva = False
        self.balas = [b for b in self.balas if b.viva]
        # eliminar enemigos muertos y soltar botín
        vivos = []
        for e in self.enemigos:
            if e.hp > 0:
                vivos.append(e)
            else:
                self.puntos += e.score
                if random.random() < 0.3:
                    self.objetos.append(Objeto(e.x, e.y, random.choice(("ammo", "ammo", "medkit"))))
        self.enemigos = vivos
        self.neutrales = [n for n in self.neutrales if n.hp > 0]

    def impacto_jugador(self, b):
        """Comprueba si una bala del jugador toca algo. Devuelve True si se consumió."""
        for e in self.enemigos:
            if e.hp > 0 and math.hypot(b.x - e.x, b.y - e.y) < e.radius:
                e.hp -= b.dano
                e.hurt = 0.15
                e.alerta = 6.0
                b.viva = False
                return True
        for n in self.neutrales:
            if n.hp > 0 and math.hypot(b.x - n.x, b.y - n.y) < 0.35:
                n.hp = 0
                self.inocentes += 1
                self.puntos = max(0, self.puntos - 150)
                b.viva = False
                self.mensaje("¡NO! Mataste a un inocente (%d/3)" % self.inocentes, 3, (255, 80, 80))
                return True
        for r in self.rehenes:
            if not r.salvado and math.hypot(b.x - r.x, b.y - r.y) < 0.35:
                b.viva = False
                self.fallar("¡Mataste a un rehén!")
                return True
        return False

    def recoger_objetos(self):
        p = self.jugador
        resto = []
        for o in self.objetos:
            if math.hypot(o.x - p.x, o.y - p.y) < 0.6:
                if o.tipo == "ammo":
                    p.ammo += 20
                    self.mensaje("+20 munición", 2, (255, 220, 80))
                elif o.tipo == "armor":
                    p.armor = min(100, p.armor + 40)
                    self.mensaje("+40 armadura", 2, (120, 180, 255))
                else:
                    if p.health >= 100:
                        resto.append(o)
                        continue
                    p.health = min(100, p.health + 30)
                    self.mensaje("+30 salud", 2, (120, 255, 120))
            else:
                resto.append(o)
        self.objetos = resto

    # ------------------------------------------------------------ dibujo 3D
    def dibujar_mundo(self):
        surf = self.render
        p = self.jugador
        surf.blit(self.fondo, (0, 0))
        dirx, diry = math.cos(p.angle), math.sin(p.angle)
        t = math.tan(FOV / 2)
        planex, planey = -diry * t, dirx * t
        grid = self.grid
        c1, c2 = self.planeta[1], self.planeta[2]
        zb = self.zbuf
        for x in range(RENDER_W):
            cam = 2 * x / RENDER_W - 1
            rdx, rdy = dirx + planex * cam, diry + planey * cam
            mx, my = int(p.x), int(p.y)
            ddx = abs(1 / rdx) if rdx else 1e30
            ddy = abs(1 / rdy) if rdy else 1e30
            if rdx < 0:
                sx, sidex = -1, (p.x - mx) * ddx
            else:
                sx, sidex = 1, (mx + 1 - p.x) * ddx
            if rdy < 0:
                sy, sidey = -1, (p.y - my) * ddy
            else:
                sy, sidey = 1, (my + 1 - p.y) * ddy
            while True:
                if sidex < sidey:
                    sidex += ddx; mx += sx; lado = 0
                else:
                    sidey += ddy; my += sy; lado = 1
                celda = grid[my][mx]
                if celda:
                    break
            dist = (sidex - ddx) if lado == 0 else (sidey - ddy)
            dist = max(dist, 0.05)
            zb[x] = dist
            h = int(RENDER_H / dist)
            top = RENDER_H // 2 - h // 2
            base = c1 if celda == 1 else c2
            sombra = max(0.15, 1 - dist / 16) * (0.72 if lado else 1.0)
            wx = (p.y + dist * rdy) if lado == 0 else (p.x + dist * rdx)
            wx -= math.floor(wx)
            if wx < 0.04 or wx > 0.96:      # juntas entre paneles
                sombra *= 0.6
            col = (int(base[0] * sombra), int(base[1] * sombra), int(base[2] * sombra))
            pygame.draw.line(surf, col, (x, max(0, top)), (x, min(RENDER_H - 1, top + h)))
        self.dibujar_sprites(dirx, diry, planex, planey)

    def dibujar_sprites(self, dirx, diry, planex, planey):
        p = self.jugador
        lista = []
        for e in self.enemigos:
            lista.append((e.x, e.y, e.tipo + ("_hit" if e.hurt > 0 else ""), e.tipo))
        for n in self.neutrales:
            lista.append((n.x, n.y, n.tipo, n.tipo))
        for r in self.rehenes:
            if not r.salvado:
                lista.append((r.x, r.y, "rehen", "rehen"))
        for o in self.objetos:
            lista.append((o.x, o.y, o.tipo, o.tipo))
        for b in self.balas:
            k = "bala_p" if b.dueno == "jugador" else "bala_e"
            lista.append((b.x, b.y, k, k))
        lista.sort(key=lambda s: -((s[0] - p.x) ** 2 + (s[1] - p.y) ** 2))
        inv = 1.0 / (planex * diry - dirx * planey)
        for sx_, sy_, clave, info in lista:
            rx, ry = sx_ - p.x, sy_ - p.y
            tx = inv * (diry * rx - dirx * ry)
            ty = inv * (-planey * rx + planex * ry)
            if ty < 0.25:
                continue
            escala, lift = SPRITE_INFO[info]
            pant_x = int(RENDER_W / 2 * (1 + tx / ty))
            unidad = RENDER_H / ty
            sh = max(2, int(unidad * escala))
            if sh > 900:
                continue
            base_y = RENDER_H / 2 + unidad * (0.5 - lift)
            top = int(base_y - sh)
            ini = pant_x - sh // 2
            esc = pygame.transform.scale(self.sprites[clave], (sh, sh))
            for stripe in range(max(0, ini), min(RENDER_W, ini + sh)):
                if ty < self.zbuf[stripe]:
                    self.render.blit(esc, (stripe, top), pygame.Rect(stripe - ini, 0, 1, sh))

    # ------------------------------------------------------------ pantalla
    def txt(self, s, fuente, color, pos, centro=False):
        img = fuente.render(s, True, color)
        r = img.get_rect()
        if centro:
            r.center = pos
        else:
            r.topleft = pos
        sombra = fuente.render(s, True, (0, 0, 0))
        self.screen.blit(sombra, (r.x + 2, r.y + 2))
        self.screen.blit(img, r)

    def dibujar_arma(self):
        p = self.jugador
        bob = math.sin(p.caminando * 8) * 4 if p.caminando else 0
        ret = p.recoil * 18
        cx, base = SCREEN_W // 2 + 90, SCREEN_H + ret + abs(bob)
        pygame.draw.rect(self.screen, (35, 35, 40), (cx - 26, base - 150, 52, 160))
        pygame.draw.rect(self.screen, (70, 70, 80), (cx - 18, base - 190, 36, 60))
        pygame.draw.rect(self.screen, (20, 20, 25), (cx - 8, base - 215, 16, 30))
        pygame.draw.rect(self.screen, (120, 120, 130), (cx - 26, base - 150, 52, 160), 2)
        if p.recoil > 0.7:
            pygame.draw.circle(self.screen, (255, 230, 100), (cx, int(base - 220)), 22)
            pygame.draw.circle(self.screen, (255, 255, 255), (cx, int(base - 220)), 11)

    def dibujar_hud(self):
        p = self.jugador
        s = self.screen
        cx, cy = SCREEN_W // 2, SCREEN_H // 2
        pygame.draw.line(s, (255, 255, 255), (cx - 10, cy), (cx - 4, cy), 2)
        pygame.draw.line(s, (255, 255, 255), (cx + 4, cy), (cx + 10, cy), 2)
        pygame.draw.line(s, (255, 255, 255), (cx, cy - 10), (cx, cy - 4), 2)
        pygame.draw.line(s, (255, 255, 255), (cx, cy + 4), (cx, cy + 10), 2)
        if p.hurt > 0:
            v = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
            v.fill((200, 0, 0, int(110 * p.hurt)))
            s.blit(v, (0, 0))
        # barras
        panel = pygame.Surface((SCREEN_W, 70), pygame.SRCALPHA)
        panel.fill((0, 0, 0, 150))
        s.blit(panel, (0, SCREEN_H - 70))
        self.barra(20, SCREEN_H - 58, 220, 18, p.health / 100, (220, 50, 50), "SALUD %d" % max(0, p.health))
        self.barra(20, SCREEN_H - 30, 220, 18, p.armor / 100, (70, 140, 240), "ARMADURA %d" % p.armor)
        self.txt("MUNICIÓN: %d" % p.ammo, self.f_media, (255, 220, 80), (280, SCREEN_H - 50))
        self.txt("%s  -  Nivel %d/%d" % (self.planeta[0], self.nivel, MAX_LEVEL),
                 self.f_chica, (200, 220, 255), (SCREEN_W - 340, SCREEN_H - 58))
        self.txt("Rehenes: %d/%d   Inocentes: %d/3   Puntos: %d" %
                 (self.rescatados, self.n_rehenes, self.inocentes, self.puntos),
                 self.f_chica, (255, 255, 255), (SCREEN_W - 440, SCREEN_H - 32))
        for i, (texto, _, color) in enumerate(self.msgs):
            self.txt(texto, self.f_media, color, (SCREEN_W // 2, 30 + i * 28), centro=True)
        if self.minimapa:
            self.dibujar_minimapa()

    def barra(self, x, y, w, h, frac, color, texto):
        pygame.draw.rect(self.screen, (30, 30, 30), (x, y, w, h))
        pygame.draw.rect(self.screen, color, (x, y, int(w * max(0, min(1, frac))), h))
        pygame.draw.rect(self.screen, (220, 220, 220), (x, y, w, h), 1)
        self.txt(texto, self.f_chica, (255, 255, 255), (x + 6, y - 1))

    def dibujar_minimapa(self):
        c = 5
        ox, oy = SCREEN_W - MAP_SIZE * c - 10, 10
        fondo = pygame.Surface((MAP_SIZE * c, MAP_SIZE * c), pygame.SRCALPHA)
        fondo.fill((0, 0, 0, 130))
        self.screen.blit(fondo, (ox, oy))
        for y in range(MAP_SIZE):
            for x in range(MAP_SIZE):
                if self.grid[y][x]:
                    pygame.draw.rect(self.screen, (150, 150, 160), (ox + x * c, oy + y * c, c, c))
        for r in self.rehenes:
            if not r.salvado:
                pygame.draw.circle(self.screen, (255, 230, 0), (int(ox + r.x * c), int(oy + r.y * c)), 3)
        for e in self.enemigos:
            if math.hypot(e.x - self.jugador.x, e.y - self.jugador.y) < 9:
                pygame.draw.circle(self.screen, (255, 60, 60), (int(ox + e.x * c), int(oy + e.y * c)), 2)
        p = self.jugador
        pygame.draw.circle(self.screen, (80, 255, 120), (int(ox + p.x * c), int(oy + p.y * c)), 3)
        pygame.draw.line(self.screen, (80, 255, 120), (ox + p.x * c, oy + p.y * c),
                         (ox + (p.x + math.cos(p.angle) * 1.5) * c, oy + (p.y + math.sin(p.angle) * 1.5) * c))

    def oscurecer_pantalla(self, a=170):
        v = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        v.fill((0, 0, 0, a))
        self.screen.blit(v, (0, 0))

    def dibujar(self):
        s = self.screen
        if self.estado == "menu":
            s.fill((8, 10, 25))
            self.txt("SOLDADO ESTELAR", self.f_grande, (120, 220, 255), (SCREEN_W // 2, 110), True)
            lineas = [
                "Explora mundos alienígenas y rescata a los rehenes.",
                "Elimina a los extraterrestres hostiles... pero NO dispares a",
                "los colonos ni a las criaturas inocentes (3 y fallas la misión).",
                "Cuidado con los rehenes: si los matas, pierdes la misión.",
                "",
                "W/A/S/D mover   Ratón girar   Clic o ESPACIO disparar",
                "M minimapa   ESC pausa",
                "Las balas viajan a velocidad real: apunta con anticipación.",
            ]
            for i, l in enumerate(lineas):
                self.txt(l, self.f_chica, (220, 220, 230), (SCREEN_W // 2, 200 + i * 28), True)
            self.txt("Pulsa ENTER para comenzar", self.f_media, (255, 230, 80), (SCREEN_W // 2, 470), True)
            return
        self.dibujar_mundo()
        pygame.transform.scale(self.render, (SCREEN_W, SCREEN_H), s)
        self.dibujar_arma()
        self.dibujar_hud()
        c = (SCREEN_W // 2, SCREEN_H // 2)
        if self.estado == "pausa":
            self.oscurecer_pantalla()
            self.txt("PAUSA", self.f_grande, (255, 255, 255), (c[0], c[1] - 30), True)
            self.txt("ESC continuar  -  Q salir", self.f_media, (220, 220, 220), (c[0], c[1] + 30), True)
        elif self.estado == "nivel_ok":
            self.oscurecer_pantalla()
            self.txt("¡MISIÓN COMPLETADA!", self.f_grande, (120, 255, 140), (c[0], c[1] - 50), True)
            self.txt("Puntos: %d" % self.puntos, self.f_media, (255, 255, 255), (c[0], c[1] + 10), True)
            self.txt("ENTER: subir al nivel %d (más difícil)" % (self.nivel + 1), self.f_media,
                     (255, 230, 80), (c[0], c[1] + 60), True)
        elif self.estado == "fallida":
            self.oscurecer_pantalla()
            self.txt("MISIÓN FALLIDA", self.f_grande, (255, 90, 90), (c[0], c[1] - 50), True)
            self.txt(self.motivo, self.f_media, (255, 255, 255), (c[0], c[1] + 10), True)
            self.txt("ENTER: reintentar el nivel %d" % self.nivel, self.f_media, (255, 230, 80), (c[0], c[1] + 60), True)
        elif self.estado == "gameover":
            self.oscurecer_pantalla()
            self.txt("HAS CAÍDO EN COMBATE", self.f_grande, (255, 90, 90), (c[0], c[1] - 50), True)
            self.txt("Nivel alcanzado: %d   Puntos: %d" % (self.nivel, self.puntos), self.f_media,
                     (255, 255, 255), (c[0], c[1] + 10), True)
            self.txt("ENTER: volver al menú", self.f_media, (255, 230, 80), (c[0], c[1] + 60), True)
        elif self.estado == "victoria":
            self.oscurecer_pantalla()
            self.txt("¡GALAXIA LIBERADA!", self.f_grande, (255, 230, 80), (c[0], c[1] - 50), True)
            self.txt("Completaste los %d mundos. Puntos: %d" % (MAX_LEVEL, self.puntos), self.f_media,
                     (255, 255, 255), (c[0], c[1] + 10), True)
            self.txt("ENTER: volver al menú", self.f_media, (255, 230, 80), (c[0], c[1] + 60), True)

    # ------------------------------------------------------------ bucle
    def eventos(self):
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if ev.type != pygame.KEYDOWN:
                continue
            k, st = ev.key, self.estado
            if st == "menu":
                if k == pygame.K_RETURN:
                    self.nuevo_juego()
                elif k == pygame.K_ESCAPE:
                    pygame.quit(); sys.exit()
            elif st == "play":
                if k == pygame.K_ESCAPE:
                    self.estado = "pausa"; self.capturar_raton(False)
                elif k == pygame.K_m:
                    self.minimapa = not self.minimapa
            elif st == "pausa":
                if k == pygame.K_ESCAPE:
                    self.estado = "play"; self.capturar_raton(True)
                elif k == pygame.K_q:
                    pygame.quit(); sys.exit()
            elif st == "nivel_ok" and k == pygame.K_RETURN:
                self.iniciar_nivel(self.nivel + 1)
            elif st == "fallida" and k == pygame.K_RETURN:
                self.iniciar_nivel(self.nivel)
            elif st in ("gameover", "victoria") and k == pygame.K_RETURN:
                self.estado = "menu"

    def run(self):
        while True:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
            self.eventos()
            if self.estado == "play":
                self.update(dt)
            self.dibujar()
            pygame.display.flip()


if __name__ == "__main__":
    Juego().run()
