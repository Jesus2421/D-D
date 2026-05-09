# gui/pantalla_exploracion.py
# Pantalla de exploración — tablero gráfico, HUD, movimiento y log
import pygame
from typing import Callable, Optional, List, Tuple
from gui.constantes import C, G, Fuente, ANCHO, ALTO
from gui.widgets import dibujar_texto, dibujar_rect_redondeado, BarraStat
from gui.asset_loader import obtener_loader
from mecanicas.personaje import Personaje, guardar_personaje
from mecanicas.dados import modificador, signo
from Tableros.tablero import Tablero, OBSTACULOS_CATALOGO
from mecanicas.progresion import barra_xp, xp_para_siguiente


# ─── Layout de la pantalla ────────────────────────────────────────────────────
#
#  ┌──────────────────────────────────────────────────────────────────────────┐
#  │  HUD superior — nombre, PV, CA, nivel, XP                               │
#  ├───────────────────────────────┬──────────────────────────────────────────┤
#  │                               │                                          │
#  │        TABLERO 10x10          │         PANEL LATERAL                    │
#  │        (centrado izq)         │   stats · instrucciones · leyenda        │
#  │                               │                                          │
#  ├───────────────────────────────┴──────────────────────────────────────────┤
#  │  LOG de eventos — últimas acciones                                       │
#  └──────────────────────────────────────────────────────────────────────────┘

HUD_ALTO      = 70
LOG_ALTO      = 130
LATERAL_ANCHO = 340
TABLERO_X     = 40
TABLERO_Y     = HUD_ALTO + 20
CELDA         = 52   # Tamaño de cada casilla en píxeles


# ─── Colores de casillas ──────────────────────────────────────────────────────

COLOR_VACIA     = (20,  20,  28)
COLOR_VISITADA  = (28,  28,  38)
COLOR_PERSONAJE = (50, 160,  80)
COLOR_ENEMIGO   = (160,  45,  40)
COLOR_BORDE_CELDA = (35, 33, 28)

COLORES_OBSTACULO = {
    "🪨": (60,  55,  50),
    "💀": (30,  20,  20),
    "🔥": (160,  70,  20),
    "⚡": (140, 130,  20),
    "🌊": (20,   60, 100),
}


