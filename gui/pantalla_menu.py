# gui/pantalla_menu.py
# Pantalla de menú principal — minimalista oscuro con acento dorado
import pygame
from typing import Callable, Optional
from gui.constantes import C, G, Fuente, ANCHO, ALTO
from gui.widgets import Boton, dibujar_texto, dibujar_linea_decorativa


class PantallaMenu:
    """
    Menú principal del juego.
    Opciones: Nueva partida, Cargar partida, Créditos, Salir.
    Diseño: centrado vertical con logo ASCII geométrico y botones apilados.
    """

    # Texto del logo — tipografía geométrica construida con caracteres
    LOGO_LINEAS = [
        "D U N G E O N S",
        "& DRAGONS",
        "─────────────────",
        "5 e  ·  T E R M I N A L",
    ]

    def __init__(self, callbacks: dict):
        """
        callbacks: {
            "nueva_partida": fn,
            "cargar_partida": fn,
            "creditos": fn,
            "salir": fn,
        }
        """
        self._cb = callbacks
        self._fuente_logo     = Fuente.titulo_grande()
        self._fuente_subtitle = Fuente.subtitulo()
        self._fuente_version  = Fuente.pequeña()
        self._botones: list[Boton] = []
        self._construir_botones()
        self._alpha_intro = 0       # fade-in al entrar
        self._tiempo = 0.0

    def _construir_botones(self):
        ancho_boton = 280
        alto_boton  = 46
        cx          = ANCHO // 2
        y_inicio    = 430

        opciones = [
            ("Nueva partida",  True,  self._cb.get("nueva_partida")),
            ("Cargar partida", False, self._cb.get("cargar_partida")),
            ("Créditos",       False, self._cb.get("creditos")),
            ("Salir",          False, self._cb.get("salir")),
        ]

        self._botones = []
        for i, (texto, primario, cb) in enumerate(opciones):
            rect = pygame.Rect(
                cx - ancho_boton // 2,
                y_inicio + i * (alto_boton + 12),
                ancho_boton,
                alto_boton,
            )
            self._botones.append(Boton(rect, texto, on_click=cb, primario=primario))

    def manejar_evento(self, evento: pygame.event.Event):
        for boton in self._botones:
            boton.manejar_evento(evento)

    def actualizar(self, dt: float):
        self._tiempo += dt
        # Fade-in durante 0.8 segundos
        self._alpha_intro = min(255, int((self._tiempo / 0.8) * 255))

    def dibujar(self, surface: pygame.Surface):
        surface.fill(C.FONDO)
        self._dibujar_decoracion(surface)
        self._dibujar_logo(surface)
        self._dibujar_botones(surface)
        self._dibujar_version(surface)

    def _dibujar_decoracion(self, surface: pygame.Surface):
        """Líneas geométricas decorativas de fondo."""
        cx = ANCHO // 2

        # Línea horizontal superior larga
        pygame.draw.line(surface, C.TEXTO_TENUE, (0, 80), (ANCHO, 80), 1)
        # Línea horizontal inferior
        pygame.draw.line(surface, C.TEXTO_TENUE, (0, ALTO - 50), (ANCHO, ALTO - 50), 1)

        # Líneas verticales tenues a ambos lados del centro
        for ox in [-340, 340]:
            pygame.draw.line(surface, C.TEXTO_TENUE,
                            (cx + ox, 80), (cx + ox, ALTO - 50), 1)

        # Cuatro pequeños rombos en las esquinas del área central
        for px, py in [(cx - 340, 80), (cx + 340, 80),
                    (cx - 340, ALTO - 50), (cx + 340, ALTO - 50)]:
            puntos = [(px, py - 5), (px + 5, py), (px, py + 5), (px - 5, py)]
            pygame.draw.polygon(surface, C.ORO_OSCURO, puntos)

    def _dibujar_logo(self, surface: pygame.Surface):
        cx  = ANCHO // 2
        alpha = self._alpha_intro

        # "DUNGEONS" — grande
        f_grande = self._fuente_logo
        surf_d = f_grande.render("DUNGEONS", True, C.TEXTO)
        surf_d.set_alpha(alpha)
        r_d = surf_d.get_rect(centerx=cx, y=110)
        surface.blit(surf_d, r_d)

        # "& DRAGONS" — dorado, misma fuente
        surf_and = f_grande.render("& DRAGONS", True, C.ORO)
        surf_and.set_alpha(alpha)
        r_and = surf_and.get_rect(centerx=cx, y=180)
        surface.blit(surf_and, r_and)

        # Línea decorativa central
        dibujar_linea_decorativa(surface, cx, 268, ancho=320)

        # "5e · Terminal Edition" — subtítulo
        f_sub = self._fuente_subtitle
        surf_sub = f_sub.render("5 e   ·   T E R M I N A L   E D I T I O N", True, C.TEXTO_SEC)
        surf_sub.set_alpha(alpha)
        r_sub = surf_sub.get_rect(centerx=cx, y=284)
        surface.blit(surf_sub, r_sub)

        # Segunda línea decorativa
        dibujar_linea_decorativa(surface, cx, 326, ancho=320)

    def _dibujar_botones(self, surface: pygame.Surface):
        for boton in self._botones:
            boton.dibujar(surface)

    def _dibujar_version(self, surface: pygame.Surface):
        f = self._fuente_version
        dibujar_texto(surface, "v1.0  ·  D&D 5e SRD", f, C.TEXTO_TENUE,
                    ANCHO - 180, ALTO - 32)
