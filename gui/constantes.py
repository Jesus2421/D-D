# gui/constantes.py
# Paleta, tipografía y medidas de la interfaz gráfica
import pygame

# ─── Resolución ───────────────────────────────────────────────────────────────

ANCHO  = 1280
ALTO   = 720
TITULO = "Dungeons & Dragons 5e"
FPS    = 60

# ─── Paleta minimalista oscura con acento dorado ──────────────────────────────

class C:
    # Fondos
    FONDO         = (10,  10,  14)   # Negro casi puro
    FONDO_PANEL   = (18,  18,  24)   # Paneles elevados
    FONDO_HOVER   = (28,  28,  36)   # Estado hover de botones

    # Acento dorado
    ORO           = (212, 175,  55)  # Dorado principal
    ORO_CLARO     = (240, 210, 100)  # Dorado brillante (hover)
    ORO_OSCURO    = (140, 110,  30)  # Dorado apagado (deshabilitado)

    # Texto
    TEXTO         = (220, 218, 210)  # Blanco cálido
    TEXTO_SEC     = (130, 128, 120)  # Gris cálido — descripciones
    TEXTO_TENUE   = ( 60,  58,  52)  # Casi invisible — decorativo

    # Semánticos
    VERDE         = ( 80, 180, 100)  # Éxito / vida
    ROJO          = (190,  60,  50)  # Daño / peligro
    AZUL          = ( 70, 130, 190)  # Info / magia
    AMARILLO      = (210, 170,  50)  # Alerta / XP

    # Bordes
    BORDE         = ( 45,  43,  38)  # Borde estándar
    BORDE_ACTIVO  = (212, 175,  55)  # Borde seleccionado (= ORO)

    # Transparencias (para surfaces con alpha)
    OVERLAY       = ( 10,  10,  14, 200)


# ─── Tipografía ───────────────────────────────────────────────────────────────
# Pygame usa fuentes del sistema o archivos .ttf
# Usamos fuentes del sistema con fallbacks seguros

class Fuente:
    _cache: dict = {}

    @staticmethod
    def get(nombre: str, tamaño: int, negrita: bool = False) -> pygame.font.Font:
        clave = (nombre, tamaño, negrita)
        if clave not in Fuente._cache:
            try:
                Fuente._cache[clave] = pygame.font.SysFont(nombre, tamaño, bold=negrita)
            except Exception:
                Fuente._cache[clave] = pygame.font.Font(None, tamaño)
        return Fuente._cache[clave]

    # Fuentes predefinidas del juego
    # Títulos grandes — serif para fantasía
    @staticmethod
    def titulo_grande() -> pygame.font.Font:
        for nombre in ["georgia", "palatino linotype", "times new roman", "serif"]:
            f = pygame.font.match_font(nombre, bold=True)
            if f:
                return pygame.font.Font(f, 64)
        return pygame.font.Font(None, 64)

    @staticmethod
    def titulo() -> pygame.font.Font:
        for nombre in ["georgia", "palatino linotype", "times new roman"]:
            f = pygame.font.match_font(nombre, bold=True)
            if f:
                return pygame.font.Font(f, 40)
        return pygame.font.Font(None, 40)

    @staticmethod
    def subtitulo() -> pygame.font.Font:
        for nombre in ["georgia", "palatino linotype"]:
            f = pygame.font.match_font(nombre)
            if f:
                return pygame.font.Font(f, 24)
        return pygame.font.Font(None, 24)

    @staticmethod
    def cuerpo() -> pygame.font.Font:
        for nombre in ["segoe ui", "calibri", "helvetica", "arial"]:
            f = pygame.font.match_font(nombre)
            if f:
                return pygame.font.Font(f, 18)
        return pygame.font.Font(None, 18)

    @staticmethod
    def pequeña() -> pygame.font.Font:
        for nombre in ["segoe ui", "calibri", "helvetica"]:
            f = pygame.font.match_font(nombre)
            if f:
                return pygame.font.Font(f, 14)
        return pygame.font.Font(None, 14)

    @staticmethod
    def mono() -> pygame.font.Font:
        for nombre in ["consolas", "courier new", "lucida console", "monospace"]:
            f = pygame.font.match_font(nombre)
            if f:
                return pygame.font.Font(f, 16)
        return pygame.font.Font(None, 16)


# ─── Geometría ────────────────────────────────────────────────────────────────

class G:
    RADIO_BOTON    = 4    # Border radius de botones
    RADIO_PANEL    = 8    # Border radius de paneles
    RADIO_TARJETA  = 6    # Border radius de tarjetas de selección
    PADDING        = 20   # Padding estándar
    PADDING_SM     = 12   # Padding pequeño
    GROSOR_BORDE   = 1    # Grosor de bordes estándar
    GROSOR_ACTIVO  = 2    # Grosor de borde seleccionado
