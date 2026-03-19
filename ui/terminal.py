# ui/terminal.py
# Interfaz de terminal con estética RPG oscura — colores ANSI, bordes, efectos
import os
import sys
import time
from typing import Optional


# ─── Detección de soporte ANSI ────────────────────────────────────────────────

def _detectar_ansi() -> bool:
    """
    Detecta soporte de color ANSI de forma robusta.
    Cubre: Unix/Linux/Mac, Windows Terminal, VSCode, PyCharm, NO_COLOR.
    """
    # Respeto explícito a NO_COLOR (https://no-color.org)
    if os.environ.get("NO_COLOR"):
        return False
    # Forzar color si el entorno lo indica
    if os.environ.get("FORCE_COLOR"):
        return True
    # Windows: ConEmu, Windows Terminal, VSCode tienen TERM o WT_SESSION
    if os.name == "nt":
        return bool(
            os.environ.get("WT_SESSION")       # Windows Terminal
            or os.environ.get("TERM_PROGRAM")  # VSCode integrated terminal
            or os.environ.get("ANSICON")       # ConEmu / ANSICON
            or os.environ.get("ConEmuANSI")
        )
    # Unix: isatty es suficiente
    return hasattr(sys.stdout, "isatty") and sys.stdout.isatty()


ANSI_OK = _detectar_ansi()
ANCHO   = 72   # Ancho interno del contenido (sin bordes ni margen)


# ─── Clase Color ──────────────────────────────────────────────────────────────

class Color:
    """Códigos de escape ANSI centralizados."""
    RESET     = "\033[0m"
    BOLD      = "\033[1m"
    DIM       = "\033[2m"
    ITALIC    = "\033[3m"
    UNDERLINE = "\033[4m"

    # Colores estándar
    NEGRO    = "\033[30m"
    ROJO     = "\033[31m"
    VERDE    = "\033[32m"
    AMARILLO = "\033[33m"
    AZUL     = "\033[34m"
    MAGENTA  = "\033[35m"
    CIAN     = "\033[36m"
    BLANCO   = "\033[37m"

    # Colores brillantes
    ROJO_B     = "\033[91m"
    VERDE_B    = "\033[92m"
    AMARILLO_B = "\033[93m"
    AZUL_B     = "\033[94m"
    MAGENTA_B  = "\033[95m"
    CIAN_B     = "\033[96m"
    BLANCO_B   = "\033[97m"

    # Fondos
    BG_NEGRO = "\033[40m"
    BG_ROJO  = "\033[41m"
    BG_VERDE = "\033[42m"

    # 256-color (más expresivos)
    ORO    = "\033[38;5;220m"
    NARANJA= "\033[38;5;208m"
    MORADO = "\033[38;5;135m"
    GRIS   = "\033[38;5;240m"
    SANGRE = "\033[38;5;124m"
    HUESO  = "\033[38;5;230m"


# ─── Función c() con anidamiento seguro ──────────────────────────────────────

def c(codigo: str, texto: str) -> str:
    """
    Aplica un código ANSI a texto de forma segura.
    - Si ANSI no está disponible, devuelve el texto sin modificar.
    - Maneja anidamiento: restaura el código padre tras el reset interior.
      Ejemplo: c(ORO, f"hola {c(VERDE, 'mundo')} adiós")
               → ORO + "hola " + VERDE + "mundo" + RESET + ORO + " adiós" + RESET
    """
    if not ANSI_OK:
        return texto
    # Si el texto ya contiene resets, reactivamos el color padre tras cada uno
    texto_seguro = texto.replace(Color.RESET, Color.RESET + codigo)
    return f"{codigo}{texto_seguro}{Color.RESET}"


# ─── Banner ASCII ─────────────────────────────────────────────────────────────

BANNER = r"""
  ██████╗ ██╗   ██╗███╗   ██╗ ██████╗ ███████╗ ██████╗ ███╗   ██╗███████╗
  ██╔══██╗██║   ██║████╗  ██║██╔════╝ ██╔════╝██╔═══██╗████╗  ██║██╔════╝
  ██║  ██║██║   ██║██╔██╗ ██║██║  ███╗█████╗  ██║   ██║██╔██╗ ██║███████╗
  ██║  ██║██║   ██║██║╚██╗██║██║   ██║██╔══╝  ██║   ██║██║╚██╗██║╚════██║
  ██████╔╝╚██████╔╝██║ ╚████║╚██████╔╝███████╗╚██████╔╝██║ ╚████║███████║
  ╚═════╝  ╚═════╝ ╚═╝  ╚═══╝ ╚═════╝ ╚══════╝ ╚═════╝ ╚═╝  ╚═══╝╚══════╝
                              & DRAGONS  ·  5e  ·  terminal edition
"""


