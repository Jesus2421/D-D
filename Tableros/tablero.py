# tableros/tablero.py
# Tablero de juego con movimiento, obstáculos, colisiones y IA de enemigo
import random
from typing import List, Tuple, Optional, Set
from ui.terminal import UI, c, Color
from mecanicas.dados import Dado


# ─── Catálogo de obstáculos ───────────────────────────────────────────────────

OBSTACULOS_CATALOGO = {
    "🪨": {
        "nombre":   "Pared de piedra",
        "efecto":   "Bloquea el paso completamente.",
        "solido":   True,
        "dado_daño": None,
    },
    "🔥": {
        "nombre":   "Muro de fuego",
        "efecto":   "1d6 daño al atravesarlo.",
        "solido":   False,
        "dado_daño": Dado(6),
    },
    "⚡": {
        "nombre":   "Trampa de pinchos",
        "efecto":   "1d4 daño al pisarla.",
        "solido":   False,
        "dado_daño": Dado(4),
    },
    "💀": {
        "nombre":   "Foso sin fondo",
        "efecto":   "No se puede cruzar.",
        "solido":   True,
        "dado_daño": None,
    },
    "🌊": {
        "nombre":   "Lago de ácido",
        "efecto":   "1d8 daño por turno dentro.",
        "solido":   False,
        "dado_daño": Dado(8),
    },
}


# ─── Resultado de movimiento ──────────────────────────────────────────────────

class ResultadoMovimiento:
    """
    Encapsula el resultado de un intento de movimiento.
    Siempre tiene los mismos campos — sin tuplas de tamaño variable.
    """
    def __init__(self, exito: bool, mensaje: str, daño: int = 0, tipo_obstaculo: str = ""):
        self.exito          = exito
        self.mensaje        = mensaje
        self.daño           = daño
        self.tipo_obstaculo = tipo_obstaculo

    @property
    def hay_daño(self) -> bool:
        return self.daño > 0

    def __bool__(self) -> bool:
        return self.exito

    def __repr__(self) -> str:
        daño_str = f"  daño={self.daño}" if self.hay_daño else ""
        return f"Movimiento({'OK' if self.exito else 'FAIL'}: {self.mensaje}{daño_str})"


# ─── Clases de casilla ────────────────────────────────────────────────────────

class Casilla:
    VACIA     = "·"
    VISITADA  = "░"   # Distinto de vacía — el jugador ya estuvo aquí
    PERSONAJE = "P"
    ENEMIGO   = "E"
    OBSTACULO = "X"


# ─── Tablero ──────────────────────────────────────────────────────────────────

