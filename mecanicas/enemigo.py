# mecanicas/enemigo.py
# Enemigos con stats completos D&D 5e
import random
from dataclasses import dataclass, field
from typing import List, Dict, Tuple

from mecanicas.dados import d20, modificador, signo, lanzar_dados


@dataclass
class Enemigo:
    nombre: str
    tipo: str           # "bestia", "muerto_viviente", "humanoide", etc.
    nivel_desafio: float

    # Atributos
    fuerza: int = 10
    destreza: int = 10
    constitucion: int = 10

    # Stats de combate
    vida_maxima: int = 10
    vida_actual: int = field(init=False)
    clase_armadura: int = 10
    bonus_ataque: int = 2
    dado_daño_caras: int = 6
    dados_daño: int = 1
    mod_daño: int = 0

    # Descripción y rasgos especiales
    descripcion: str = ""
    rasgos: List[str] = field(default_factory=list)
    recompensa_xp: int = 0

    def __post_init__(self):
        self.vida_actual = self.vida_maxima

    @property
    def esta_vivo(self) -> bool:
        return self.vida_actual > 0

    def recibir_daño(self, cantidad: int) -> int:
        daño_real = min(cantidad, self.vida_actual)
        self.vida_actual -= daño_real
        return daño_real

    def tirar_ataque(self, desventaja: bool = False):
        """
        Tirada de ataque del enemigo.
        Devuelve ResultadoTirada con .es_critico, .es_fallo_critico y .total.
        """
        from mecanicas.dados import Dado
        dado = Dado(20).con_modificador(self.bonus_ataque)
        if desventaja:
            dado.con_desventaja()
        return dado.lanzar()

    def tirar_daño(self, critico: bool = False):
        """
        Tirada de daño del enemigo.
        Devuelve ResultadoTirada con .dados y .total.
        """
        from mecanicas.dados import Dado
        cantidad = self.dados_daño * 2 if critico else self.dados_daño
        dado = Dado(self.dado_daño_caras).con_modificador(self.mod_daño)
        resultado = dado.lanzar_multiples(cantidad)
        resultado.total = max(1, resultado.total)
        return resultado

    def barra_vida(self, ancho: int = 20) -> str:
        ratio = self.vida_actual / max(1, self.vida_maxima)
        llenos = int(ratio * ancho)
        vacios = ancho - llenos
        return f"[{'█' * llenos}{'░' * vacios}] {self.vida_actual}/{self.vida_maxima}"

    def __str__(self) -> str:
        return (
            f"{self.nombre} (ND {self.nivel_desafio}) — "
            f"PV {self.vida_actual}/{self.vida_maxima}  CA {self.clase_armadura}"
        )


# ─── Catálogo de enemigos ─────────────────────────────────────────────────────

CATALOGO_ENEMIGOS: Dict[str, dict] = {
    "Goblin": {
        "tipo": "humanoide",
        "nivel_desafio": 0.25,
        "fuerza": 8, "destreza": 14, "constitucion": 10,
        "vida_maxima": 7,
        "clase_armadura": 15,
        "bonus_ataque": 4,
        "dado_daño_caras": 6, "dados_daño": 1, "mod_daño": 2,
        "descripcion": "Una criatura pequeña y astuta, vestida con cuero remendado.",
        "rasgos": ["Huida astuta", "Emboscada"],
        "recompensa_xp": 50,
    },
    "Orco": {
        "tipo": "humanoide",
        "nivel_desafio": 0.5,
        "fuerza": 16, "destreza": 12, "constitucion": 16,
        "vida_maxima": 15,
        "clase_armadura": 13,
        "bonus_ataque": 5,
        "dado_daño_caras": 8,  "dados_daño": 1, "mod_daño": 2,
        "descripcion": "Un guerrero brutal de piel verdosa y colmillos prominentes.",
        "rasgos": ["Agresivo", "Resistencia implacable"],
        "recompensa_xp": 100,
    },
    "Troll": {
        "tipo": "gigante",
        "nivel_desafio": 5,
        "fuerza": 18, "destreza": 13, "constitucion": 20,
        "vida_maxima": 84,
        "clase_armadura": 15,
        "bonus_ataque": 7,
        "dado_daño_caras": 8, "dados_daño": 2, "mod_daño": 4,
        "descripcion": "Una bestia enorme cuya carne se regenera ante tus ojos.",
        "rasgos": ["Regeneración (10 PV/turno)", "Olfato agudo"],
        "recompensa_xp": 1800,
    },
    "Esqueleto": {
        "tipo": "muerto_viviente",
        "nivel_desafio": 0.25,
        "fuerza": 10, "destreza": 14, "constitucion": 15,
        "vida_maxima": 13,
        "clase_armadura": 13,
        "bonus_ataque": 4,
        "dado_daño_caras": 6, "dados_daño": 1, "mod_daño": 2,
        "descripcion": "Un esqueleto animado por magia oscura, sus huesos crujen con cada movimiento.",
        "rasgos": ["Vulnerable a contundente", "Inmune a veneno"],
        "recompensa_xp": 50,
    },
    "Zombi": {
        "tipo": "muerto_viviente",
        "nivel_desafio": 0.25,
        "fuerza": 13, "destreza": 6, "constitucion": 16,
        "vida_maxima": 22,
        "clase_armadura": 8,
        "bonus_ataque": 3,
        "dado_daño_caras": 6, "dados_daño": 1, "mod_daño": 1,
        "descripcion": "Un cadáver reanimado que avanza lentamente pero sin descanso.",
        "rasgos": ["Resistencia no-muerto (tirada CD 5 con 1 PV)", "Inmune a veneno"],
        "recompensa_xp": 50,
    },
}


def generar_enemigo(nombre: str) -> Enemigo:
    """
    Genera un enemigo del catálogo.
    Si no se especifica nombre, elige uno aleatorio.
    """
    if nombre is None or nombre not in CATALOGO_ENEMIGOS:
        nombre = random.choice(list(CATALOGO_ENEMIGOS.keys()))

    data = CATALOGO_ENEMIGOS[nombre].copy()
    return Enemigo(nombre=nombre, **data)


def generar_enemigo_por_nivel(nivel_personaje: int) -> Enemigo:
    """
    Genera un enemigo apropiado para el nivel del personaje.
    Tabla de ND máximo por nivel para un combate justo (tasa victoria ~65-75%):
      Nv 1-2  → ND <= 0.25  (solo Goblin, Esqueleto, Zombi)
      Nv 3-4  → ND <= 0.5   (añade Orco)
      Nv 5+   → ND <= nivel  (acceso completo)
    """
    if nivel_personaje <= 2:
        nd_max = 0.25
    elif nivel_personaje <= 4:
        nd_max = 0.5
    else:
        nd_max = float(nivel_personaje)

    candidatos = [
        nombre for nombre, data in CATALOGO_ENEMIGOS.items()
        if data["nivel_desafio"] <= nd_max
    ]
    if not candidatos:
        candidatos = ["Goblin"]
    nombre = random.choice(candidatos)
    return generar_enemigo(nombre)
