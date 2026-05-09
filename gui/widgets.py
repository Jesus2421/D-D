# gui/widgets.py
# Componentes reutilizables de la interfaz gráfica
import pygame
from typing import Optional, Callable, Tuple
from gui.constantes import C, G, Fuente


# ─── Utilidades de dibujo ─────────────────────────────────────────────────────

def dibujar_rect_redondeado(
    surface: pygame.Surface,
    color: tuple,
    rect: pygame.Rect,
    radio: int = G.RADIO_PANEL,
    borde: int = 0,
    color_borde: Optional[tuple] = None,
):
    """Dibuja un rectángulo con esquinas redondeadas."""
    pygame.draw.rect(surface, color, rect, border_radius=radio)
    if borde > 0 and color_borde:
        pygame.draw.rect(surface, color_borde, rect, width=borde, border_radius=radio)


def dibujar_texto(
    surface: pygame.Surface,
    texto: str,
    fuente: pygame.font.Font,
    color: tuple,
    x: int,
    y: int,
    centrado: bool = False,
    centrado_v: bool = False,
    max_ancho: int = 0,
) -> pygame.Rect:
    """Renderiza texto con opciones de alineación. Devuelve el Rect ocupado."""
    if max_ancho > 0:
        # Truncar con puntos suspensivos si supera max_ancho
        while texto and fuente.size(texto + "…")[0] > max_ancho:
            texto = texto[:-1]
        if not texto.endswith("…") and fuente.size(texto)[0] > max_ancho:
            texto = texto + "…"

    surf = fuente.render(texto, True, color)
    rect = surf.get_rect()
    if centrado:
        rect.centerx = x
    else:
        rect.x = x
    if centrado_v:
        rect.centery = y
    else:
        rect.y = y
    surface.blit(surf, rect)
    return rect


def dibujar_linea_decorativa(
    surface: pygame.Surface,
    cx: int,
    y: int,
    ancho: int = 200,
):
    """Línea decorativa con rombo central — estilo separador dorado."""
    mitad = ancho // 2
    color = C.ORO_OSCURO

    # Líneas laterales
    pygame.draw.line(surface, color, (cx - mitad, y), (cx - 12, y), 1)
    pygame.draw.line(surface, color, (cx + 12, y), (cx + mitad, y), 1)

    # Rombo central
    puntos = [(cx, y - 4), (cx + 6, y), (cx, y + 4), (cx - 6, y)]
    pygame.draw.polygon(surface, C.ORO, puntos)


# ─── Botón ────────────────────────────────────────────────────────────────────

class Boton:
    """
    Botón rectangular con estados: normal, hover, pulsado, deshabilitado.
    Soporta callback on_click y tecla de acceso rápido.
    """

    def __init__(
        self,
        rect: pygame.Rect,
        texto: str,
        on_click: Optional[Callable] = None,
        primario: bool = False,       # True = botón dorado destacado
        habilitado: bool = True,
    ):
        self.rect       = rect
        self.texto      = texto
        self.on_click   = on_click
        self.primario   = primario
        self.habilitado = habilitado
        self._hover     = False
        self._pulsado   = False
        self._fuente    = Fuente.cuerpo()

    def manejar_evento(self, evento: pygame.event.Event) -> bool:
        """Procesa eventos. Devuelve True si fue pulsado."""
        if not self.habilitado:
            return False
        if evento.type == pygame.MOUSEMOTION:
            self._hover = self.rect.collidepoint(evento.pos)
        elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            if self.rect.collidepoint(evento.pos):
                self._pulsado = True
        elif evento.type == pygame.MOUSEBUTTONUP and evento.button == 1:
            if self._pulsado and self.rect.collidepoint(evento.pos):
                self._pulsado = False
                if self.on_click:
                    self.on_click()
                return True
            self._pulsado = False
        return False

    def dibujar(self, surface: pygame.Surface):
        # Colores según estado
        if not self.habilitado:
            color_fondo  = C.FONDO_PANEL
            color_texto  = C.TEXTO_TENUE
            color_borde  = C.BORDE
        elif self.primario:
            if self._hover or self._pulsado:
                color_fondo = C.ORO
                color_texto = (10, 10, 14)
            else:
                color_fondo = (35, 30, 10)
                color_texto = C.ORO
            color_borde = C.ORO if not self._pulsado else C.ORO_CLARO
        else:
            if self._hover:
                color_fondo = C.FONDO_HOVER
                color_texto = C.TEXTO
            else:
                color_fondo = C.FONDO_PANEL
                color_texto = C.TEXTO_SEC
            color_borde = C.BORDE_ACTIVO if self._hover else C.BORDE

        grosor = G.GROSOR_ACTIVO if self._hover else G.GROSOR_BORDE
        dibujar_rect_redondeado(surface, color_fondo, self.rect,
                                 radio=G.RADIO_BOTON,
                                 borde=grosor, color_borde=color_borde)

        dibujar_texto(surface, self.texto, self._fuente, color_texto,
                      self.rect.centerx, self.rect.centery,
                      centrado=True, centrado_v=True)


