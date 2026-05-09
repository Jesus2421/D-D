# gui/pantalla_combate.py
# Pantalla de combate — vista en primera persona, barras animadas, log de tiradas
import pygame
import math
from typing import Callable, Optional, List, Tuple
from gui.constantes import C, G, Fuente, ANCHO, ALTO
from gui.widgets import Boton, dibujar_texto, dibujar_rect_redondeado
from gui.asset_loader import obtener_loader
from mecanicas.personaje import Personaje, guardar_personaje, signo
from mecanicas.enemigo import Enemigo, generar_enemigo_por_nivel
from mecanicas.dados import modificador, Dado
from mecanicas.progresion import SistemaProgresion, xp_para_siguiente


# ─── Layout ───────────────────────────────────────────────────────────────────
#
#  ┌─────────────────────────────────────────────────────────────┐
#  │  BARRA ENEMIGO  — nombre, PV animada, CA, rasgos            │
#  ├─────────────────────────────────────────────────────────────┤
#  │                                                             │
#  │          SILUETA DEL ENEMIGO (centro)                       │
#  │          con efecto de daño / flash al recibir golpe        │
#  │                                                             │
#  ├──────────────────────────┬──────────────────────────────────┤
#  │  LOG de tiradas          │  ACCIONES del jugador            │
#  │  (últimas 8 líneas)      │  [Atacar] [Defender] [Poción]    │
#  ├──────────────────────────┴──────────────────────────────────┤
#  │  BARRA PERSONAJE — nombre, PV animada, estado               │
#  └─────────────────────────────────────────────────────────────┘

ZONA_ENEMIGO_ALTO  = 90
ZONA_ARENA_ALTO    = 300
ZONA_LOG_ALTO      = 180
ZONA_ACCIONES_ANCHO = 360
ZONA_PJ_ALTO       = 80

# Paleta especial de combate
COLOR_CRITICO    = (255, 215,   0)   # Dorado brillante
COLOR_FALLO_CRIT = (180,  30,  30)   # Rojo oscuro
COLOR_IMPACTO    = (220, 120,  40)   # Naranja
COLOR_FALLO      = (100, 100, 100)   # Gris
COLOR_CURACION   = ( 60, 200,  80)   # Verde


# ─── Entrada del log de combate ───────────────────────────────────────────────

class EntradaLog:
    def __init__(self, texto: str, color: tuple, alpha: int = 255):
        self.texto = texto
        self.color = color
        self.alpha = alpha   # Se va desvaneciendo con el tiempo


# ─── Animación de daño ────────────────────────────────────────────────────────

class AnimacionDaño:
    """Número de daño flotante que sube y se desvanece."""
    def __init__(self, texto: str, x: int, y: int, color: tuple):
        self.texto   = texto
        self.x       = float(x)
        self.y       = float(y)
        self.color   = color
        self.alpha   = 255
        self.vel_y   = -60.0   # px/s hacia arriba
        self.vida    = 1.4     # segundos de vida

    def actualizar(self, dt: float) -> bool:
        """Devuelve False cuando hay que eliminar la animación."""
        self.y     += self.vel_y * dt
        self.vel_y *= 0.92
        self.alpha  = max(0, int(self.alpha - dt * 200))
        self.vida  -= dt
        return self.vida > 0

    def dibujar(self, surface: pygame.Surface, fuente: pygame.font.Font):
        if self.alpha <= 0:
            return
        surf = fuente.render(self.texto, True, self.color)
        surf.set_alpha(self.alpha)
        rect = surf.get_rect(centerx=int(self.x), centery=int(self.y))
        surface.blit(surf, rect)


# ─── Silueta del enemigo ──────────────────────────────────────────────────────

