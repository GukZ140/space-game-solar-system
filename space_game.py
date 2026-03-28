import pygame
import random
import math
import sys

pygame.init()
try:
    pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
    AUDIO_OK = True
except:
    AUDIO_OK = False

W, H = 900, 600
screen = pygame.display.set_mode((W, H))
pygame.display.set_caption("⭐ Guardianes del Sistema Solar ⭐")
clock = pygame.time.Clock()

# ── Colores ──────────────────────────────────────────────
BLACK   = (0,   0,   0)
WHITE   = (255, 255, 255)
GRAY    = (180, 180, 190)
LGRAY   = (220, 220, 230)
PURPLE  = (80,  0,  120)
LPURPLE = (120, 30, 180)
DPURPLE = (40,  0,   70)
CYAN    = (0,  220, 255)
YELLOW  = (255, 230,  50)
ORANGE  = (255, 140,  30)
RED     = (255,  50,  50)
GREEN   = (50,  220,  80)
PINK    = (255, 100, 200)
BLUE    = (50,  80,  255)
GOLD    = (255, 200,   0)

# ── Fuentes ───────────────────────────────────────────────
font_big   = pygame.font.SysFont("Arial", 56, bold=True)
font_med   = pygame.font.SysFont("Arial", 32, bold=True)
font_small = pygame.font.SysFont("Arial", 22, bold=True)
font_tiny  = pygame.font.SysFont("Arial", 16)

# ── Generador de sonidos simples ──────────────────────────
class FakeSnd:
    def play(self): pass

def make_sound(freq, dur, vol=0.3):
    if not AUDIO_OK:
        return FakeSnd()
    try:
        import array as arr
        sr = 22050
        n  = int(sr * dur)
        raw = arr.array('h', [0]*n)
        for i in range(n):
            t = i / sr
            v = 1.0 if math.sin(2*math.pi*freq*t) > 0 else -1.0
            fade = min(1.0, min(i+1, n-i) / (sr*0.02))
            raw[i] = max(-32768, min(32767, int(v * vol * fade * 32767)))
        return pygame.mixer.Sound(buffer=bytes(raw))
    except:
        return FakeSnd()

SND_SHOOT = make_sound(880,  0.07)
SND_HIT   = make_sound(220,  0.12)
SND_EXP   = make_sound(110,  0.25)
SND_BOSS  = make_sound(55,   0.35, 0.4)
SND_WIN   = make_sound(660,  0.15)

# ── Estrellas de fondo ────────────────────────────────────
class Star:
    def __init__(self):
        self.reset(random.randint(0, W))
    def reset(self, x=W):
        self.x = x
        self.y = random.randint(0, H)
        self.s = random.uniform(0.5, 2.5)
        self.sp = random.uniform(0.5, 2.0)
        self.c = random.choice([WHITE, LPURPLE, CYAN, (200,180,255)])
    def update(self):
        self.x -= self.sp
        if self.x < 0:
            self.reset()
    def draw(self, surf):
        r = max(1, int(self.s))
        pygame.draw.circle(surf, self.c, (int(self.x), int(self.y)), r)

stars = [Star() for _ in range(160)]

# ── Partículas de explosión ───────────────────────────────
particles = []
def spawn_explosion(x, y, color=ORANGE, n=18):
    for _ in range(n):
        a = random.uniform(0, math.tau)
        sp = random.uniform(1, 5)
        particles.append([x, y, math.cos(a)*sp, math.sin(a)*sp,
                          random.randint(8,20), color])