# ─── Clase UI ─────────────────────────────────────────────────────────────────

class UI:
    """
    Capa de presentación de la terminal.
    Centraliza todos los colores, bordes y efectos del juego.
    Ningún otro módulo imprime directamente — todo pasa por aquí.
    """

    MARGEN = "  "   # Sangría izquierda uniforme en toda la UI

    # ── Pantalla ──────────────────────────────────────────────────────────────

    def limpiar(self):
        os.system("cls" if os.name == "nt" else "clear")

    def banner(self, rapido: bool = False):
        """
        Muestra el banner ASCII del juego.
        rapido=True omite el efecto de aparición línea a línea.
        """
        self.limpiar()
        for linea in BANNER.split("\n"):
            print(c(Color.ORO + Color.BOLD, linea))
            if not rapido:
                time.sleep(0.03)
        print()

    # ── Estructura visual ─────────────────────────────────────────────────────

    def titulo(self, texto: str):
        """
        Caja doble centrada con el título.
        Si el texto supera ANCHO, la caja se expande automáticamente.
        """
        ancho = max(ANCHO, len(texto) + 4)
        borde = "═" * ancho
        interior = texto.center(ancho - 2)
        print()
        print(c(Color.ORO, f"{self.MARGEN}╔{borde}╗"))
        print(c(Color.ORO, f"{self.MARGEN}║ {c(Color.BLANCO_B + Color.BOLD, interior)} ║"))
        print(c(Color.ORO, f"{self.MARGEN}╚{borde}╝"))
        print()

    def subtitulo(self, texto: str):
        """Línea de sección con relleno hasta ANCHO."""
        relleno = "─" * max(0, ANCHO - len(texto) - 4)
        print()
        print(c(Color.ORO, f"{self.MARGEN}── {c(Color.AMARILLO_B, texto)} {relleno}"))

    def separador(self, char: str = "─"):
        """Línea horizontal de separación."""
        print(c(Color.GRIS, f"{self.MARGEN}{char * ANCHO}"))

    # ── Mensajes ──────────────────────────────────────────────────────────────

    def log(self, mensaje: str = ""):
        """Mensaje neutro estándar."""
        print(f"{self.MARGEN}{mensaje}")

    def exito(self, mensaje: str):
        """Resultado positivo — verde brillante."""
        print(c(Color.VERDE_B, f"{self.MARGEN}{mensaje}"))

    def alerta(self, mensaje: str):
        """Advertencia o daño recibido — amarillo brillante."""
        print(c(Color.AMARILLO_B, f"{self.MARGEN}{mensaje}"))

    def error(self, mensaje: str):
        """Error crítico o muerte — rojo sangre en negrita."""
        print(c(Color.SANGRE + Color.BOLD, f"{self.MARGEN}{mensaje}"))

    def combate(self, mensaje: str):
        """
        Línea de log de combate — naranja, con sangría adicional.
        Diferenciado visualmente del log normal.
        """
        print(c(Color.NARANJA, f"{self.MARGEN}  ⚔  {mensaje}"))

    def dado(self, mensaje: str):
        """Resultado de tirada de dado — cian, para destacar los números."""
        print(c(Color.CIAN_B, f"{self.MARGEN}  🎲 {mensaje}"))

    # ── Barra de progreso genérica ────────────────────────────────────────────

    def barra_progreso(
        self,
        actual: int,
        maximo: int,
        ancho: int = 20,
        color_lleno: str = Color.VERDE_B,
        color_vacio: str = Color.GRIS,
        etiqueta: str = "",
    ) -> str:
        """
        Genera una barra de progreso coloreada.
        Devuelve la cadena lista para imprimir — no imprime directamente.

        Uso:
            ui.log(ui.barra_progreso(p.vida_actual, p.vida_maxima,
                                     color_lleno=Color.SANGRE, etiqueta="PV"))
        """
        ratio  = max(0.0, min(1.0, actual / max(1, maximo)))
        llenos = int(ratio * ancho)
        vacios = ancho - llenos
        barra  = c(color_lleno, "█" * llenos) + c(color_vacio, "░" * vacios)
        sufijo = f" {actual}/{maximo}"
        if etiqueta:
            sufijo = f" {etiqueta} {actual}/{maximo}"
        return f"[{barra}]{sufijo}"

    # ── Menú de opciones ──────────────────────────────────────────────────────

    def opcion(self, numero: int, nombre: str, descripcion: str = ""):
        """
        Línea de opción de menú con número en oro, nombre en blanco
        y descripción en gris.
        """
        num_str  = c(Color.ORO + Color.BOLD, f"[{numero}]")
        nom_str  = c(Color.BLANCO_B, nombre)
        desc_str = c(Color.GRIS, f" — {descripcion}") if descripcion else ""
        print(f"{self.MARGEN}  {num_str} {nom_str}{desc_str}")

    # ── Entrada del jugador ───────────────────────────────────────────────────

    def pedir_texto(self, prompt: str) -> str:
        """
        Pide una cadena de texto no vacía.
        Repite hasta obtener entrada válida.
        """
        flecha = c(Color.ORO, f"{self.MARGEN}▶ ")
        valor = ""
        while not valor.strip():
            valor = input(f"{flecha}{prompt}: ").strip()
            if not valor.strip():
                print(c(Color.ROJO_B, f"{self.MARGEN}  El campo no puede estar vacío."))
        return valor

    def pedir_opcion(self, max_opcion: int, min_opcion: int = 1) -> int:
        """
        Pide un número entero en el rango [min_opcion, max_opcion].
        Repite con mensaje de error claro hasta obtener entrada válida.
        """
        flecha = c(Color.ORO, f"{self.MARGEN}▶ ")
        while True:
            try:
                entrada = input(f"{flecha}Elige ({min_opcion}-{max_opcion}): ").strip()
                valor = int(entrada)
                if min_opcion <= valor <= max_opcion:
                    return valor
                print(c(Color.ROJO_B,
                    f"{self.MARGEN}  Opción fuera de rango. "
                    f"Introduce un número entre {min_opcion} y {max_opcion}."))
            except ValueError:
                print(c(Color.ROJO_B,
                    f"{self.MARGEN}  Entrada inválida — introduce solo el número."))

    def confirmar(self, pregunta: str, default: Optional[bool] = None) -> bool:
        """
        Pregunta de sí/no con:
        - Retroalimentación explícita si la entrada no es reconocida
        - Valor por defecto opcional (None = sin defecto, obliga a elegir)
        """
        flecha  = c(Color.ORO, f"{self.MARGEN}▶ ")
        hint    = "(s/n)"
        if default is True:
            hint = "(S/n)"
        elif default is False:
            hint = "(s/N)"

        while True:
            respuesta = input(f"{flecha}{pregunta} {hint}: ").strip().lower()
            if respuesta in ("s", "si", "sí", "y", "yes"):
                return True
            if respuesta in ("n", "no"):
                return False
            if respuesta == "" and default is not None:
                return default
            print(c(Color.ROJO_B,
                f"{self.MARGEN}  Responde 's' para sí o 'n' para no."))

    def esperar(self, mensaje: str = "Pulsa ENTER para continuar..."):
        """Pausa hasta que el jugador pulse ENTER."""
        input(c(Color.GRIS, f"\n{self.MARGEN}{mensaje}"))

    # ── Efectos ───────────────────────────────────────────────────────────────

    def efecto_escritura(self, texto: str, delay: float = 0.025, margen: bool = True):
        """
        Imprime texto letra a letra para efecto dramático de narración.
        margen=True aplica la sangría estándar del resto de la UI.
        """
        if margen:
            print(self.MARGEN, end="", flush=True)
        for char in texto:
            print(char, end="", flush=True)
            time.sleep(delay)
        print()

    def efecto_parpadeo(self, texto: str, veces: int = 3, delay: float = 0.3):
        """
        Hace parpadear un texto N veces. Útil para mensajes de victoria/derrota.
        """
        for i in range(veces):
            color = Color.ORO + Color.BOLD if i % 2 == 0 else Color.AMARILLO_B
            print(f"\r{c(color, f'{self.MARGEN}{texto}')}", end="", flush=True)
            time.sleep(delay)
        print()
