# mecanicas/progresion.py
# Sistema de XP y subida de nivel D&D 5e — tablas oficiales + mejoras por clase
from typing import Dict, List, Tuple, Optional
from mecanicas.dados import lanzar_dados, modificador, signo


# ─── Tabla oficial de XP D&D 5e (niveles 1-20) ───────────────────────────────

TABLA_XP: Dict[int, int] = {
    1:  0,
    2:  300,
    3:  900,
    4:  2_700,
    5:  6_500,
    6:  14_000,
    7:  23_000,
    8:  34_000,
    9:  48_000,
    10: 64_000,
    11: 85_000,
    12: 100_000,
    13: 120_000,
    14: 140_000,
    15: 165_000,
    16: 195_000,
    17: 225_000,
    18: 265_000,
    19: 305_000,
    20: 355_000,
}

NIVEL_MAXIMO = 20


# ─── Bonus de competencia por nivel ──────────────────────────────────────────

def bonus_competencia(nivel: int) -> int:
    """Tabla oficial D&D 5e: sube cada 4 niveles."""
    if nivel <= 4:  return 2
    if nivel <= 8:  return 3
    if nivel <= 12: return 4
    if nivel <= 16: return 5
    return 6


# ─── Rasgos que se desbloquean por nivel y clase ─────────────────────────────

RASGOS_POR_NIVEL: Dict[str, Dict[int, List[str]]] = {
    "Guerrero": {
        2:  ["Oleada de acción — Puedes realizar una acción adicional una vez por descanso"],
        3:  ["Arquetipo marcial — Campeón: crítico en 19-20 natural"],
        4:  ["Mejora de puntuación de característica (+2 a un atributo)"],
        5:  ["Ataque adicional — Realizas 2 ataques por acción"],
        6:  ["Mejora de puntuación de característica (+2 a un atributo)"],
        7:  ["Oleada de acción (2 usos por descanso)"],
        8:  ["Mejora de puntuación de característica (+2 a un atributo)"],
        9:  ["Indomable — Puedes repetir una tirada de salvación fallida"],
        10: ["Arquetipo marcial: rasgo adicional del campeón"],
        11: ["Ataque adicional — Realizas 3 ataques por acción"],
        20: ["¡Maestro de armas! — 4 ataques por acción"],
    },
    "Mago": {
        2:  ["Recuperación arcana — Recupera espacios de conjuro al descansar"],
        3:  ["Tradición arcana — Escuela de Evocación"],
        4:  ["Mejora de puntuación de característica (+2 a un atributo)"],
        5:  ["Conjuros de nivel 3 desbloqueados"],
        6:  ["Moldeado de conjuro — Tus conjuros no dañan a aliados"],
        8:  ["Mejora de puntuación de característica (+2 a un atributo)"],
        10: ["Mejora de evocación — Daño mínimo en conjuros de evocación"],
        11: ["Conjuros de nivel 6 desbloqueados"],
        18: ["Dominio de conjuros — Lanza 2 conjuros de bajo nivel sin espacios"],
        20: ["Firma del hechicero — 2 conjuros poderosos de forma gratuita"],
    },
    "Pícaro": {
        2:  ["Acción astuta — Usar objeto, Esconderse o Retirada como acción adicional"],
        3:  ["Subtipo: Ladrón — Manos rápidas y segunda historia"],
        4:  ["Mejora de puntuación de característica (+2 a un atributo)"],
        5:  ["Ataque sin ver — Ataque adicional si el objetivo no te ve"],
        6:  ["Experiencia en habilidades — Duplica el bonus en dos habilidades"],
        7:  ["Evasión — Evitas daño de área con éxito, reduces a la mitad con fallo"],
        8:  ["Mejora de puntuación de característica (+2 a un atributo)"],
        10: ["Mejora de puntuación de característica (+2 a un atributo)"],
        11: ["Talento fiable — Nunca sacas menos de 10 en habilidades con competencia"],
        14: ["Sentidos ciegos — Percibes criaturas a 10 pies aunque estén ocultas"],
        18: ["Esquivar a escurridizas — Nunca tienes desventaja en CA"],
        20: ["Golpe de suerte — Convierte un fallo en éxito una vez por turno"],
    },
    "Clérigo": {
        2:  ["Canalizar divinidad — Expulsar muertos vivientes o Manifestación divina"],
        3:  ["Dominio divino — Vida: Curar el doble de PV"],
        4:  ["Mejora de puntuación de característica (+2 a un atributo)"],
        5:  ["Destruir muertos vivientes — Los expulsados son destruidos directamente"],
        6:  ["Canalizar divinidad (2 usos por descanso)"],
        7:  ["Dominio divino: rasgo adicional del dominio de Vida"],
        8:  ["Mejora de puntuación de característica (+2 a un atributo)"],
        10: ["Intervención divina — Llamas a tu deidad para que actúe directamente"],
        11: ["Destruir muertos vivientes mejorado"],
        17: ["Intervención divina mejorada — Siempre tiene éxito"],
        20: ["Apoteosis divina — Máximo poder canalizado"],
    },
    "Bardo": {
        2:  ["Canción de descanso — Los aliados recuperan PV adicionales al descansar"],
        3:  ["Colegio bardesco — Colegio de Valor: armadura media y escudo"],
        4:  ["Mejora de puntuación de característica (+2 a un atributo)"],
        5:  ["Inspiración bardesca mejorada (d8)"],
        6:  ["Contracanción — Protege aliados de efectos de encantamiento y miedo"],
        8:  ["Mejora de puntuación de característica (+2 a un atributo)"],
        10: ["Secretos mágicos — Aprende 2 conjuros de cualquier clase"],
        11: ["Inspiración bardesca mejorada (d10)"],
        14: ["Secretos mágicos adicionales"],
        17: ["Inspiración bardesca mejorada (d12)"],
        20: ["Inspiración superior — Recuperas usos al iniciar combate"],
    },
}