# ─── Tarjeta de selección ─────────────────────────────────────────────────────

class TarjetaSeleccion:
    """
    Tarjeta clicable con título y descripción.
    Usada para elegir raza y clase del personaje.
    """

    def __init__(
        self,
        rect: pygame.Rect,
        titulo: str,
        descripcion: str,
        valor: str,
        on_select: Optional[Callable] = None,
    ):
        self.rect        = rect
        self.titulo      = titulo
        self.descripcion = descripcion
        self.valor       = valor
        self.on_select   = on_select
        self.seleccionada = False
        self._hover      = False
        self._fuente_titulo = Fuente.subtitulo()
        self._fuente_desc   = Fuente.pequeña()

    def manejar_evento(self, evento: pygame.event.Event) -> bool:
        if evento.type == pygame.MOUSEMOTION:
            self._hover = self.rect.collidepoint(evento.pos)
        elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            if self.rect.collidepoint(evento.pos):
                if self.on_select:
                    self.on_select(self.valor)
                return True
        return False

    def dibujar(self, surface: pygame.Surface):
        # Fondo
        if self.seleccionada:
            color_fondo = (28, 24, 8)
            color_borde = C.ORO
            grosor = G.GROSOR_ACTIVO
        elif self._hover:
            color_fondo = C.FONDO_HOVER
            color_borde = C.BORDE_ACTIVO
            grosor = G.GROSOR_ACTIVO
        else:
            color_fondo = C.FONDO_PANEL
            color_borde = C.BORDE
            grosor = G.GROSOR_BORDE

        dibujar_rect_redondeado(surface, color_fondo, self.rect,
                                 radio=G.RADIO_TARJETA,
                                 borde=grosor, color_borde=color_borde)

        # Indicador de selección
        if self.seleccionada:
            ind = pygame.Rect(self.rect.x + 8, self.rect.y + 8, 4, self.rect.height - 16)
            pygame.draw.rect(surface, C.ORO, ind, border_radius=2)

        # Título
        color_titulo = C.ORO if self.seleccionada else (C.TEXTO if self._hover else C.TEXTO_SEC)
        dibujar_texto(surface, self.titulo, self._fuente_titulo, color_titulo,
                      self.rect.x + 20, self.rect.y + 14)

        # Descripción con wrap manual
        palabras = self.descripcion.split()
        linea_actual = ""
        y_texto = self.rect.y + 40
        ancho_max = self.rect.width - 28

        for palabra in palabras:
            prueba = f"{linea_actual} {palabra}".strip()
            if self._fuente_desc.size(prueba)[0] <= ancho_max:
                linea_actual = prueba
            else:
                if linea_actual:
                    dibujar_texto(surface, linea_actual, self._fuente_desc,
                                  C.TEXTO_SEC, self.rect.x + 20, y_texto)
                    y_texto += 18
                linea_actual = palabra
        if linea_actual:
            dibujar_texto(surface, linea_actual, self._fuente_desc,
                          C.TEXTO_SEC, self.rect.x + 20, y_texto)