SILUETAS: dict = {
    "Goblin": [
        # (forma, color, rect_relativo_al_centro)
        ("elipse", (80, 120, 60),   (-10, -80, 50, 40)),   # cabeza
        ("rect",   (60, 100, 50),   (-20, -45, 70, 60)),   # torso
        ("rect",   (60, 100, 50),   (-30, 12,  25, 55)),   # pierna izq
        ("rect",   (60, 100, 50),   ( 5,  12,  25, 55)),   # pierna der
        ("rect",   (50,  80, 40),   (-50, -40, 20, 45)),   # brazo izq
        ("rect",   (50,  80, 40),   ( 30, -40, 20, 45)),   # brazo der
    ],
    "Orco": [
        ("elipse", (80, 130, 70),   (-15, -95, 60, 55)),
        ("rect",   (65, 110, 60),   (-30, -45, 85, 75)),
        ("rect",   (65, 110, 60),   (-35,  28, 30, 70)),
        ("rect",   (65, 110, 60),   ( 5,   28, 30, 70)),
        ("rect",   (55,  90, 50),   (-65, -42, 25, 60)),
        ("rect",   (55,  90, 50),   ( 40, -42, 25, 60)),
    ],
    "Troll": [
        ("elipse", (60, 100, 50),   (-20,-115, 75, 70)),
        ("rect",   (50,  90, 40),   (-45, -50,110, 95)),
        ("rect",   (50,  90, 40),   (-50,  40, 38, 90)),
        ("rect",   (50,  90, 40),   ( 12,  40, 38, 90)),
        ("rect",   (40,  75, 30),   (-90, -48, 30, 80)),
        ("rect",   (40,  75, 30),   ( 60, -48, 30, 80)),
    ],
    "Esqueleto": [
        ("elipse", (210, 200, 180), (-12, -90, 44, 38)),
        ("rect",   (190, 180, 160), (-15, -55, 50, 55)),
        ("rect",   (190, 180, 160), (-20,  -2, 18, 60)),
        ("rect",   (190, 180, 160), (  4,  -2, 18, 60)),
        ("rect",   (170, 160, 140), (-38, -50, 14, 50)),
        ("rect",   (170, 160, 140), ( 26, -50, 14, 50)),
    ],
    "Zombi": [
        ("elipse", (90, 120, 80),   (-12, -88, 54, 46)),
        ("rect",   (75, 105, 65),   (-25, -45, 72, 68)),
        ("rect",   (75, 105, 65),   (-28,  20, 26, 65)),
        ("rect",   (75, 105, 65),   (  2,  20, 26, 65)),
        ("rect",   (65,  90, 55),   (-56, -42, 22, 55)),
        ("rect",   (65,  90, 55),   ( 34, -42, 22, 55)),
    ],
}

SILUETA_DEFAULT = [
    ("elipse", (90, 90, 110),   (-15, -90, 55, 48)),
    ("rect",   (75, 75, 95),    (-25, -45, 72, 65)),
    ("rect",   (75, 75, 95),    (-28,  17, 27, 62)),
    ("rect",   (75, 75, 95),    (  4,  17, 27, 62)),
    ("rect",   (60, 60, 80),    (-55, -42, 22, 52)),
    ("rect",   (60, 60, 80),    ( 35, -42, 22, 52)),
]


def dibujar_silueta(
    surface: pygame.Surface,
    nombre_enemigo: str,
    cx: int, cy: int,
    flash: float = 0.0,      # 0.0-1.0 — intensidad del flash de daño
    sacudida: Tuple[int,int] = (0, 0),
):
    """Dibuja la silueta geométrica del enemigo con efecto de flash al recibir daño."""
    partes = SILUETAS.get(nombre_enemigo, SILUETA_DEFAULT)
    ox, oy = sacudida

    for forma, color_base, (rx, ry, rw, rh) in partes:
        # Mezclar con blanco según flash
        r = min(255, int(color_base[0] + (255 - color_base[0]) * flash))
        g = min(255, int(color_base[1] + (255 - color_base[1]) * flash))
        b = min(255, int(color_base[2] + (255 - color_base[2]) * flash))
        color = (r, g, b)

        abs_rect = pygame.Rect(cx + rx + ox, cy + ry + oy, rw, rh)

        if forma == "elipse":
            pygame.draw.ellipse(surface, color, abs_rect)
        else:
            pygame.draw.rect(surface, color, abs_rect, border_radius=3)