# Rasgos genéricos para clases sin tabla específica
RASGOS_GENERICOS: Dict[int, str] = {
    4:  "Mejora de puntuación de característica (+2 a un atributo)",
    8:  "Mejora de puntuación de característica (+2 a un atributo)",
    12: "Mejora de puntuación de característica (+2 a un atributo)",
    16: "Mejora de puntuación de característica (+2 a un atributo)",
    19: "Mejora de puntuación de característica (+2 a un atributo)",
}


# ─── Funciones principales ────────────────────────────────────────────────────

def xp_para_nivel(nivel: int) -> int:
    """XP necesaria para alcanzar el nivel indicado."""
    return TABLA_XP.get(min(nivel, NIVEL_MAXIMO), TABLA_XP[NIVEL_MAXIMO])


def nivel_para_xp(xp: int) -> int:
    """Nivel actual dado un total de XP acumulada."""
    nivel_actual = 1
    for nivel, xp_requerida in sorted(TABLA_XP.items()):
        if xp >= xp_requerida:
            nivel_actual = nivel
        else:
            break
    return nivel_actual


def xp_para_siguiente(xp_actual: int) -> Tuple[int, int, int]:
    """
    Devuelve (nivel_actual, xp_siguiente, xp_faltante).
    """
    nivel = nivel_para_xp(xp_actual)
    if nivel >= NIVEL_MAXIMO:
        return NIVEL_MAXIMO, TABLA_XP[NIVEL_MAXIMO], 0
    xp_sig = TABLA_XP[nivel + 1]
    return nivel, xp_sig, xp_sig - xp_actual


def barra_xp(xp_actual: int, ancho: int = 24) -> str:
    """Barra visual de progreso hacia el siguiente nivel."""
    nivel = nivel_para_xp(xp_actual)
    if nivel >= NIVEL_MAXIMO:
        return f"[{'█' * ancho}] NIVEL MÁXIMO"
    xp_ini = TABLA_XP[nivel]
    xp_fin = TABLA_XP[nivel + 1]
    rango = xp_fin - xp_ini
    progreso = xp_actual - xp_ini
    ratio = progreso / max(1, rango)
    llenos = int(ratio * ancho)
    vacios = ancho - llenos
    return f"[{'█' * llenos}{'░' * vacios}] {progreso}/{rango} XP"


def rasgos_del_nivel(clase: str, nivel: int) -> List[str]:
    """Devuelve los rasgos desbloqueados al alcanzar ese nivel exacto."""
    tabla = RASGOS_POR_NIVEL.get(clase, {})
    rasgos = tabla.get(nivel, [])
    # Añadir rasgo genérico si aplica y no está ya en la tabla de clase
    generico = RASGOS_GENERICOS.get(nivel)
    if generico and not rasgos:
        rasgos = [generico]
    return rasgos


