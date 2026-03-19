# mecanicas/personaje.py
# Clase Personaje con atributos, stats derivados y acciones D&D 5e
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional
import json
import os

from mecanicas.dados import (
    generar_atributo_4d6, modificador, signo, d20, d6, d8, d10, d12, lanzar_dados
)

# Alias de tipo para anotaciones internas
Tuple_like = tuple


# ─── Datos de razas ───────────────────────────────────────────────────────────

RAZAS: Dict[str, Dict] = {
    "Humano": {
        "descripcion": "Versátiles y ambiciosos. +1 a todos los atributos.",
        "bonus_atributos": {"Fuerza": 1, "Destreza": 1, "Constitución": 1,
                            "Inteligencia": 1, "Sabiduría": 1, "Carisma": 1},
        "velocidad": 30,
        "rasgos": ["Versátil"],
    },
    "Elfo": {
        "descripcion": "Gráciles y longevos. +2 Destreza, visión en la oscuridad.",
        "bonus_atributos": {"Destreza": 2},
        "velocidad": 35,
        "rasgos": ["Sentidos agudos", "Linaje feérico", "Trance"],
    },
    "Enano": {
        "descripcion": "Resistentes y testarudos. +2 Constitución, resistencia a venenos.",
        "bonus_atributos": {"Constitución": 2},
        "velocidad": 25,
        "rasgos": ["Resistencia enana", "Entrenamiento con armas enanas", "Conocimiento de piedra"],
    },
    "Mediano": {
        "descripcion": "Ágiles y afortunados. +2 Destreza, suerte innata.",
        "bonus_atributos": {"Destreza": 2},
        "velocidad": 25,
        "rasgos": ["Suerte", "Valiente", "Agilidad de mediano"],
    },
    "Orco": {
        "descripcion": "Feroces guerreros. +2 Fuerza, +1 Constitución, Resistencia implacable.",
        "bonus_atributos": {"Fuerza": 2, "Constitución": 1},
        "velocidad": 30,
        "rasgos": ["Resistencia implacable", "Ataques amenazantes"],
    },
}


# ─── Datos de clases ──────────────────────────────────────────────────────────

CLASES: Dict[str, Dict] = {
    "Guerrero": {
        "descripcion": "Maestro del combate cuerpo a cuerpo.",
        "dado_golpe": 10,
        "salvaciones": ["Fuerza", "Constitución"],
        "habilidades_principales": ["Fuerza", "Constitución"],
        "armadura_base": 16,
        "ataque_bonus": 3,
        "dado_daño": 8,      # 1d8 (espada larga)
        "dado_daño_caras": 8,
    },
    "Mago": {
        "descripcion": "Lanzador de conjuros arcanos.",
        "dado_golpe": 6,
        "salvaciones": ["Inteligencia", "Sabiduría"],
        "habilidades_principales": ["Inteligencia"],
        "armadura_base": 12,
        "ataque_bonus": 5,
        "dado_daño": 6,      # 1d6 (varitas + conjuro)
        "dado_daño_caras": 6,
    },
    "Pícaro": {
        "descripcion": "Experto en sigilo y golpes precisos.",
        "dado_golpe": 8,
        "salvaciones": ["Destreza", "Inteligencia"],
        "habilidades_principales": ["Destreza"],
        "armadura_base": 14,
        "ataque_bonus": 4,
        "dado_daño": 6,      # 1d6 (daga)
        "dado_daño_caras": 6,
    },
    "Clérigo": {
        "descripcion": "Guerrero divino con poderes de curación.",
        "dado_golpe": 8,
        "salvaciones": ["Sabiduría", "Carisma"],
        "habilidades_principales": ["Sabiduría"],
        "armadura_base": 17,
        "ataque_bonus": 3,
        "dado_daño": 6,      # 1d6 (maza)
        "dado_daño_caras": 6,
    },
    "Bardo": {
        "descripcion": "Artista y maestro de las palabras mágicas.",
        "dado_golpe": 8,
        "salvaciones": ["Destreza", "Carisma"],
        "habilidades_principales": ["Carisma"],
        "armadura_base": 13,
        "ataque_bonus": 4,
        "dado_daño": 6,      # 1d6 (estoque)
        "dado_daño_caras": 6,
    },
}


# ─── Clase Personaje ──────────────────────────────────────────────────────────