# ─── Input de texto ───────────────────────────────────────────────────────────

class InputTexto:
    """Campo de entrada de texto con cursor parpadeante."""

    def __init__(self, rect: pygame.Rect, placeholder: str = "", max_chars: int = 24):
        self.rect        = rect
        self.placeholder = placeholder
        self.max_chars   = max_chars
        self.texto       = ""
        self.activo      = False
        self._cursor_visible = True
        self._cursor_timer   = 0
        self._fuente = Fuente.cuerpo()

    def manejar_evento(self, evento: pygame.event.Event) -> bool:
        if evento.type == pygame.MOUSEBUTTONDOWN:
            self.activo = self.rect.collidepoint(evento.pos)
        elif evento.type == pygame.KEYDOWN and self.activo:
            if evento.key == pygame.K_BACKSPACE:
                self.texto = self.texto[:-1]
            elif evento.key not in (pygame.K_RETURN, pygame.K_TAB, pygame.K_ESCAPE):
                if len(self.texto) < self.max_chars:
                    self.texto += evento.unicode
            return True
        return False

    def actualizar(self, dt: float):
        """Actualiza el parpadeo del cursor. dt en segundos."""
        self._cursor_timer += dt
        if self._cursor_timer >= 0.5:
            self._cursor_visible = not self._cursor_visible
            self._cursor_timer = 0.0

    def dibujar(self, surface: pygame.Surface):
        color_borde = C.ORO if self.activo else C.BORDE
        grosor = G.GROSOR_ACTIVO if self.activo else G.GROSOR_BORDE
        dibujar_rect_redondeado(surface, C.FONDO_PANEL, self.rect,
                                 radio=G.RADIO_BOTON,
                                 borde=grosor, color_borde=color_borde)

        if self.texto:
            texto_mostrar = self.texto
            color_texto = C.TEXTO
        else:
            texto_mostrar = self.placeholder
            color_texto = C.TEXTO_TENUE

        tx = self.rect.x + G.PADDING_SM
        ty = self.rect.centery
        dibujar_texto(surface, texto_mostrar, self._fuente, color_texto,
                      tx, ty, centrado_v=True)

        # Cursor
        if self.activo and self._cursor_visible:
            ancho_texto = self._fuente.size(self.texto)[0]
            cx = tx + ancho_texto + 2
            cy = self.rect.centery
            pygame.draw.line(surface, C.ORO,
                             (cx, cy - 9), (cx, cy + 9), 1)


# ─── Barra de estadística ─────────────────────────────────────────────────────

class BarraStat:
    """Barra de progreso etiquetada — PV, XP, atributos."""

    def __init__(
        self,
        rect: pygame.Rect,
        etiqueta: str,
        valor: int,
        maximo: int,
        color: tuple = C.ORO,
    ):
        self.rect     = rect
        self.etiqueta = etiqueta
        self.valor    = valor
        self.maximo   = maximo
        self.color    = color
        self._fuente  = Fuente.pequeña()

    def dibujar(self, surface: pygame.Surface):
        # Etiqueta
        dibujar_texto(surface, self.etiqueta, self._fuente, C.TEXTO_SEC,
                      self.rect.x, self.rect.y, centrado_v=True)

        # Fondo de la barra
        barra_rect = pygame.Rect(self.rect.x + 80, self.rect.y,
                                  self.rect.width - 80 - 50, self.rect.height)
        dibujar_rect_redondeado(surface, C.BORDE, barra_rect, radio=2)

        # Relleno
        ratio = max(0.0, min(1.0, self.valor / max(1, self.maximo)))
        if ratio > 0:
            relleno = pygame.Rect(barra_rect.x, barra_rect.y,
                                   int(barra_rect.width * ratio), barra_rect.height)
            dibujar_rect_redondeado(surface, self.color, relleno, radio=2)

        # Valor numérico
        dibujar_texto(surface, f"{self.valor}/{self.maximo}", self._fuente,
                      C.TEXTO_SEC,
                      self.rect.right - 48, self.rect.y, centrado_v=True)