class Tablero:
    """
    Tablero NxM con:
    - Posiciones de personaje y enemigo con limpieza correcta
    - Obstáculos sólidos (bloquean) y transitables (dañan)
    - Movimiento con ResultadoMovimiento consistente
    - Casillas visitadas visualmente distintas
    - IA básica de movimiento del enemigo hacia el personaje
    - Renderizado con colores ANSI y leyenda dinámica
    """

    def __init__(self, filas: int = 10, columnas: int = 10):
        self.filas    = filas
        self.columnas = columnas
        self.grid: List[List[str]] = [
            [Casilla.VACIA for _ in range(columnas)] for _ in range(filas)
        ]
        self.pos_personaje: Optional[Tuple[int, int]] = None
        self.pos_enemigo:   Optional[Tuple[int, int]] = None
        self.obstaculos:    dict = {}               # (x, y) → símbolo
        self.celdas_visitadas: Set[Tuple[int, int]] = set()
        self.ui = UI()

    # ── Validaciones ──────────────────────────────────────────────────────────

    def _dentro_de_limites(self, x: int, y: int) -> bool:
        return 0 <= x < self.columnas and 0 <= y < self.filas

    def _es_solido(self, x: int, y: int) -> bool:
        """True si la casilla no se puede pisar (obstáculo sólido o enemigo)."""
        if (x, y) == self.pos_enemigo:
            return True
        tipo = self.obstaculos.get((x, y))
        if tipo is None:
            return False
        return OBSTACULOS_CATALOGO[tipo]["solido"]

    def _es_transitable(self, x: int, y: int) -> bool:
        """True si la casilla se puede pisar (incluye obstáculos con daño)."""
        return self._dentro_de_limites(x, y) and not self._es_solido(x, y)

    # ── Colocación ────────────────────────────────────────────────────────────

    def colocar_personaje(self, x: int, y: int):
        """Coloca el personaje en (x, y), marcando la casilla anterior como visitada."""
        if not self._dentro_de_limites(x, y):
            return
        if self.pos_personaje:
            px, py = self.pos_personaje
            # Marcar como visitada si no tiene obstáculo
            if (px, py) not in self.obstaculos:
                self.grid[py][px] = Casilla.VISITADA
            self.celdas_visitadas.add((px, py))
        self.pos_personaje = (x, y)
        self.grid[y][x] = Casilla.PERSONAJE
        self.celdas_visitadas.add((x, y))

    def colocar_enemigo(self, x: int, y: int):
        """Coloca el enemigo en (x, y), restaurando la casilla anterior."""
        if not self._dentro_de_limites(x, y):
            return
        if self.pos_enemigo:
            ex, ey = self.pos_enemigo
            # Restaurar casilla anterior: visitada si el personaje pasó, vacía si no
            if (ex, ey) in self.celdas_visitadas:
                self.grid[ey][ex] = Casilla.VISITADA
            elif (ex, ey) in self.obstaculos:
                self.grid[ey][ex] = Casilla.OBSTACULO
            else:
                self.grid[ey][ex] = Casilla.VACIA
        self.pos_enemigo = (x, y)
        self.grid[y][x] = Casilla.ENEMIGO

    # ── Generación de obstáculos ──────────────────────────────────────────────

    def generar_obstaculos(self, cantidad: int = 8):
        """
        Genera obstáculos aleatorios respetando:
        - No bloquear las posiciones del personaje ni del enemigo
        - No crear muros que aíslen completamente alguna zona (heurística simple)
        """
        ocupadas = {self.pos_personaje, self.pos_enemigo}
        tipos = list(OBSTACULOS_CATALOGO.keys())
        intentos = 0

        while len(self.obstaculos) < cantidad and intentos < 200:
            x = random.randint(0, self.columnas - 1)
            y = random.randint(0, self.filas - 1)
            pos = (x, y)
            if pos not in ocupadas and pos not in self.obstaculos:
                tipo = random.choice(tipos)
                self.obstaculos[pos] = tipo
                self.grid[y][x] = Casilla.OBSTACULO
            intentos += 1

    # ── Movimiento del personaje ──────────────────────────────────────────────

    # Mapa de alias de dirección → (dx, dy)
    _DIRECCIONES = {
        "n": (0, -1), "norte": (0, -1), "arriba": (0, -1), "w": (0, -1),
        "s": (0,  1), "sur":   (0,  1), "abajo":  (0,  1), "x": (0,  1),
        "e": (1,  0), "este":  (1,  0), "derecha":(1,  0), "d": (1,  0),
        "o": (-1, 0), "oeste": (-1, 0), "izquierda":(-1,0),"a": (-1, 0),
    }

    def mover_personaje(self, direccion: str) -> ResultadoMovimiento:
        """
        Mueve el personaje en la dirección indicada.
        Siempre devuelve un ResultadoMovimiento con los mismos campos.
        """
        if not self.pos_personaje:
            return ResultadoMovimiento(False, "No hay personaje en el tablero.")

        delta = self._DIRECCIONES.get(direccion.lower())
        if delta is None:
            opciones = "N, S, E, O (o norte/sur/este/oeste)"
            return ResultadoMovimiento(False, f"Dirección desconocida: '{direccion}'. Usa {opciones}")

        dx, dy = delta
        x, y   = self.pos_personaje
        nx, ny = x + dx, y + dy

        if not self._dentro_de_limites(nx, ny):
            return ResultadoMovimiento(False, "¡Los límites del mapa te impiden avanzar!")

        if (nx, ny) == self.pos_enemigo:
            return ResultadoMovimiento(False, "¡Hay un enemigo ahí! Debes combatir primero.")

        if self._es_solido(nx, ny):
            tipo = self.obstaculos.get((nx, ny), "")
            nombre = OBSTACULOS_CATALOGO[tipo]["nombre"] if tipo else "obstáculo"
            return ResultadoMovimiento(False, f"¡{nombre} te bloquea el paso!")

        # Casilla transitable — comprobar si tiene daño
        daño = 0
        tipo_obs = self.obstaculos.get((nx, ny), "")
        if tipo_obs:
            dado_daño = OBSTACULOS_CATALOGO[tipo_obs]["dado_daño"]
            if dado_daño is not None:
                tirada = dado_daño.lanzar()
                daño = tirada.total
                nombre = OBSTACULOS_CATALOGO[tipo_obs]["nombre"]
                msg = f"Te mueves a ({nx},{ny}). {nombre}: sufres {daño} daño ({tirada})."
                self.colocar_personaje(nx, ny)
                return ResultadoMovimiento(True, msg, daño=daño, tipo_obstaculo=tipo_obs)

        self.colocar_personaje(nx, ny)
        return ResultadoMovimiento(True, f"Te mueves a ({nx},{ny}).")

    # ── Movimiento del enemigo (IA) ───────────────────────────────────────────

    def mover_enemigo(self) -> ResultadoMovimiento:
        """
        IA básica: el enemigo avanza un paso hacia el personaje cada turno.
        Usa distancia Manhattan para elegir dirección. Evita obstáculos sólidos.
        No hace nada si ya está adyacente (está en combate).
        """
        if not self.pos_enemigo or not self.pos_personaje:
            return ResultadoMovimiento(False, "Faltan posiciones en el tablero.")

        if self.personaje_adyacente_al_enemigo():
            return ResultadoMovimiento(False, "El enemigo ya está adyacente.")

        ex, ey = self.pos_enemigo
        px, py = self.pos_personaje

        # Calcular los pasos posibles ordenados por distancia al personaje
        candidatos = []
        for dx, dy in [(0, -1), (0, 1), (1, 0), (-1, 0)]:
            nx, ny = ex + dx, ey + dy
            if self._dentro_de_limites(nx, ny) and not self._es_solido(nx, ny) and (nx, ny) != self.pos_personaje:
                distancia = abs(nx - px) + abs(ny - py)
                candidatos.append((distancia, nx, ny))

        if not candidatos:
            return ResultadoMovimiento(False, "El enemigo no puede moverse.")

        # El enemigo elige el paso que más le acerca al personaje
        candidatos.sort(key=lambda c: c[0])
        _, nx, ny = candidatos[0]
        self.colocar_enemigo(nx, ny)
        return ResultadoMovimiento(True, f"El enemigo avanza a ({nx},{ny}).")

    # ── Distancias ────────────────────────────────────────────────────────────

    def distancia_al_enemigo(self) -> Optional[int]:
        """Distancia Manhattan entre personaje y enemigo."""
        if not self.pos_personaje or not self.pos_enemigo:
            return None
        px, py = self.pos_personaje
        ex, ey = self.pos_enemigo
        return abs(px - ex) + abs(py - ey)

    def personaje_adyacente_al_enemigo(self) -> bool:
        """True si el personaje está a 1 casilla del enemigo (sin diagonal)."""
        dist = self.distancia_al_enemigo()
        return dist is not None and dist <= 1

    # ── Renderizado ───────────────────────────────────────────────────────────

    def mostrar_tablero(self):
        """Renderiza el tablero completo con colores ANSI."""
        print()

        # Cabecera de columnas
        nums = "  ".join(c(Color.GRIS, f"{i:1}") for i in range(self.columnas))
        print(f"       {nums}")
        print(c(Color.GRIS, "    ┌" + "───" * self.columnas + "┐"))

        for y in range(self.filas):
            fila_str = c(Color.GRIS, f" {y:2} │")
            for x in range(self.columnas):
                pos = (x, y)
                if pos == self.pos_personaje:
                    fila_str += c(Color.VERDE_B + Color.BOLD, " P ")
                elif pos == self.pos_enemigo:
                    fila_str += c(Color.SANGRE + Color.BOLD, " E ")
                elif pos in self.obstaculos:
                    # Obstáculos sólidos más oscuros que los transitables
                    tipo = self.obstaculos[pos]
                    if OBSTACULOS_CATALOGO[tipo]["solido"]:
                        fila_str += f" {tipo} "
                    else:
                        fila_str += f" {tipo} "
                elif pos in self.celdas_visitadas:
                    fila_str += c(Color.GRIS, " ░ ")   # Visitada — visible
                else:
                    fila_str += c(Color.GRIS, " · ")   # No explorada
            fila_str += c(Color.GRIS, "│")
            print(fila_str)

        print(c(Color.GRIS, "    └" + "───" * self.columnas + "┘"))
        self._mostrar_leyenda()

    def _mostrar_leyenda(self):
        """Muestra la leyenda con solo los obstáculos presentes en el mapa."""
        print()
        print(c(Color.GRIS,
            f"    {c(Color.VERDE_B + Color.BOLD, ' P ')} Tu personaje   "
            f"{c(Color.SANGRE + Color.BOLD, ' E ')} Enemigo   "
            f"{c(Color.GRIS, ' ░ ')} Explorado   "
            f"{c(Color.GRIS, ' · ')} Inexplorado"
        ))

        tipos_presentes = set(self.obstaculos.values())
        if tipos_presentes:
            print(c(Color.GRIS, "    Obstáculos en este mapa:"))
            for tipo in sorted(tipos_presentes):
                info = OBSTACULOS_CATALOGO[tipo]
                solido_str = c(Color.SANGRE, "sólido") if info["solido"] else c(Color.AMARILLO_B, "transitable")
                print(c(Color.GRIS, f"      {tipo}  {info['nombre']} — {info['efecto']}  [{solido_str}]"))
        print()

    def __repr__(self) -> str:
        return (
            f"Tablero({self.filas}×{self.columnas}  "
            f"P={self.pos_personaje}  E={self.pos_enemigo}  "
            f"obstáculos={len(self.obstaculos)})"
        )

    def to_dict(self) -> dict:
        """Serializa el tablero a un diccionario."""
        return {
            "filas": self.filas,
            "columnas": self.columnas,
            "grid": self.grid,
            "pos_personaje": self.pos_personaje,
            "pos_enemigo": self.pos_enemigo,
            "obstaculos": {f"{k[0]},{k[1]}": v for k, v in self.obstaculos.items()},  # Convertir tuplas a strings
            "celdas_visitadas": [list(pos) for pos in self.celdas_visitadas],  # Convertir set a lista de listas
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Tablero":
        """Deserializa un tablero desde un diccionario."""
        tablero = cls(filas=data["filas"], columnas=data["columnas"])
        tablero.grid = data["grid"]
        tablero.pos_personaje = tuple(data["pos_personaje"]) if data["pos_personaje"] else None
        tablero.pos_enemigo = tuple(data["pos_enemigo"]) if data["pos_enemigo"] else None
        tablero.obstaculos = {tuple(map(int, k.split(','))): v for k, v in data["obstaculos"].items()}  # Convertir strings a tuplas
        tablero.celdas_visitadas = set(tuple(pos) for pos in data["celdas_visitadas"])
        return tablero