@dataclass
class Personaje:
    nombre: str
    raza: str
    clase: str
    nivel: int = 1

    # Atributos base (se generan al crear)
    fuerza: int = 10
    destreza: int = 10
    constitucion: int = 10
    inteligencia: int = 10
    sabiduria: int = 10
    carisma: int = 10

    # Stats derivados (se calculan post-init)
    vida_maxima: int = field(init=False, default=0)
    vida_actual: int = field(init=False, default=0)
    clase_armadura: int = field(init=False, default=10)
    bonus_ataque: int = field(init=False, default=0)

    # Progresión
    xp_total: int = 0
    rasgos_obtenidos: List[str] = field(default_factory=list)

    # Inventario y estado
    inventario: List[str] = field(default_factory=list)
    condiciones: List[str] = field(default_factory=list)  # envenenado, paralizado, etc.

    # Registro de tiradas de atributos (para mostrar al jugador)
    tiradas_atributos: Dict[str, List[int]] = field(default_factory=dict)

    def __post_init__(self):
        self._aplicar_bonus_raza()
        self._calcular_stats_derivados()

    def _aplicar_bonus_raza(self):
        """Aplica los bonus de atributo de la raza elegida."""
        if self.raza not in RAZAS:
            return
        bonuses = RAZAS[self.raza]["bonus_atributos"]
        attr_map = {
            "Fuerza": "fuerza", "Destreza": "destreza",
            "Constitución": "constitucion", "Inteligencia": "inteligencia",
            "Sabiduría": "sabiduria", "Carisma": "carisma",
        }
        for nombre_attr, bonus in bonuses.items():
            attr_python = attr_map.get(nombre_attr)
            if attr_python:
                valor_actual = getattr(self, attr_python)
                setattr(self, attr_python, valor_actual + bonus)

    def _calcular_stats_derivados(self):
        """Calcula PV, CA y bonus de ataque a partir de atributos y clase."""
        clase_data = CLASES.get(self.clase, {})
        dado_golpe = clase_data.get("dado_golpe", 8)
        mod_con = modificador(self.constitucion)

        # Puntos de Vida: dado de golpe máximo en nivel 1 + mod constitución
        self.vida_maxima = max(1, dado_golpe + mod_con)
        self.vida_actual = self.vida_maxima

        # Clase de Armadura base de la clase + mod Destreza (si procede)
        self.clase_armadura = clase_data.get("armadura_base", 10) + max(0, modificador(self.destreza) // 2)

        # Bonus de ataque: base de clase + mod atributo principal
        attr_principal = clase_data.get("habilidades_principales", ["Fuerza"])[0]
        attr_map = {
            "Fuerza": self.fuerza, "Destreza": self.destreza,
            "Inteligencia": self.inteligencia, "Sabiduría": self.sabiduria,
            "Carisma": self.carisma,
        }
        mod_principal = modificador(attr_map.get(attr_principal, 10))
        self.bonus_ataque = clase_data.get("ataque_bonus", 2) + mod_principal

    @property
    def esta_vivo(self) -> bool:
        return self.vida_actual > 0

    @property
    def bonus_competencia(self) -> int:
        """Bonus de competencia según nivel D&D 5e."""
        return 2 + (self.nivel - 1) // 4

    def recibir_daño(self, cantidad: int) -> int:
        """Aplica daño. Devuelve el daño real recibido."""
        daño_real = min(cantidad, self.vida_actual)
        self.vida_actual -= daño_real
        return daño_real

    def curar(self, cantidad: int) -> int:
        """Cura PV sin superar el máximo. Devuelve PV recuperados."""
        antes = self.vida_actual
        self.vida_actual = min(self.vida_maxima, self.vida_actual + cantidad)
        return self.vida_actual - antes

    def tirar_ataque(self, ventaja: bool = False, desventaja: bool = False):
        """
        Tirada de ataque D&D 5e: d20 + bonus de ataque.
        Soporta ventaja y desventaja.
        Devuelve ResultadoTirada con .es_critico, .es_fallo_critico y .total.
        """
        from mecanicas.dados import Dado
        dado = Dado(20).con_modificador(self.bonus_ataque)
        if ventaja:
            dado.con_ventaja()
        elif desventaja:
            dado.con_desventaja()
        return dado.lanzar()

    def tirar_daño(self, critico: bool = False):
        """
        Tirada de daño. En crítico se doblan los dados (regla oficial D&D 5e).
        Devuelve ResultadoTirada con .dados y .total.
        """
        clase_data = CLASES.get(self.clase, {})
        caras = clase_data.get("dado_daño_caras", 6)
        attr_principal = clase_data.get("habilidades_principales", ["Fuerza"])[0]
        attr_map = {
            "Fuerza": self.fuerza, "Destreza": self.destreza,
            "Inteligencia": self.inteligencia, "Sabiduría": self.sabiduria,
            "Carisma": self.carisma,
        }
        mod = modificador(attr_map.get(attr_principal, 10))
        cantidad = 2 if critico else 1
        from mecanicas.dados import Dado
        dado = Dado(caras).con_modificador(mod)
        resultado = dado.lanzar_multiples(cantidad)
        # Garantizar mínimo 1 de daño
        resultado.total = max(1, resultado.total)
        return resultado

    def resumen_atributos(self) -> str:
        attr_map = {
            "FUE": self.fuerza, "DES": self.destreza, "CON": self.constitucion,
            "INT": self.inteligencia, "SAB": self.sabiduria, "CAR": self.carisma,
        }
        partes = [f"{k} {v} ({signo(modificador(v))})" for k, v in attr_map.items()]
        return "  ".join(partes)

    def to_dict(self) -> dict:
        return {
            "nombre": self.nombre,
            "raza": self.raza,
            "clase": self.clase,
            "nivel": self.nivel,
            "fuerza": self.fuerza,
            "destreza": self.destreza,
            "constitucion": self.constitucion,
            "inteligencia": self.inteligencia,
            "sabiduria": self.sabiduria,
            "carisma": self.carisma,
            "vida_maxima": self.vida_maxima,
            "vida_actual": self.vida_actual,
            "xp_total": self.xp_total,
            "rasgos_obtenidos": self.rasgos_obtenidos,
            "inventario": self.inventario,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Personaje":
        p = cls(
            nombre=data["nombre"],
            raza=data["raza"],
            clase=data["clase"],
            nivel=data.get("nivel", 1),
            fuerza=data["fuerza"],
            destreza=data["destreza"],
            constitucion=data["constitucion"],
            inteligencia=data["inteligencia"],
            sabiduria=data["sabiduria"],
            carisma=data["carisma"],
            xp_total=data.get("xp_total", 0),
        )
        p.vida_maxima = data.get("vida_maxima", p.vida_maxima)
        p.vida_actual = data.get("vida_actual", p.vida_maxima)
        p.rasgos_obtenidos = data.get("rasgos_obtenidos", [])
        p.inventario = data.get("inventario", [])
        return p


# ─── Funciones de creación ────────────────────────────────────────────────────

def crear_personaje_interactivo() -> Personaje:
    """Guía al jugador paso a paso para crear su personaje."""
    from ui.terminal import UI
    ui = UI()

    ui.titulo("⚔  CREACIÓN DE PERSONAJE  ⚔")

    # Nombre
    nombre = ui.pedir_texto("Nombre de tu personaje")

    # Raza
    ui.subtitulo("Elige tu raza")
    lista_razas = list(RAZAS.keys())
    for i, raza in enumerate(lista_razas, 1):
        info = RAZAS[raza]
        ui.opcion(i, raza, info["descripcion"])
    idx_raza = ui.pedir_opcion(len(lista_razas)) - 1
    raza_elegida = lista_razas[idx_raza]

    # Clase
    ui.subtitulo("Elige tu clase")
    lista_clases = list(CLASES.keys())
    for i, clase in enumerate(lista_clases, 1):
        info = CLASES[clase]
        ui.opcion(i, clase, info["descripcion"])
    idx_clase = ui.pedir_opcion(len(lista_clases)) - 1
    clase_elegida = lista_clases[idx_clase]

    # Generar atributos
    ui.subtitulo("Generando atributos (4d6, descarta el menor)")
    atributos_nombres = ["Fuerza", "Destreza", "Constitución", "Inteligencia", "Sabiduría", "Carisma"]
    atributos_valores = []
    tiradas = {}

    for attr in atributos_nombres:
        dados, valor = generar_atributo_4d6()
        atributos_valores.append(valor)
        tiradas[attr] = dados
        dados_str = ", ".join(str(d) for d in dados)
        descartado = min(dados)
        ui.log(f"  {attr:<14} [{dados_str}] → descarta {descartado} → {valor} ({signo(modificador(valor))})")

    # Construir personaje
    personaje = Personaje(
        nombre=nombre,
        raza=raza_elegida,
        clase=clase_elegida,
        fuerza=atributos_valores[0],
        destreza=atributos_valores[1],
        constitucion=atributos_valores[2],
        inteligencia=atributos_valores[3],
        sabiduria=atributos_valores[4],
        carisma=atributos_valores[5],
    )
    personaje.tiradas_atributos = tiradas

    ui.exito(f"\n¡{nombre} el {raza_elegida} {clase_elegida} ha sido creado!")
    ui.log(f"  PV: {personaje.vida_maxima}  |  CA: {personaje.clase_armadura}  |  Ataque: {signo(personaje.bonus_ataque)}")
    ui.log(f"  {personaje.resumen_atributos()}")

    return personaje


def guardar_personaje(personaje: Personaje, ruta: str = "datos/personajes.json"):
    """Guarda o actualiza el personaje en un archivo JSON estructurado."""
    os.makedirs(os.path.dirname(ruta), exist_ok=True)

    personajes = []
    if os.path.exists(ruta):
        with open(ruta, "r", encoding="utf-8") as f:
            try:
                personajes = json.load(f)
            except json.JSONDecodeError:
                personajes = []

    # Actualizar si ya existe, añadir si es nuevo
    nombres = [p["nombre"] for p in personajes]
    data = personaje.to_dict()
    if personaje.nombre in nombres:
        idx = nombres.index(personaje.nombre)
        personajes[idx] = data
    else:
        personajes.append(data)

    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(personajes, f, ensure_ascii=False, indent=2)


def cargar_personaje(nombre: str, ruta: str = "datos/personajes.json") -> Optional[Personaje]:
    """Carga un personaje por nombre desde el archivo JSON."""
    if not os.path.exists(ruta):
        return None
    with open(ruta, "r", encoding="utf-8") as f:
        try:
            personajes = json.load(f)
        except json.JSONDecodeError:
            return None
    for data in personajes:
        if data["nombre"] == nombre:
            return Personaje.from_dict(data)
    return None