# ─── Pantalla de combate ──────────────────────────────────────────────────────

class PantallaCombate:
    """
    Pantalla de combate en primera persona.
    Recibe un Personaje y genera un enemigo apropiado al nivel.
    Callbacks: on_victoria(personaje) y on_derrota().
    """

    MAX_LOG = 9

    def __init__(
        self,
        personaje: Personaje,
        on_victoria: Callable[[Personaje], None],
        on_derrota:  Callable,
    ):
        self.personaje   = personaje
        self.on_victoria = on_victoria
        self.on_derrota  = on_derrota

        # Generar enemigo apropiado al nivel
        self.enemigo = generar_enemigo_por_nivel(personaje.nivel)

        # Estado del combate
        self._ronda           = 0
        self._turno_jugador   = True    # Se determina con iniciativa
        self._combate_activo  = True
        self._esperando_input = False   # False durante animaciones enemigas
        self._resultado: Optional[str]  = None   # "victoria" | "derrota"
        self._tiempo_resultado = 0.0

        # Progresión
        self._progresion = SistemaProgresion()

        # Animaciones
        self._flash_enemigo   = 0.0    # 0-1, decae con el tiempo
        self._flash_personaje = 0.0
        self._sacudida        = (0, 0)
        self._sacudida_timer  = 0.0
        self._animaciones: List[AnimacionDaño] = []

        # Barras de vida — animan suavemente hacia el valor real
        self._pv_enemigo_visual   = float(self.enemigo.vida_actual)
        self._pv_personaje_visual = float(personaje.vida_actual)

        # Log de combate
        self._log: List[EntradaLog] = []

        # Turno automático del enemigo — timer
        self._turno_enemigo_timer = 0.0
        self._TURNO_ENEMIGO_DELAY = 1.4   # segundos antes de que ataque el enemigo

        # Fuentes
        self._f_titulo  = Fuente.titulo()
        self._f_sub     = Fuente.subtitulo()
        self._f_cuerpo  = Fuente.cuerpo()
        self._f_pequeña = Fuente.pequeña()
        self._f_daño    = Fuente.titulo()   # Números de daño flotantes grandes

        # Asset loader para gráficos
        self._loader = obtener_loader()
        self._cargar_assets_combate()

        # Botones de acción
        self._botones: List[Boton] = []
        self._construir_botones()

        # Iniciar combate — tirada de iniciativa
        self._iniciar_combate()

    # ── Assets ─────────────────────────────────────────────────────────────────

    def _cargar_assets_combate(self):
        """Precarga sprites para la pantalla de combate."""
        self._sprites = {
            "personaje": self._loader.cargar_sprite("player/base/human_male.png", (80, 80)),
            "enemigo": self._loader.cargar_sprite("monster/demonspawn/demonspawn.png", (120, 120)),
            "critico": self._loader.cargar_sprite("effect/drain_red_0.png", (64, 64)),
        }

    # ── Setup ─────────────────────────────────────────────────────────────────

    def _construir_botones(self):
        bx = ANCHO - ZONA_ACCIONES_ANCHO + 20
        by = ZONA_ENEMIGO_ALTO + ZONA_ARENA_ALTO + 20
        bw = ZONA_ACCIONES_ANCHO - 40
        bh = 46

        self._botones = [
            Boton(pygame.Rect(bx, by,      bw, bh),
                  f"⚔  Atacar  ({signo(self.personaje.bonus_ataque)} vs CA {self.enemigo.clase_armadura})",
                  on_click=self._accion_atacar, primario=True),
            Boton(pygame.Rect(bx, by + 58, bw, bh),
                  "🛡  Defenderse  (enemigo con desventaja)",
                  on_click=self._accion_defender),
            Boton(pygame.Rect(bx, by + 116, bw, bh),
                  f"🧪  Poción de curación  (2d4+2 PV)",
                  on_click=self._accion_pocion),
        ]

    def _iniciar_combate(self):
        self._log_add(f"¡{self.personaje.nombre} se enfrenta a {self.enemigo.nombre}!", C.ORO)
        self._log_add(self.enemigo.descripcion, C.TEXTO_SEC)
        if self.enemigo.rasgos:
            self._log_add("Rasgos: " + "  ·  ".join(self.enemigo.rasgos), C.TEXTO_TENUE)

        # Tirada de iniciativa
        mod_p = modificador(self.personaje.destreza)
        mod_e = modificador(self.enemigo.destreza)
        ini_p = Dado(20).con_modificador(mod_p).lanzar()
        ini_e = Dado(20).con_modificador(mod_e).lanzar()

        self._log_add(f"Iniciativa — {self.personaje.nombre}: {ini_p.total}  vs  {self.enemigo.nombre}: {ini_e.total}", C.TEXTO_SEC)

        self._ronda = 1
        if ini_p.total >= ini_e.total:
            self._turno_jugador = True
            self._esperando_input = True
            self._log_add(f"¡{self.personaje.nombre} actúa primero! — Ronda {self._ronda}", C.ORO)
        else:
            self._turno_jugador = False
            self._esperando_input = False
            self._turno_enemigo_timer = self._TURNO_ENEMIGO_DELAY
            self._log_add(f"¡{self.enemigo.nombre} actúa primero! — Ronda {self._ronda}", C.ROJO)

        self._actualizar_botones()

    # ── Log ───────────────────────────────────────────────────────────────────

    def _log_add(self, texto: str, color: tuple = C.TEXTO):
        self._log.append(EntradaLog(texto, color))
        if len(self._log) > self.MAX_LOG:
            self._log.pop(0)

    # ── Acciones del jugador ──────────────────────────────────────────────────

    def _accion_atacar(self):
        if not self._esperando_input or not self._combate_activo:
            return

        tirada = self.personaje.tirar_ataque()
        self._log_add(f"Ataque: {tirada}", C.TEXTO)

        if tirada.es_fallo_critico:
            self._log_add("¡Fallo crítico! El ataque falla.", COLOR_FALLO_CRIT)
        elif tirada.es_critico or tirada.total >= self.enemigo.clase_armadura:
            if tirada.es_critico:
                self._log_add("✨ ¡GOLPE CRÍTICO! Daño doble.", COLOR_CRITICO)
            daño_t = self.personaje.tirar_daño(critico=tirada.es_critico)
            daño_real = self.enemigo.recibir_daño(daño_t.total)
            self._log_add(f"¡Impacto! {daño_t}  → {daño_real} daño", COLOR_IMPACTO)

            # Animaciones
            self._flash_enemigo = 1.0
            self._sacudida = (-8, 0)
            self._sacudida_timer = 0.12
            cx = ANCHO // 2 - ZONA_ACCIONES_ANCHO // 2
            cy = ZONA_ENEMIGO_ALTO + ZONA_ARENA_ALTO // 2
            color_num = COLOR_CRITICO if tirada.es_critico else COLOR_IMPACTO
            self._animaciones.append(AnimacionDaño(f"-{daño_real}", cx, cy - 60, color_num))

            if not self.enemigo.esta_vivo:
                self._fin_combate(victoria=True)
                return
        else:
            self._log_add(f"Fallo — {tirada.total} no supera CA {self.enemigo.clase_armadura}", COLOR_FALLO)

        self._pasar_turno_al_enemigo()

    def _accion_defender(self):
        if not self._esperando_input or not self._combate_activo:
            return
        self.personaje.condiciones.append("defendiendo")
        self._log_add("Adoptas postura defensiva. El enemigo atacará con desventaja.", C.AZUL)
        self._pasar_turno_al_enemigo()

    def _accion_pocion(self):
        if not self._esperando_input or not self._combate_activo:
            return
        tirada = Dado(4).con_modificador(2).lanzar_multiples(2)
        recuperados = self.personaje.curar(tirada.total)
        self._log_add(f"🧪 Poción: {tirada}  → +{recuperados} PV", COLOR_CURACION)

        cx = ANCHO // 2 - ZONA_ACCIONES_ANCHO // 2
        cy = ALTO - ZONA_PJ_ALTO - 40
        self._animaciones.append(AnimacionDaño(f"+{recuperados}", cx, cy, COLOR_CURACION))
        self._flash_personaje = 0.5

        self._pasar_turno_al_enemigo()

    def _pasar_turno_al_enemigo(self):
        self._turno_jugador   = False
        self._esperando_input = False
        self._turno_enemigo_timer = self._TURNO_ENEMIGO_DELAY
        self._actualizar_botones()

    # ── Turno del enemigo (automático con delay) ──────────────────────────────

    def _ejecutar_turno_enemigo(self):
        con_desventaja = "defendiendo" in self.personaje.condiciones
        if con_desventaja:
            self.personaje.condiciones.remove("defendiendo")
            self._log_add("El enemigo ataca con desventaja por tu defensa.", C.AZUL)

        tirada = self.enemigo.tirar_ataque(desventaja=con_desventaja)
        self._log_add(f"{self.enemigo.nombre} ataca: {tirada}", C.TEXTO_SEC)

        if tirada.es_fallo_critico:
            self._log_add("¡Fallo crítico del enemigo!", C.VERDE)
        elif tirada.es_critico or tirada.total >= self.personaje.clase_armadura:
            if tirada.es_critico:
                self._log_add("⚠ ¡GOLPE CRÍTICO ENEMIGO!", COLOR_FALLO_CRIT)
            daño_t = self.enemigo.tirar_daño(critico=tirada.es_critico)
            daño_real = self.personaje.recibir_daño(daño_t.total)
            self._log_add(f"¡Impacto! {daño_t}  → {daño_real} daño recibido", C.ROJO)

            self._flash_personaje = 1.0
            cx = ANCHO // 2 - ZONA_ACCIONES_ANCHO // 2
            cy = ALTO - ZONA_PJ_ALTO - 50
            self._animaciones.append(AnimacionDaño(f"-{daño_real}", cx, cy, C.ROJO))

            if not self.personaje.esta_vivo:
                self._fin_combate(victoria=False)
                return
        else:
            self._log_add(f"Fallo — {tirada.total} no supera tu CA {self.personaje.clase_armadura}", COLOR_FALLO)

        # Turno vuelve al jugador
        self._ronda += 1
        self._turno_jugador   = True
        self._esperando_input = True
        self._log_add(f"─── Ronda {self._ronda} ───", C.TEXTO_TENUE)
        self._actualizar_botones()

    # ── Fin del combate ───────────────────────────────────────────────────────

    def _fin_combate(self, victoria: bool):
        self._combate_activo  = False
        self._esperando_input = False
        self._resultado = "victoria" if victoria else "derrota"
        self._tiempo_resultado = 0.0
        self._actualizar_botones()

        if victoria:
            self._log_add(f"¡VICTORIA! {self.enemigo.nombre} ha sido derrotado.", COLOR_CRITICO)
            xp = self.enemigo.recompensa_xp
            self._progresion.otorgar_xp_silencioso(self.personaje, xp)
            self._log_add(f"+{xp} XP obtenida. Total: {self.personaje.xp_total}", C.AMARILLO)
            guardar_personaje(self.personaje)
        else:
            self._log_add(f"☠ {self.personaje.nombre} ha caído en combate.", C.ROJO)

    def _actualizar_botones(self):
        habilitado = self._esperando_input and self._combate_activo
        for b in self._botones:
            b.habilitado = habilitado

    # ── Eventos ───────────────────────────────────────────────────────────────

    def manejar_evento(self, evento: pygame.event.Event):
        for b in self._botones:
            b.manejar_evento(evento)

        if evento.type == pygame.KEYDOWN:
            if self._resultado and self._tiempo_resultado > 1.5:
                if evento.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_ESCAPE):
                    self._salir()
            elif self._esperando_input and self._combate_activo:
                if evento.key == pygame.K_1:
                    self._accion_atacar()
                elif evento.key == pygame.K_2:
                    self._accion_defender()
                elif evento.key == pygame.K_3:
                    self._accion_pocion()

    def _salir(self):
        if self._resultado == "victoria":
            self.on_victoria(self.personaje)
        else:
            self.on_derrota()

    # ── Actualizar ────────────────────────────────────────────────────────────

    def actualizar(self, dt: float):
        # Barras de vida animadas — interpolación suave
        velocidad_barra = 80.0
        diff_e = self.enemigo.vida_actual - self._pv_enemigo_visual
        self._pv_enemigo_visual += diff_e * min(1.0, velocidad_barra * dt / max(1, abs(diff_e)))

        diff_p = self.personaje.vida_actual - self._pv_personaje_visual
        self._pv_personaje_visual += diff_p * min(1.0, velocidad_barra * dt / max(1, abs(diff_p)))

        # Flash decae
        self._flash_enemigo   = max(0.0, self._flash_enemigo   - dt * 4.0)
        self._flash_personaje = max(0.0, self._flash_personaje - dt * 4.0)

        # Sacudida
        self._sacudida_timer = max(0.0, self._sacudida_timer - dt)
        if self._sacudida_timer <= 0:
            self._sacudida = (0, 0)

        # Animaciones de daño
        self._animaciones = [a for a in self._animaciones if a.actualizar(dt)]

        # Turno del enemigo automático
        if not self._turno_jugador and self._combate_activo and not self._resultado:
            self._turno_enemigo_timer -= dt
            if self._turno_enemigo_timer <= 0:
                self._ejecutar_turno_enemigo()

        # Timer para salir tras resultado
        if self._resultado:
            self._tiempo_resultado += dt

    # ── Dibujo ────────────────────────────────────────────────────────────────

    def dibujar(self, surface: pygame.Surface):
        surface.fill(C.FONDO)
        self._dibujar_barra_enemigo(surface)
        self._dibujar_arena(surface)
        self._dibujar_zona_inferior(surface)
        self._dibujar_barra_personaje(surface)

        # Animaciones de daño flotante
        for anim in self._animaciones:
            anim.dibujar(surface, self._f_daño)

        # Overlay de resultado
        if self._resultado:
            self._dibujar_resultado(surface)

    def _dibujar_barra_enemigo(self, surface: pygame.Surface):
        rect = pygame.Rect(0, 0, ANCHO, ZONA_ENEMIGO_ALTO)
        dibujar_rect_redondeado(surface, C.FONDO_PANEL, rect,
                                 radio=0, borde=1, color_borde=C.BORDE)

        # Nombre y tipo
        dibujar_texto(surface, self.enemigo.nombre, self._f_sub, C.ROJO,
                      30, 16)
        tipo_str = f"ND {self.enemigo.nivel_desafio}  ·  CA {self.enemigo.clase_armadura}"
        dibujar_texto(surface, tipo_str, self._f_pequeña, C.TEXTO_SEC, 30, 44)

        # Barra de PV del enemigo — animada
        barra_x = 280
        barra_w = ANCHO - barra_x - 200
        barra_rect = pygame.Rect(barra_x, 28, barra_w, 20)
        pygame.draw.rect(surface, C.BORDE, barra_rect, border_radius=3)

        ratio = max(0.0, self._pv_enemigo_visual / max(1, self.enemigo.vida_maxima))
        color_barra = C.VERDE if ratio > 0.5 else (C.AMARILLO if ratio > 0.25 else C.ROJO)
        if ratio > 0:
            relleno = pygame.Rect(barra_x, 28, int(barra_w * ratio), 20)
            pygame.draw.rect(surface, color_barra, relleno, border_radius=3)

        pv_str = f"{self.enemigo.vida_actual} / {self.enemigo.vida_maxima} PV"
        dibujar_texto(surface, pv_str, self._f_pequeña, C.TEXTO_SEC,
                      ANCHO - 190, 34, centrado_v=True)

        pygame.draw.line(surface, C.BORDE, (0, ZONA_ENEMIGO_ALTO), (ANCHO, ZONA_ENEMIGO_ALTO), 1)

    def _dibujar_arena(self, surface: pygame.Surface):
        y0  = ZONA_ENEMIGO_ALTO
        cx  = (ANCHO - ZONA_ACCIONES_ANCHO) // 2
        cy  = y0 + ZONA_ARENA_ALTO // 2

        # Sombra elíptica en el suelo
        sombra_rect = pygame.Rect(cx - 70, y0 + ZONA_ARENA_ALTO - 30, 140, 20)
        pygame.draw.ellipse(surface, (15, 15, 20), sombra_rect)

        # Silueta del enemigo
        dibujar_silueta(surface, self.enemigo.nombre, cx, cy,
                         flash=self._flash_enemigo,
                         sacudida=self._sacudida)

        # Ronda y estado del turno
        if self._combate_activo:
            turno_txt = "Tu turno" if self._turno_jugador else f"Turno de {self.enemigo.nombre}..."
            color_turno = C.ORO if self._turno_jugador else C.TEXTO_SEC
            dibujar_texto(surface, f"Ronda {self._ronda}  ·  {turno_txt}",
                          self._f_pequeña, color_turno,
                          cx, y0 + 16, centrado=True)

        # Borde del área
        pygame.draw.line(surface, C.BORDE,
                         (ANCHO - ZONA_ACCIONES_ANCHO, y0),
                         (ANCHO - ZONA_ACCIONES_ANCHO, y0 + ZONA_ARENA_ALTO + ZONA_LOG_ALTO), 1)

    def _dibujar_zona_inferior(self, surface: pygame.Surface):
        y0 = ZONA_ENEMIGO_ALTO + ZONA_ARENA_ALTO
        pygame.draw.line(surface, C.BORDE, (0, y0), (ANCHO - ZONA_ACCIONES_ANCHO, y0), 1)

        # ── LOG ──────────────────────────────────────────────────────────────
        log_x = 20
        log_y = y0 + 12

        for i, entrada in enumerate(reversed(self._log)):
            alpha = max(60, 255 - i * 22)
            color = tuple(max(0, int(c_val * alpha / 255)) for c_val in entrada.color)
            dibujar_texto(surface, entrada.texto, self._f_pequeña, color,
                          log_x, log_y + i * 18,
                          max_ancho=ANCHO - ZONA_ACCIONES_ANCHO - 40)

        # ── ACCIONES ─────────────────────────────────────────────────────────
        ax = ANCHO - ZONA_ACCIONES_ANCHO + 20
        ay = y0 + 12
        dibujar_texto(surface, "ACCIONES", self._f_pequeña, C.ORO, ax, ay)
        dibujar_texto(surface, "1 · 2 · 3  o  click", self._f_pequeña,
                      C.TEXTO_TENUE, ax, ay + 18)

        for b in self._botones:
            b.dibujar(surface)

    def _dibujar_barra_personaje(self, surface: pygame.Surface):
        y0   = ALTO - ZONA_PJ_ALTO
        rect = pygame.Rect(0, y0, ANCHO, ZONA_PJ_ALTO)
        pygame.draw.line(surface, C.BORDE, (0, y0), (ANCHO, y0), 1)
        dibujar_rect_redondeado(surface, C.FONDO_PANEL, rect, radio=0)

        p = self.personaje

        # Flash del personaje
        if self._flash_personaje > 0:
            overlay = pygame.Surface((ANCHO, ZONA_PJ_ALTO), pygame.SRCALPHA)
            alpha_val = int(self._flash_personaje * 60)
            overlay.fill((200, 40, 40, alpha_val))
            surface.blit(overlay, (0, y0))

        # Nombre
        dibujar_texto(surface, p.nombre, self._f_sub, C.TEXTO, 30, y0 + 14)
        dibujar_texto(surface, f"{p.raza}  ·  {p.clase}  ·  Nv {p.nivel}",
                      self._f_pequeña, C.TEXTO_SEC, 30, y0 + 42)

        # Barra de PV animada
        barra_x = 280
        barra_w = 400
        barra_rect = pygame.Rect(barra_x, y0 + 22, barra_w, 20)
        pygame.draw.rect(surface, C.BORDE, barra_rect, border_radius=3)

        ratio = max(0.0, self._pv_personaje_visual / max(1, p.vida_maxima))
        color_pv = C.VERDE if ratio > 0.5 else (C.AMARILLO if ratio > 0.25 else C.ROJO)
        if ratio > 0:
            relleno = pygame.Rect(barra_x, y0 + 22, int(barra_w * ratio), 20)
            pygame.draw.rect(surface, color_pv, relleno, border_radius=3)

        pv_str = f"{p.vida_actual} / {p.vida_maxima} PV"
        dibujar_texto(surface, pv_str, self._f_pequeña, C.TEXTO_SEC,
                      barra_x + barra_w + 12, y0 + 28, centrado_v=True)

        # Condiciones activas
        if p.condiciones:
            cond_str = "  ·  ".join(p.condiciones)
            dibujar_texto(surface, cond_str, self._f_pequeña, C.AZUL,
                          barra_x, y0 + 48)

    def _dibujar_resultado(self, surface: pygame.Surface):
        """Overlay semitransparente con el resultado del combate."""
        t = min(1.0, self._tiempo_resultado / 0.6)   # fade-in 0.6s

        overlay = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
        alpha_overlay = int(t * 180)

        if self._resultado == "victoria":
            overlay.fill((10, 30, 10, alpha_overlay))
            color_titulo = COLOR_CRITICO
            titulo = "¡VICTORIA!"
            subtitulo = f"Has derrotado a {self.enemigo.nombre}"
            subtitulo2 = f"+{self.enemigo.recompensa_xp} XP"
        else:
            overlay.fill((30, 10, 10, alpha_overhead := alpha_overlay))
            color_titulo = C.ROJO
            titulo = "DERROTA"
            subtitulo = f"{self.personaje.nombre} ha caído en combate"
            subtitulo2 = ""

        surface.blit(overlay, (0, 0))

        cx = ANCHO // 2
        cy = ALTO // 2

        # Panel central
        panel = pygame.Rect(cx - 280, cy - 100, 560, 200)
        dibujar_rect_redondeado(surface, C.FONDO_PANEL, panel,
                                 radio=G.RADIO_PANEL,
                                 borde=2, color_borde=color_titulo)

        dibujar_texto(surface, titulo, self._f_titulo, color_titulo,
                      cx, cy - 50, centrado=True)
        dibujar_texto(surface, subtitulo, self._f_sub, C.TEXTO,
                      cx, cy, centrado=True)
        if subtitulo2:
            dibujar_texto(surface, subtitulo2, self._f_sub, C.AMARILLO,
                          cx, cy + 36, centrado=True)

        if self._tiempo_resultado > 1.5:
            dibujar_texto(surface, "Pulsa ENTER o ESPACIO para continuar",
                          self._f_pequeña, C.TEXTO_SEC, cx, cy + 72, centrado=True)