def update_particles(surf):
    dead = []
    for p in particles:
        p[0] += p[2]; p[1] += p[3]
        p[4] -= 1
        if p[4] <= 0:
            dead.append(p)
        else:
            alpha = p[4] / 20
            c = tuple(int(ch*alpha) for ch in p[5])
            pygame.draw.circle(surf, c, (int(p[0]), int(p[1])), max(1, p[4]//4))
    for d in dead:
        particles.remove(d)

# ── Nave del jugador ──────────────────────────────────────
class Player:
    def __init__(self):
        self.x = 100
        self.y = H // 2
        self.w = 52
        self.h = 28
        self.speed = 5
        self.hp = 5
        self.max_hp = 5
        self.bullets = []
        self.shoot_cd = 0
        self.inv = 0          # invincibility frames
        self.score = 0

    def draw(self, surf):
        x, y = int(self.x), int(self.y)
        # Parpadeo de invencibilidad
        if self.inv > 0 and self.inv % 6 < 3:
            return
        # Cuerpo principal gris
        body = [
            (x-26, y+10), (x+26, y),
            (x+26, y), (x-26, y-10),
        ]
        pygame.draw.polygon(surf, GRAY, [
            (x-26, y+10), (x+26, y+5),
            (x+26, y-5), (x-26, y-10)
        ])
        # Cabina blanca
        pygame.draw.ellipse(surf, LGRAY, (x-8, y-7, 22, 14))
        pygame.draw.ellipse(surf, CYAN,  (x-4, y-5, 14, 10))
        # Ala superior
        pygame.draw.polygon(surf, GRAY, [
            (x-20, y-10), (x+10, y-10),
            (x+5,  y-20), (x-24, y-18)
        ])
        # Ala inferior
        pygame.draw.polygon(surf, GRAY, [
            (x-20, y+10), (x+10, y+10),
            (x+5,  y+20), (x-24, y+18)
        ])
        # Motor
        pygame.draw.rect(surf, LGRAY, (x-28, y-5, 8, 10))
        # Llama del motor
        fl = random.randint(10, 22)
        flame_col = random.choice([ORANGE, YELLOW, RED])
        pygame.draw.polygon(surf, flame_col, [
            (x-28, y-4), (x-28-fl, y), (x-28, y+4)
        ])

    def shoot(self):
        if self.shoot_cd <= 0:
            self.bullets.append(Bullet(self.x+26, self.y, 12, CYAN, 1))
            SND_SHOOT.play()
            self.shoot_cd = 12

    def update(self, keys):
        if keys[pygame.K_UP]:    self.y -= self.speed
        if keys[pygame.K_DOWN]:  self.y += self.speed
        if keys[pygame.K_LEFT]:  self.x -= self.speed
        if keys[pygame.K_RIGHT]: self.x += self.speed
        if keys[pygame.K_SPACE] or keys[pygame.K_z]:
            self.shoot()
        self.x = max(30, min(W-100, self.x))
        self.y = max(20,  min(H-20,  self.y))
        self.shoot_cd -= 1
        if self.inv > 0: self.inv -= 1
        # Actualizar balas
        for b in self.bullets[:]:
            b.update()
            if b.x > W+20:
                self.bullets.remove(b)

    def hit(self):
        if self.inv > 0: return
        self.hp -= 1
        self.inv = 60
        spawn_explosion(self.x, self.y, RED, 10)
        SND_HIT.play()

    def rect(self):
        return pygame.Rect(self.x-20, self.y-10, 40, 20)

# ── Bala ─────────────────────────────────────────────────
class Bullet:
    def __init__(self, x, y, sp, color, owner):
        self.x = x; self.y = y
        self.sp = sp; self.color = color
        self.owner = owner   # 1=player, -1=enemy

    def update(self):
        self.x += self.sp

    def draw(self, surf):
        l = 10 if self.owner == 1 else 8
        pygame.draw.rect(surf, self.color,
                         (int(self.x)-l//2, int(self.y)-3, l, 6))
        pygame.draw.rect(surf, WHITE,
                         (int(self.x)-l//2+1, int(self.y)-1, l-4, 2))

    def rect(self):
        return pygame.Rect(self.x-5, self.y-3, 10, 6)

# ── Enemigo básico ────────────────────────────────────────
ENEMY_CONFIGS = {
    1: {"color": (200,100,50),   "hp":1, "score":10,  "speed":2.0, "name":"Mercuriano"},
    2: {"color": (220,170,30),   "hp":2, "score":15,  "speed":1.8, "name":"Venusiano"},
    3: {"color": (80, 150,255),  "hp":2, "score":20,  "speed":2.2, "name":"Terrícola rebelde"},
    4: {"color": (200,60,30),    "hp":3, "score":25,  "speed":1.6, "name":"Marciano"},
    5: {"color": (200,140,80),   "hp":4, "score":30,  "speed":1.4, "name":"Jupiteriano"},
}

class Enemy:
    def __init__(self, level):
        cfg = ENEMY_CONFIGS.get(level, ENEMY_CONFIGS[1])
        self.x = W + random.randint(0, 100)
        self.y = random.randint(40, H-40)
        self.hp = cfg["hp"]
        self.max_hp = cfg["hp"]
        self.color = cfg["color"]
        self.score = cfg["score"]
        self.speed = cfg["speed"] + random.uniform(-0.3, 0.3)
        self.w = 34; self.h = 24
        self.bullets = []
        self.shoot_cd = random.randint(60, 180)
        self.wave_off = random.uniform(0, math.tau)
        self.t = 0

    def update(self):
        self.t += 0.04
        self.x -= self.speed
        self.y += math.sin(self.t + self.wave_off) * 1.2
        self.y = max(30, min(H-30, self.y))
        self.shoot_cd -= 1
        if self.shoot_cd <= 0:
            self.bullets.append(Bullet(self.x-16, self.y, -6, RED, -1))
            self.shoot_cd = random.randint(80, 160)
        for b in self.bullets[:]:
            b.update()
            if b.x < -20:
                self.bullets.remove(b)

    def draw(self, surf):
        x, y = int(self.x), int(self.y)
        # Cuerpo
        pygame.draw.polygon(surf, self.color, [
            (x+16, y), (x-16, y-10), (x-16, y+10)
        ])
        pygame.draw.polygon(surf, self.color, [
            (x-16, y-10), (x-4, y-20), (x+4, y-4)
        ])
        pygame.draw.polygon(surf, self.color, [
            (x-16, y+10), (x-4, y+20), (x+4, y+4)
        ])
        # Ojo
        pygame.draw.circle(surf, RED, (x+2, y), 5)
        pygame.draw.circle(surf, YELLOW, (x+2, y), 2)
        # HP bar
        bw = 30
        pygame.draw.rect(surf, (60,0,0), (x-bw//2, y-28, bw, 5))
        pygame.draw.rect(surf, RED, (x-bw//2, y-28,
                         int(bw*self.hp/self.max_hp), 5))

    def hit(self):
        self.hp -= 1
        spawn_explosion(self.x, self.y, self.color, 6)
        SND_HIT.play()
        return self.hp <= 0

    def rect(self):
        return pygame.Rect(self.x-14, self.y-10, 28, 20)

# ── Jefes finales ─────────────────────────────────────────
BOSS_DATA = {
    1: {"name":"REY MERCURIO",  "hp":30,  "color":(210,120,60),  "size":70,  "score":500},
    2: {"name":"REINA VENUS",   "hp":45,  "color":(230,190,40),  "size":80,  "score":700},
    3: {"name":"GUARDIÁN TIERRA","hp":60, "color":(50,180,255),  "size":85,  "score":900},
    4: {"name":"LORD MARTE",    "hp":80,  "color":(210,70,40),   "size":90,  "score":1100},
    5: {"name":"JÚPITER OSCURO","hp":120, "color":(200,150,90),  "size":110, "score":2000},
}

class Boss:
    def __init__(self, level):
        d = BOSS_DATA[level]
        self.level = level
        self.name = d["name"]
        self.x = W + 60
        self.y = H // 2
        self.hp = d["hp"]
        self.max_hp = d["hp"]
        self.color = d["color"]
        self.size = d["size"]
        self.score = d["score"]
        self.bullets = []
        self.shoot_cd = 40
        self.t = 0
        self.phase = 0
        self.entering = True
        self.dead = False

    def update(self):
        self.t += 0.03
        if self.entering:
            self.x -= 3
            if self.x <= W - 130:
                self.entering = False
        else:
            self.x = W - 130 + math.sin(self.t*0.7)*20
            self.y = H//2 + math.sin(self.t)*80
        self.y = max(self.size, min(H-self.size, self.y))

        # Disparos
        self.shoot_cd -= 1
        if not self.entering and self.shoot_cd <= 0:
            anger = 1 + (1 - self.hp/self.max_hp)  # más enojado cuando tiene menos HP
            # Disparo en abanico
            for ang in [-20, -10, 0, 10, 20]:
                rad = math.radians(180 + ang)
                sp = 5 * anger
                b = Bullet(self.x - self.size//2, self.y, -sp, PINK, -1)
                b.vy = math.tan(math.radians(ang)) * sp
                self.bullets.append(b)
            self.shoot_cd = max(20, int(50 / anger))
            SND_BOSS.play()

        for b in self.bullets[:]:
            b.x += b.sp
            if hasattr(b, 'vy'): b.y += b.vy
            if b.x < -20 or b.y < -20 or b.y > H+20:
                self.bullets.remove(b)

    def draw(self, surf):
        x, y = int(self.x), int(self.y)
        s = self.size
        # Cuerpo principal
        pygame.draw.circle(surf, self.color, (x, y), s)
        pygame.draw.circle(surf, tuple(min(255, c+60) for c in self.color), (x, y), s-15)
        # Ojos
        pygame.draw.circle(surf, RED, (x+s//3, y-s//4), s//7)
        pygame.draw.circle(surf, YELLOW, (x+s//3, y-s//4), s//14)
        # Boca
        for i in range(6):
            tx = x + s//3 - 5 + i*4
            pygame.draw.rect(surf, RED, (tx, y+s//4, 3, 8))
        # Anillos si level 5
        if self.level == 5:
            pygame.draw.ellipse(surf, GOLD, (x-s-20, y-15, (s+20)*2, 30), 4)
        # HP bar
        bw = s*2
        pygame.draw.rect(surf, (60,0,0), (x-bw//2, y-s-20, bw, 12))
        pygame.draw.rect(surf, RED,
                         (x-bw//2, y-s-20, int(bw*self.hp/self.max_hp), 12))
        # Nombre
        t = font_small.render(self.name, True, YELLOW)
        surf.blit(t, (x - t.get_width()//2, y - s - 38))

    def hit(self):
        self.hp -= 1
        spawn_explosion(self.x + random.randint(-30,30),
                        self.y + random.randint(-30,30), self.color, 8)
        SND_HIT.play()
        return self.hp <= 0

    def rect(self):
        s = self.size - 10
        return pygame.Rect(self.x-s, self.y-s, s*2, s*2)

# ── Fondo de planeta ──────────────────────────────────────
PLANET_DATA = {
    1: {"name":"MERCURIO",  "color":(180,130,90),  "ring":False},
    2: {"name":"VENUS",     "color":(220,180,50),  "ring":False},
    3: {"name":"TIERRA",    "color":(50,100,220),  "ring":False},
    4: {"name":"MARTE",     "color":(200,70,40),   "ring":False},
    5: {"name":"JÚPITER",   "color":(200,160,100), "ring":True},
}

def draw_background(surf, level, scroll):
    surf.fill(DPURPLE)
    # Nebulosa
    for i in range(3):
        nx = (200 + i*300 - scroll*0.1) % (W+200) - 100
        ny = 100 + i*150
        c = (50+i*10, 0, 80+i*20)
        pygame.draw.ellipse(surf, c, (int(nx)-80, ny-40, 200, 120))
    # Estrellas
    for st in stars:
        st.update()
        st.draw(surf)
    # Planeta decorativo
    pd = PLANET_DATA.get(level, PLANET_DATA[1])
    px = W - 100
    py = 120
    pr = 60
    pygame.draw.circle(surf, pd["color"], (px, py), pr)
    pygame.draw.circle(surf, tuple(min(255,c+40) for c in pd["color"]), (px-10, py-15), pr//2)
    if pd["ring"]:
        pygame.draw.ellipse(surf, GOLD, (px-pr-20, py-10, (pr+20)*2, 22), 3)
    # Nombre del nivel
    lt = font_small.render(f"NIVEL {level}  —  {pd['name']}", True, LPURPLE)
    surf.blit(lt, (10, 10))

# ── HUD ───────────────────────────────────────────────────
def draw_hud(surf, player, level, enemies_left, boss_mode):
    # Vidas
    for i in range(player.max_hp):
        col = RED if i < player.hp else (60,20,20)
        pygame.draw.polygon(surf, col, [
            (20+i*28, 26), (28+i*28, 14), (36+i*28, 26),
            (28+i*28, 36)
        ])
    # Puntos
    st = font_small.render(f"PUNTOS: {player.score}", True, YELLOW)
    surf.blit(st, (W-st.get_width()-10, 10))
    # Enemigos
    if not boss_mode:
        et = font_tiny.render(f"Enemigos: {enemies_left}", True, GRAY)
        surf.blit(et, (W//2 - et.get_width()//2, 10))

# ── Pantalla título ───────────────────────────────────────
def title_screen():
    angle = 0
    while True:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT: pygame.quit(); sys.exit()
            if ev.type == pygame.KEYDOWN:
                if ev.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_z):
                    return

        screen.fill(DPURPLE)
        for st in stars:
            st.update(); st.draw(screen)

        # Título animado
        angle += 0.04
        sc = 1 + 0.05*math.sin(angle)
        title = font_big.render("GUARDIANES DEL", True, YELLOW)
        title2 = font_big.render("SISTEMA SOLAR", True, CYAN)
        screen.blit(title,  (W//2 - title.get_width()//2,  120))
        screen.blit(title2, (W//2 - title2.get_width()//2, 185))

        sub = font_med.render("5 NIVELES · 5 JEFES FINALES", True, LPURPLE)
        screen.blit(sub, (W//2 - sub.get_width()//2, 280))

        # Nave decorativa
        px = W//2 + int(math.sin(angle)*120)
        py = 370
        pygame.draw.polygon(screen, GRAY, [
            (px-30, py+12), (px+32, py),
            (px+32, py), (px-30, py-12)
        ])
        pygame.draw.ellipse(screen, CYAN, (px-6, py-6, 18, 12))

        blink = font_med.render("PRESIONA ESPACIO PARA JUGAR", True,
                                YELLOW if int(pygame.time.get_ticks()/500)%2 else ORANGE)
        screen.blit(blink, (W//2 - blink.get_width()//2, 460))

        ctrl = font_tiny.render("FLECHAS = MOVER    ESPACIO = DISPARAR", True, GRAY)
        screen.blit(ctrl, (W//2 - ctrl.get_width()//2, 520))

        pygame.display.flip()
        clock.tick(60)

# ── Pantalla de nivel completado ──────────────────────────
def level_clear_screen(level, score):
    for frame in range(180):
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT: pygame.quit(); sys.exit()
            if ev.type == pygame.KEYDOWN: return

        screen.fill(DPURPLE)
        for st in stars:
            st.update(); st.draw(screen)
        update_particles(screen)

        if frame % 8 == 0:
            spawn_explosion(random.randint(100, W-100),
                           random.randint(50, H-50),
                           random.choice([CYAN, YELLOW, GREEN, PINK]), 12)

        t1 = font_big.render(f"¡NIVEL {level} SUPERADO!", True, YELLOW)
        t2 = font_med.render(f"Puntuación: {score}", True, CYAN)
        t3 = font_small.render("Pulsa cualquier tecla para continuar...", True, GRAY)
        screen.blit(t1, (W//2 - t1.get_width()//2, 200))
        screen.blit(t2, (W//2 - t2.get_width()//2, 290))
        screen.blit(t3, (W//2 - t3.get_width()//2, 370))
        pygame.display.flip()
        clock.tick(60)

# ── Pantalla de victoria final ────────────────────────────
def win_screen(score):
    t = 0
    while True:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT: pygame.quit(); sys.exit()
            if ev.type == pygame.KEYDOWN: return

        t += 0.04
        screen.fill(DPURPLE)
        for st in stars:
            st.update(); st.draw(screen)
        update_particles(screen)

        if random.random() < 0.3:
            spawn_explosion(random.randint(0, W), random.randint(0, H),
                           random.choice([CYAN,YELLOW,GREEN,PINK,GOLD]), 8)

        c1 = font_big.render("¡GANASTE!", True,
                              (int(127+127*math.sin(t)),
                               int(127+127*math.sin(t+2)),
                               255))
        c2 = font_med.render("¡El Sistema Solar está a salvo!", True, YELLOW)
        c3 = font_med.render(f"Puntuación final: {score}", True, CYAN)
        c4 = font_small.render("Pulsa cualquier tecla para salir", True, GRAY)
        screen.blit(c1, (W//2 - c1.get_width()//2, 160))
        screen.blit(c2, (W//2 - c2.get_width()//2, 250))
        screen.blit(c3, (W//2 - c3.get_width()//2, 310))
        screen.blit(c4, (W//2 - c4.get_width()//2, 420))
        pygame.display.flip()
        clock.tick(60)

# ── Pantalla de Game Over ─────────────────────────────────
def gameover_screen(score):
    for frame in range(240):
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT: pygame.quit(); sys.exit()
            if ev.type == pygame.KEYDOWN: return

        screen.fill((20, 0, 0))
        for st in stars:
            st.update(); st.draw(screen)

        t1 = font_big.render("GAME OVER", True, RED)
        t2 = font_med.render(f"Puntuación: {score}", True, YELLOW)
        t3 = font_small.render("Pulsa cualquier tecla para volver al inicio", True, GRAY)
        screen.blit(t1, (W//2 - t1.get_width()//2, 200))
        screen.blit(t2, (W//2 - t2.get_width()//2, 290))
        screen.blit(t3, (W//2 - t3.get_width()//2, 370))
        pygame.display.flip()
        clock.tick(60)

# ── Juego principal (un nivel) ────────────────────────────
def play_level(level, player):
    enemies = []
    boss = None
    boss_mode = False
    boss_defeated = False
    scroll = 0
    spawn_cd = 0
    enemies_to_spawn = 8 + level * 4
    total_enemies = enemies_to_spawn
    spawned = 0
    # Mensaje de jefe
    boss_msg_t = 0

    while True:
        dt = clock.tick(60)
        keys = pygame.key.get_pressed()

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT: pygame.quit(); sys.exit()
            if ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_ESCAPE: pygame.quit(); sys.exit()

        scroll += 2

        # Actualizar jugador
        player.update(keys)

        # Spawn de enemigos
        if not boss_mode and spawned < total_enemies:
            spawn_cd -= 1
            if spawn_cd <= 0:
                enemies.append(Enemy(level))
                spawned += 1
                spawn_cd = max(30, 80 - level*8)

        # Activar jefe
        if not boss_mode and spawned >= total_enemies and len(enemies) == 0:
            boss_mode = True
            boss = Boss(level)
            boss_msg_t = 120
            SND_BOSS.play()

        # Actualizar enemigos
        for e in enemies[:]:
            e.update()
            if e.x < -60:
                enemies.remove(e)
                continue
            # Colisión bala jugador → enemigo
            for b in player.bullets[:]:
                if b.rect().colliderect(e.rect()):
                    player.bullets.remove(b)
                    if e.hit():
                        player.score += e.score
                        spawn_explosion(e.x, e.y, e.color, 20)
                        SND_EXP.play()
                        enemies.remove(e)
                    break
            # Colisión bala enemigo → jugador
            for b in e.bullets[:]:
                if b.rect().colliderect(player.rect()):
                    e.bullets.remove(b)
                    player.hit()
            # Colisión directa
            if e.rect().colliderect(player.rect()):
                player.hit()

        # Actualizar jefe
        if boss_mode and boss and not boss_defeated:
            boss.update()
            # Colisión bala jugador → jefe
            for b in player.bullets[:]:
                if b.rect().colliderect(boss.rect()):
                    player.bullets.remove(b)
                    if boss.hit():
                        player.score += boss.score
                        spawn_explosion(boss.x, boss.y, boss.color, 40)
                        SND_EXP.play()
                        boss_defeated = True
                        SND_WIN.play()
            # Colisión balas jefe → jugador
            for b in boss.bullets[:]:
                if b.rect().colliderect(player.rect()):
                    boss.bullets.remove(b)
                    player.hit()
            # Colisión directa
            if not boss.entering and boss.rect().colliderect(player.rect()):
                player.hit()

        # Muerte del jugador
        if player.hp <= 0:
            spawn_explosion(player.x, player.y, RED, 30)
            SND_EXP.play()
            return "dead"

        # Nivel superado
        if boss_defeated:
            # Esperar animación
            for _ in range(90):
                screen.fill(DPURPLE)
                draw_background(screen, level, scroll)
                update_particles(screen)
                boss.draw(screen)
                player.draw(screen)
                draw_hud(screen, player, level, 0, True)
                win_t = font_med.render("¡JEFE DERROTADO!", True, YELLOW)
                screen.blit(win_t, (W//2-win_t.get_width()//2, H//2-30))
                pygame.display.flip()
                clock.tick(60)
            return "win"

        # ── Dibujar ──────────────────────────────────────
        draw_background(screen, level, scroll)
        update_particles(screen)

        for e in enemies:
            e.draw(screen)
            for b in e.bullets:
                b.draw(screen)

        if boss_mode and boss and not boss_defeated:
            boss.draw(screen)
            for b in boss.bullets:
                b.draw(screen)

        for b in player.bullets:
            b.draw(screen)
        player.draw(screen)

        enemies_left = (total_enemies - spawned) + len(enemies)
        draw_hud(screen, player, level, enemies_left, boss_mode)

        # Anuncio del jefe
        if boss_msg_t > 0:
            alpha = min(255, boss_msg_t*3)
            bt = font_big.render(f"¡¡ {boss.name} !!", True, RED)
            screen.blit(bt, (W//2 - bt.get_width()//2, H//2 - 40))
            boss_msg_t -= 1

        pygame.display.flip()

# ── Bucle principal ───────────────────────────────────────
def main():
    while True:
        title_screen()
        player = Player()
        for level in range(1, 6):
            result = play_level(level, player)
            if result == "dead":
                gameover_screen(player.score)
                break
            else:
                # Curar un punto entre niveles
                player.hp = min(player.max_hp, player.hp + 1)
                level_clear_screen(level, player.score)
        else:
            win_screen(player.score)

if __name__ == "__main__":
    main()