class PantallaExploracion:
    """
    Pantalla principal de exploración.
    - Tablero renderizado en Pygame con colores por tipo de casilla
    - Movimiento con teclas WASD / flechas
    - HUD superior con PV, CA, nivel y barra de XP
    - Panel lateral con stats y leyenda
    - Log de eventos en la parte inferior
    - Transición a combate cuando el personaje está adyacente al enemigo
    """

    MAX_LOG = 7   # Líneas de log visibles

    def __init__(
        self,
        personaje: Personaje,
        tablero: Optional[Tablero],
        on_combate: Callable,          # fn(personaje, tablero) → inicia combate
        on_menu: Callable,
        on_save: Callable,
    ):
        self.personaje   = personaje
        self.on_combate  = on_combate
        self.on_menu     = on_menu
        self.on_save     = on_save

        # Tablero lógico
        if tablero:
            self.tablero = tablero
        else:
            self.tablero = Tablero()
            self.tablero.colocar_personaje(0, 0)
            self.tablero.colocar_enemigo(9, 9)
            self.tablero.generar_obstaculos(8)

        # Log de eventos
        self._log: List[Tuple[str, tuple]] = []   # (mensaje, color)

        # Cooldown de movimiento — evita que mantener pulsada una tecla
        # mueva al personaje 60 veces por segundo
        self._mov_cooldown    = 0.0
        self._MOV_DELAY       = 0.18   # segundos entre movimientos

        # Fuentes
        self._f_titulo  = Fuente.titulo()
        self._f_sub     = Fuente.subtitulo()
        self._f_cuerpo  = Fuente.cuerpo()
        self._f_pequeña = Fuente.pequeña()
        self._f_mono    = Fuente.mono()

        # Asset loader para gráficos
        self._loader = obtener_loader()
        self._cargar_assets()

        # Calcular rectángulo del tablero
        ancho_tablero = self.tablero.columnas * CELDA
        alto_tablero  = self.tablero.filas    * CELDA
        self._tablero_rect = pygame.Rect(TABLERO_X, TABLERO_Y,
                                          ancho_tablero, alto_tablero)

        self._añadir_log("La aventura comienza. Muévete con WASD o las flechas.", C.ORO)
        self._añadir_log(f"Encuentra al enemigo en (9,9) y atácalo.", C.TEXTO_SEC)
        self._añadir_log("Presiona G para GUARDAR PARTIDA, ESC para menú.", C.AMARILLO)

    # ── Assets ─────────────────────────────────────────────────────────────────

    def _cargar_assets(self):
        """Precarga sprites del juego."""
        self._sprites = {
            "personaje": self._loader.cargar_sprite("player/base/human_male.png", (40, 40)),
            "enemigo": self._loader.cargar_sprite("monster/demonspawn/monstrous.png", (40, 40)),
            "suelo": self._loader.cargar_sprite("dungeon/floor/grass/grass_1_new.png", (52, 52)),
            "pared": self._loader.cargar_sprite("dungeon/wall/shadow_east_darker.png", (52, 52)),
            "obstaculo_roca": self._loader.cargar_sprite("dungeon/wall/shadow_east_top_darker.png", (40, 40)),
        }

    # ── Log ───────────────────────────────────────────────────────────────────

    def _añadir_log(self, mensaje: str, color: tuple = C.TEXTO):
        self._log.append((mensaje, color))
        if len(self._log) > self.MAX_LOG:
            self._log.pop(0)

    # ── Eventos ───────────────────────────────────────────────────────────────

    def manejar_evento(self, evento: pygame.event.Event):
        if evento.type == pygame.KEYDOWN:
            if evento.key == pygame.K_ESCAPE:
                guardar_personaje(self.personaje)
                self.on_menu()

            # Ataque cuando está adyacente
            elif evento.key == pygame.K_SPACE:
                self._intentar_combate()

            # Descanso
            elif evento.key == pygame.K_r:
                self._accion_descanso()

            # Guardar partida
            elif evento.key == pygame.K_g:
                if self.on_save():
                    self._añadir_log("Partida guardada.", C.VERDE)
                else:
                    self._añadir_log("Error al guardar partida.", C.ROJO)

    def actualizar(self, dt: float):
        self._mov_cooldown = max(0.0, self._mov_cooldown - dt)

        # Movimiento continuo con tecla mantenida
        if self._mov_cooldown <= 0:
            teclas = pygame.key.get_pressed()
            direccion = None
            if teclas[pygame.K_w] or teclas[pygame.K_UP]:
                direccion = "n"
            elif teclas[pygame.K_s] or teclas[pygame.K_DOWN]:
                direccion = "s"
            elif teclas[pygame.K_d] or teclas[pygame.K_RIGHT]:
                direccion = "e"
            elif teclas[pygame.K_a] or teclas[pygame.K_LEFT]:
                direccion = "o"

            if direccion:
                self._mover(direccion)
                self._mov_cooldown = self._MOV_DELAY

    # ── Acciones ──────────────────────────────────────────────────────────────

    def _mover(self, direccion: str):
        resultado = self.tablero.mover_personaje(direccion)
        if resultado.exito:
            if resultado.hay_daño:
                self.personaje.recibir_daño(resultado.daño)
                self._añadir_log(resultado.mensaje, C.ROJO)
                if not self.personaje.esta_vivo:
                    self._añadir_log("¡Has caído en combate!", C.ROJO)
                    return
            # Enemigo avanza
            mov_e = self.tablero.mover_enemigo()
            if mov_e.exito:
                self._añadir_log(mov_e.mensaje, C.TEXTO_TENUE)

            # Avisar si el enemigo está cerca
            dist = self.tablero.distancia_al_enemigo()
            if dist == 1:
                self._añadir_log("¡El enemigo está adyacente! Pulsa ESPACIO para atacar.", C.AMARILLO)
            elif dist is not None and dist <= 3:
                self._añadir_log(f"El enemigo está a {dist} casillas.", C.TEXTO_SEC)
        else:
            self._añadir_log(resultado.mensaje, C.TEXTO_SEC)

    def _intentar_combate(self):
        if self.tablero.personaje_adyacente_al_enemigo():
            self._añadir_log("¡Iniciando combate!", C.ORO)
            guardar_personaje(self.personaje)
            self.on_combate(self.personaje, self.tablero)
        else:
            dist = self.tablero.distancia_al_enemigo()
            self._añadir_log(
                f"Demasiado lejos para atacar (distancia: {dist}). Acércate primero.",
                C.TEXTO_SEC
            )

    def _accion_descanso(self):
        from mecanicas.dados import Dado
        tirada = Dado(6).lanzar()
        recuperados = self.personaje.curar(tirada.total)
        self._añadir_log(
            f"Descansas y recuperas {recuperados} PV → {self.personaje.vida_actual}/{self.personaje.vida_maxima}",
            C.VERDE
        )
        guardar_personaje(self.personaje)

    # ── Dibujo ────────────────────────────────────────────────────────────────

    def dibujar(self, surface: pygame.Surface):
        surface.fill(C.FONDO)
        self._dibujar_hud(surface)
        self._dibujar_tablero(surface)
        self._dibujar_panel_lateral(surface)
        self._dibujar_log(surface)

    # ── HUD superior ──────────────────────────────────────────────────────────

    def _dibujar_hud(self, surface: pygame.Surface):
        p = self.personaje

        # Fondo del HUD
        hud_rect = pygame.Rect(0, 0, ANCHO, HUD_ALTO)
        dibujar_rect_redondeado(surface, C.FONDO_PANEL, hud_rect,
                                 radio=0, borde=1, color_borde=C.BORDE)

        # Nombre y clase
        dibujar_texto(surface, p.nombre, self._f_sub, C.ORO, 20, 14)
        dibujar_texto(surface, f"{p.raza}  ·  {p.clase}  ·  Nv {p.nivel}",
                      self._f_pequeña, C.TEXTO_SEC, 20, 40)

        # PV — barra
        pv_ratio = p.vida_actual / max(1, p.vida_maxima)
        color_pv = C.VERDE if pv_ratio > 0.5 else (C.AMARILLO if pv_ratio > 0.25 else C.ROJO)
        barra_pv = BarraStat(
            pygame.Rect(220, 18, 220, 16),
            "PV", p.vida_actual, p.vida_maxima, color=color_pv
        )
        barra_pv.dibujar(surface)

        # XP — barra
        nivel_act, xp_sig, faltante = xp_para_siguiente(p.xp_total)
        xp_ini = xp_sig - faltante
        xp_rango = xp_sig - (xp_sig - faltante - (p.xp_total - xp_ini + faltante))
        barra_xp_w = BarraStat(
            pygame.Rect(220, 44, 220, 10),
            "XP", p.xp_total, xp_sig if xp_sig > 0 else 1,
            color=C.AZUL
        )
        barra_xp_w.dibujar(surface)

        # Stats rápidos
        stats = [
            ("CA",  str(p.clase_armadura)),
            ("ATK", signo(p.bonus_ataque)),
        ]
        x_stat = 480
        for etiq, val in stats:
            dibujar_texto(surface, val, self._f_sub, C.ORO, x_stat, 16)
            dibujar_texto(surface, etiq, self._f_pequeña, C.TEXTO_SEC, x_stat, 42)
            x_stat += 80

        # Separador vertical
        pygame.draw.line(surface, C.BORDE, (x_stat - 20, 10), (x_stat - 20, HUD_ALTO - 10), 1)

        # Instrucciones rápidas en el HUD
        instrucciones = [
            ("WASD / ↑←↓→", "Mover"),
            ("ESPACIO",      "Atacar"),
            ("R",            "Descansar"),
            ("ESC",          "Menú"),
        ]
        xi = x_stat + 10
        for tecla, accion in instrucciones:
            dibujar_texto(surface, tecla, self._f_pequeña, C.ORO, xi, 14)
            dibujar_texto(surface, accion, self._f_pequeña, C.TEXTO_SEC, xi, 34)
            xi += 110

        # Línea inferior del HUD
        pygame.draw.line(surface, C.BORDE, (0, HUD_ALTO), (ANCHO, HUD_ALTO), 1)

    # ── Tablero ───────────────────────────────────────────────────────────────

    def _dibujar_tablero(self, surface: pygame.Surface):
        t = self.tablero

        for y in range(t.filas):
            for x in range(t.columnas):
                pos = (x, y)
                rx = self._tablero_rect.x + x * CELDA
                ry = self._tablero_rect.y + y * CELDA
                celda_rect = pygame.Rect(rx, ry, CELDA, CELDA)

                # Color de fondo
                if pos == t.pos_personaje:
                    color = COLOR_PERSONAJE
                elif pos == t.pos_enemigo:
                    color = COLOR_ENEMIGO
                elif pos in t.obstaculos:
                    tipo  = t.obstaculos[pos]
                    color = COLORES_OBSTACULO.get(tipo, (50, 50, 50))
                elif pos in t.celdas_visitadas:
                    color = COLOR_VISITADA
                else:
                    color = COLOR_VACIA

                pygame.draw.rect(surface, color, celda_rect)
                pygame.draw.rect(surface, COLOR_BORDE_CELDA, celda_rect, 1)

                # Símbolo en la casilla
                self._dibujar_simbolo_celda(surface, pos, celda_rect, t)

        # Borde exterior del tablero
        pygame.draw.rect(surface, C.BORDE,
                          pygame.Rect(
                              self._tablero_rect.x - 1,
                              self._tablero_rect.y - 1,
                              self._tablero_rect.width + 2,
                              self._tablero_rect.height + 2,
                          ), 1)

        # Coordenadas numéricas — fila izquierda y columna superior
        for i in range(t.columnas):
            rx = self._tablero_rect.x + i * CELDA + CELDA // 2
            dibujar_texto(surface, str(i), self._f_pequeña, C.TEXTO_TENUE,
                          rx, self._tablero_rect.y - 16, centrado=True)
        for j in range(t.filas):
            ry = self._tablero_rect.y + j * CELDA + CELDA // 2
            dibujar_texto(surface, str(j), self._f_pequeña, C.TEXTO_TENUE,
                          self._tablero_rect.x - 16, ry, centrado_v=True)

    def _dibujar_simbolo_celda(self, surface, pos, celda_rect, t):
        cx = celda_rect.centerx
        cy = celda_rect.centery

        if pos == t.pos_personaje:
            # Intentar dibujar sprite, si no, usar símbolo
            sprite = self._sprites.get("personaje")
            if sprite:
                rect_sprite = sprite.get_rect(center=(cx, cy))
                surface.blit(sprite, rect_sprite)
            else:
                # Fallback: rombo
                puntos = [(cx, cy - 14), (cx + 10, cy),
                          (cx, cy + 14), (cx - 10, cy)]
                pygame.draw.polygon(surface, (200, 255, 200), puntos)
                pygame.draw.polygon(surface, COLOR_PERSONAJE, puntos, 2)
                dibujar_texto(surface, "P", self._f_pequeña, (10, 10, 14),
                              cx, cy, centrado=True, centrado_v=True)

        elif pos == t.pos_enemigo:
            # Intentar dibujar sprite, si no, usar símbolo
            sprite = self._sprites.get("enemigo")
            if sprite:
                rect_sprite = sprite.get_rect(center=(cx, cy))
                surface.blit(sprite, rect_sprite)
            else:
                # Fallback: cruz
                pygame.draw.line(surface, (255, 180, 180),
                                 (cx - 10, cy - 10), (cx + 10, cy + 10), 2)
                pygame.draw.line(surface, (255, 180, 180),
                                 (cx + 10, cy - 10), (cx - 10, cy + 10), 2)
                dibujar_texto(surface, "E", self._f_pequeña, (255, 200, 200),
                              cx, cy + 1, centrado=True, centrado_v=True)

        elif pos in t.obstaculos:
            tipo = t.obstaculos[pos]
            # Intentar sprite de obstáculo
            sprite = self._sprites.get("obstaculo_roca")
            if sprite and tipo == "🪨":
                rect_sprite = sprite.get_rect(center=(cx, cy))
                surface.blit(sprite, rect_sprite)
            else:
                # Fallback: letra
                letras = {"🪨": "▪", "💀": "✖", "🔥": "~", "⚡": "!", "🌊": "≈"}
                letra = letras.get(tipo, "?")
                color_letra = (200, 200, 200) if OBSTACULOS_CATALOGO[tipo]["solido"] else (255, 200, 100)
                dibujar_texto(surface, letra, self._f_sub, color_letra,
                              cx, cy, centrado=True, centrado_v=True)

    # ── Panel lateral ──────────────────────────────────────────────────────────

    def _dibujar_panel_lateral(self, surface: pygame.Surface):
        p   = self.personaje
        x0  = self._tablero_rect.right + 30
        y0  = TABLERO_Y
        ancho = ANCHO - x0 - 20
        alto  = ALTO - HUD_ALTO - LOG_ALTO - 40

        panel = pygame.Rect(x0, y0, ancho, alto)
        dibujar_rect_redondeado(surface, C.FONDO_PANEL, panel,
                                 radio=G.RADIO_PANEL,
                                 borde=G.GROSOR_BORDE, color_borde=C.BORDE)

        px = x0 + G.PADDING
        py = y0 + G.PADDING

        # Título del panel
        dibujar_texto(surface, "ESTADO", self._f_pequeña, C.ORO, px, py)
        py += 24
        pygame.draw.line(surface, C.BORDE, (px, py), (panel.right - G.PADDING, py), 1)
        py += 12

        # Atributos con modificadores
        attrs = [
            ("FUE", p.fuerza),   ("DES", p.destreza),
            ("CON", p.constitucion), ("INT", p.inteligencia),
            ("SAB", p.sabiduria), ("CAR", p.carisma),
        ]
        for i, (abrev, val) in enumerate(attrs):
            mod = modificador(val)
            col = 0 if i < 3 else (ancho - G.PADDING * 2) // 2
            fila_y = py + (i % 3) * 28

            dibujar_texto(surface, abrev, self._f_pequeña, C.TEXTO_SEC,
                          px + col, fila_y)
            color_val = C.ORO if val >= 15 else (C.TEXTO if val >= 10 else C.ROJO)
            dibujar_texto(surface, f"{val} ({signo(mod)})",
                          self._f_pequeña, color_val, px + col + 36, fila_y)

        py += 3 * 28 + 12
        pygame.draw.line(surface, C.BORDE, (px, py), (panel.right - G.PADDING, py), 1)
        py += 12

        # Distancia al enemigo
        dist = self.tablero.distancia_al_enemigo()
        if dist is not None:
            color_dist = C.ROJO if dist <= 1 else (C.AMARILLO if dist <= 4 else C.TEXTO_SEC)
            dibujar_texto(surface, "Distancia al enemigo:", self._f_pequeña,
                          C.TEXTO_SEC, px, py)
            dibujar_texto(surface, f"{dist} casillas", self._f_pequeña,
                          color_dist, px, py + 18)
            py += 44

        # Posición del personaje
        if self.tablero.pos_personaje:
            px_pos, py_pos = self.tablero.pos_personaje
            dibujar_texto(surface, f"Posición: ({px_pos}, {py_pos})",
                          self._f_pequeña, C.TEXTO_TENUE, px, py)
            py += 22

        pygame.draw.line(surface, C.BORDE, (px, py), (panel.right - G.PADDING, py), 1)
        py += 12

        # Leyenda de casillas
        dibujar_texto(surface, "LEYENDA", self._f_pequeña, C.ORO, px, py)
        py += 20
        leyenda = [
            (COLOR_PERSONAJE,  "P  Tú"),
            (COLOR_ENEMIGO,    "E  Enemigo"),
            ((60, 55, 50),     "▪  Pared"),
            ((30, 20, 20),     "✖  Foso"),
            ((160, 70, 20),    "~  Fuego (1d6)"),
            ((140, 130, 20),   "!  Pinchos (1d4)"),
            ((20, 60, 100),    "≈  Ácido (1d8)"),
        ]
        for color_c, etiq in leyenda:
            pygame.draw.rect(surface, color_c,
                             pygame.Rect(px, py + 2, 12, 12))
            dibujar_texto(surface, etiq, self._f_pequeña, C.TEXTO_SEC,
                          px + 18, py)
            py += 20

    # ── Log de eventos ────────────────────────────────────────────────────────

    def _dibujar_log(self, surface: pygame.Surface):
        log_y  = ALTO - LOG_ALTO
        log_rect = pygame.Rect(0, log_y, ANCHO, LOG_ALTO)

        pygame.draw.line(surface, C.BORDE, (0, log_y), (ANCHO, log_y), 1)
        dibujar_rect_redondeado(surface, C.FONDO_PANEL, log_rect, radio=0)

        dibujar_texto(surface, "LOG", self._f_pequeña, C.ORO, 20, log_y + 10)

        for i, (mensaje, color) in enumerate(reversed(self._log)):
            alpha = 255 - i * 28
            if alpha <= 0:
                break
            # La línea más reciente es la más brillante
            color_fade = tuple(max(0, int(c_val * alpha / 255)) for c_val in color)
            dibujar_texto(surface, mensaje, self._f_pequeña, color_fade,
                          20, log_y + 28 + i * 16,
                          max_ancho=ANCHO - 40)