# ─── Sistema de subida de nivel ───────────────────────────────────────────────

class SistemaProgresion:
    """
    Gestiona la XP acumulada y las subidas de nivel del personaje.
    Se integra con el simulador de combate para otorgar XP tras victorias.
    """

    def __init__(self, ui=None):
        from ui.terminal import UI
        self.ui = ui or UI()

    def otorgar_xp(self, personaje, cantidad: int) -> bool:
        """
        Añade XP al personaje y comprueba si sube de nivel.
        Devuelve True si ha subido de nivel.
        """
        xp_antes = personaje.xp_total
        personaje.xp_total += cantidad
        nivel_antes = nivel_para_xp(xp_antes)
        nivel_nuevo = nivel_para_xp(personaje.xp_total)

        self.ui.log(f"\n  ✦ XP obtenida: +{cantidad}  (total: {personaje.xp_total})")

        if nivel_nuevo > nivel_antes and nivel_nuevo <= NIVEL_MAXIMO:
            self._subir_nivel(personaje, nivel_nuevo)
            return True
        else:
            _, xp_sig, faltante = xp_para_siguiente(personaje.xp_total)
            self.ui.log(c_gris(f"  Próximo nivel: {faltante} XP restantes {barra_xp(personaje.xp_total)}"))
        return False

    def _subir_nivel(self, personaje, nivel_nuevo: int):
        """Aplica todas las mejoras al subir de nivel."""
        from mecanicas.personaje import CLASES
        from mecanicas.dados import lanzar_dados

        self.ui.separador("═")
        self.ui.exito(f"\n  ✨ ¡¡SUBIDA DE NIVEL!! {personaje.nombre} alcanza el Nivel {nivel_nuevo} ✨")
        self.ui.separador("═")

        personaje.nivel = nivel_nuevo

        # ── 1. PV adicionales ─────────────────────────────────────────────────
        clase_data = CLASES.get(personaje.clase, {})
        dado_golpe = clase_data.get("dado_golpe", 8)
        mod_con = modificador(personaje.constitucion)

        dados_pv, pv_base = lanzar_dados(1, dado_golpe)
        pv_ganados = max(1, pv_base + mod_con)
        personaje.vida_maxima += pv_ganados
        personaje.vida_actual += pv_ganados  # PV adicionales también curan

        self.ui.log(f"\n  ♥  Puntos de vida:  d{dado_golpe}({pv_base}) {signo(mod_con)} = +{pv_ganados} PV")
        self.ui.log(f"     Nuevo máximo: {personaje.vida_maxima} PV")

        # ── 2. Bonus de competencia ───────────────────────────────────────────
        bc_antes = bonus_competencia(nivel_nuevo - 1)
        bc_nuevo  = bonus_competencia(nivel_nuevo)
        if bc_nuevo > bc_antes:
            self.ui.log(f"\n  🛡  Bonus de competencia: +{bc_antes} → +{bc_nuevo}")

        # ── 3. Recalcular bonus de ataque ─────────────────────────────────────
        personaje._calcular_stats_derivados()

        # ── 4. Rasgos desbloqueados ───────────────────────────────────────────
        rasgos = rasgos_del_nivel(personaje.clase, nivel_nuevo)
        if rasgos:
            self.ui.subtitulo("Nuevos rasgos desbloqueados")
            for rasgo in rasgos:
                self.ui.log(f"  ★  {rasgo}")
                personaje.rasgos_obtenidos.append(f"Nv{nivel_nuevo}: {rasgo}")

        # ── 5. Mejora de atributo si corresponde ──────────────────────────────
        niveles_mejora = {4, 8, 12, 16, 19}
        if nivel_nuevo in niveles_mejora:
            self._menu_mejora_atributo(personaje)

        # ── 6. Mostrar hoja de personaje resumida ─────────────────────────────
        self._mostrar_resumen_nivel(personaje)

    def _menu_mejora_atributo(self, personaje):
        """Menú interactivo para asignar +2 a atributos."""
        self.ui.subtitulo("🎯 Mejora de puntuación de característica")
        self.ui.log("  Tienes +2 puntos para distribuir entre tus atributos (máximo 20).")
        self.ui.log("  Puedes poner ambos en uno o uno en cada uno.\n")

        atributos = {
            "1": ("Fuerza",       "fuerza"),
            "2": ("Destreza",     "destreza"),
            "3": ("Constitución", "constitucion"),
            "4": ("Inteligencia", "inteligencia"),
            "5": ("Sabiduría",    "sabiduria"),
            "6": ("Carisma",      "carisma"),
        }

        puntos_restantes = 2
        while puntos_restantes > 0:
            self.ui.log(f"  Puntos restantes: {puntos_restantes}")
            for k, (nombre, attr) in atributos.items():
                valor = getattr(personaje, attr)
                self.ui.opcion(int(k), nombre, f"Actual: {valor} ({signo(modificador(valor))})")
            print()

            eleccion = self.ui.pedir_opcion(6)
            _, attr = atributos[str(eleccion)]
            valor_actual = getattr(personaje, attr)

            if valor_actual >= 20:
                self.ui.alerta(f"  {attr.capitalize()} ya está en el máximo (20).")
                continue

            # Cuántos puntos meter (1 o 2 si quedan 2)
            if puntos_restantes == 2 and valor_actual < 19:
                self.ui.log(f"  ¿Cuántos puntos añadir a {attr.capitalize()}?")
                self.ui.opcion(1, "+1 punto")
                self.ui.opcion(2, "+2 puntos")
                cantidad = self.ui.pedir_opcion(2)
            else:
                cantidad = 1

            nuevo_valor = min(20, valor_actual + cantidad)
            ganados = nuevo_valor - valor_actual
            setattr(personaje, attr, nuevo_valor)
            puntos_restantes -= ganados
            self.ui.exito(f"  {attr.capitalize()}: {valor_actual} → {nuevo_valor} ({signo(modificador(nuevo_valor))})")

        # Recalcular stats tras mejora de atributo
        personaje._calcular_stats_derivados()

    def otorgar_xp_silencioso(self, personaje, cantidad: int) -> bool:
        """
        Versión sin prints para la interfaz gráfica.
        Añade XP y aplica subida de nivel si corresponde.
        Devuelve True si subió de nivel.
        """
        xp_antes    = personaje.xp_total
        personaje.xp_total += cantidad
        nivel_antes = nivel_para_xp(xp_antes)
        nivel_nuevo = nivel_para_xp(personaje.xp_total)

        if nivel_nuevo > nivel_antes and nivel_nuevo <= NIVEL_MAXIMO:
            self._subir_nivel_silencioso(personaje, nivel_nuevo)
            return True
        return False

    def _subir_nivel_silencioso(self, personaje, nivel_nuevo: int):
        """Aplica mejoras de nivel sin usar la UI de terminal."""
        from mecanicas.personaje import CLASES
        from mecanicas.dados import lanzar_dados

        personaje.nivel = nivel_nuevo

        clase_data = CLASES.get(personaje.clase, {})
        dado_golpe = clase_data.get("dado_golpe", 8)
        mod_con    = modificador(personaje.constitucion)
        _, pv_base = lanzar_dados(1, dado_golpe)
        pv_ganados = max(1, pv_base + mod_con)
        personaje.vida_maxima += pv_ganados
        personaje.vida_actual += pv_ganados

        for rasgo in rasgos_del_nivel(personaje.clase, nivel_nuevo):
            personaje.rasgos_obtenidos.append(f"Nv{nivel_nuevo}: {rasgo}")

        personaje._calcular_stats_derivados()

    def _mostrar_resumen_nivel(self, personaje):
        """Hoja de personaje compacta tras subir de nivel."""
        self.ui.subtitulo(f"📜 Hoja de {personaje.nombre} — Nivel {personaje.nivel}")
        self.ui.log(f"  {personaje.raza} {personaje.clase}")
        self.ui.log(f"  PV {personaje.vida_actual}/{personaje.vida_maxima}  │  CA {personaje.clase_armadura}  │  Ataque {signo(personaje.bonus_ataque)}")
        self.ui.log(f"  {personaje.resumen_atributos()}")
        self.ui.log(f"  XP total: {personaje.xp_total}  │  {barra_xp(personaje.xp_total)}")
        if personaje.rasgos_obtenidos:
            self.ui.log(f"\n  Rasgos acumulados:")
            for r in personaje.rasgos_obtenidos[-5:]:  # últimos 5
                self.ui.log(c_gris(f"    · {r}"))


def c_gris(texto: str) -> str:
    """Aplica color gris si el terminal lo soporta (sin importar UI)."""
    try:
        from ui.terminal import c, Color
        return c(Color.GRIS, texto)
    except Exception:
        return texto
