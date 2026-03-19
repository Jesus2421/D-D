# mecanicas/dados.py
# Sistema de dados D&D 5e — clase Dado completa y autocontenida
import random
from typing import List, Tuple, Optional


# ─── Resultado de tirada ──────────────────────────────────────────────────────

class ResultadoTirada:
    """
    Encapsula el resultado completo de una tirada: dados, modificador, total,
    y flags especiales (crítico, fallo). Se imprime como cadena lista para la UI.
    """

    def __init__(
        self,
        dados: List[int],
        modificador: int = 0,
        caras: int = 0,
        ventaja: bool = False,
        desventaja: bool = False,
        dados_descartados: Optional[List[int]] = None,
    ):
        self.dados = dados
        self.dados_descartados = dados_descartados or []
        self.modificador = modificador
        self.caras = caras
        self.ventaja = ventaja
        self.desventaja = desventaja
        self.total = sum(dados) + modificador

    @property
    def es_critico(self) -> bool:
        return self.caras == 20 and len(self.dados) == 1 and self.dados[0] == 20

    @property
    def es_fallo_critico(self) -> bool:
        return self.caras == 20 and len(self.dados) == 1 and self.dados[0] == 1

    @property
    def valor_dado(self) -> int:
        return sum(self.dados)

    def __int__(self) -> int:
        return self.total

    def __repr__(self) -> str:
        dados_str = "+".join(str(d) for d in self.dados)
        if self.dados_descartados:
            tipo = "ventaja" if self.ventaja else "desventaja"
            desc_str = "+".join(str(d) for d in self.dados_descartados)
            dados_str += f"  [{desc_str} {tipo}]"
        partes = [f"[{dados_str}]"]
        if self.modificador != 0:
            partes.append(signo(self.modificador))
        partes.append(f"= {self.total}")
        if self.es_critico:
            partes.append("✨ CRITICO")
        elif self.es_fallo_critico:
            partes.append("💀 FALLO CRITICO")
        return "  ".join(partes)

    def formato_corto(self) -> str:
        mod_str = signo(self.modificador) if self.modificador != 0 else ""
        tipo = f"d{self.caras}" if self.caras else "dado"
        return f"{self.total} ({tipo}{mod_str})"


# ─── Clase Dado ───────────────────────────────────────────────────────────────

class Dado:
    """
    Dado de N caras con soporte completo D&D 5e:
    - Tirada simple, con ventaja o con desventaja
    - Modificador aplicado al resultado
    - Tirada múltiple NdX con descarte opcional
    - Dado percentil (d10)
    - Historial de tiradas y estadísticas
    - API fluida encadenable: d20.con_modificador(5).con_ventaja().lanzar()
    """

    def __init__(self, caras: int):
        if caras < 2:
            raise ValueError(f"Un dado debe tener al menos 2 caras, recibido: {caras}")
        self.caras = caras
        self._modificador: int = 0
        self._usar_ventaja: bool = False
        self._usar_desventaja: bool = False
        self._historial: List[ResultadoTirada] = []

    # ── API fluida ────────────────────────────────────────────────────────────

    def con_modificador(self, mod: int) -> "Dado":
        self._modificador = mod
        return self

    def con_ventaja(self) -> "Dado":
        self._usar_ventaja = True
        self._usar_desventaja = False
        return self

    def con_desventaja(self) -> "Dado":
        self._usar_desventaja = True
        self._usar_ventaja = False
        return self

    # ── Tirada principal ──────────────────────────────────────────────────────

    def lanzar(self) -> ResultadoTirada:
        if self._usar_ventaja:
            resultado = self._tirar_con_ventaja()
        elif self._usar_desventaja:
            resultado = self._tirar_con_desventaja()
        else:
            resultado = self._tirar_simple()
        self._historial.append(resultado)
        self._usar_ventaja = False
        self._usar_desventaja = False
        return resultado

    def _tirar_simple(self) -> ResultadoTirada:
        valor = random.randint(1, self.caras)
        return ResultadoTirada(dados=[valor], modificador=self._modificador, caras=self.caras)

    def _tirar_con_ventaja(self) -> ResultadoTirada:
        a, b = random.randint(1, self.caras), random.randint(1, self.caras)
        elegido, descartado = (a, b) if a >= b else (b, a)
        return ResultadoTirada(
            dados=[elegido], dados_descartados=[descartado],
            modificador=self._modificador, caras=self.caras, ventaja=True,
        )

    def _tirar_con_desventaja(self) -> ResultadoTirada:
        a, b = random.randint(1, self.caras), random.randint(1, self.caras)
        elegido, descartado = (a, b) if a <= b else (b, a)
        return ResultadoTirada(
            dados=[elegido], dados_descartados=[descartado],
            modificador=self._modificador, caras=self.caras, desventaja=True,
        )

    # ── Tirada múltiple NdX ───────────────────────────────────────────────────

    def lanzar_multiples(self, cantidad: int, descartar_menor: bool = False) -> ResultadoTirada:
        """
        Lanza N dados de este tipo.
        descartar_menor=True aplica la regla 4d6-drop-lowest de D&D 5e.
        """
        if cantidad < 1:
            raise ValueError(f"cantidad debe ser >= 1, recibido: {cantidad}")
        valores = [random.randint(1, self.caras) for _ in range(cantidad)]
        descartados = []
        if descartar_menor and cantidad > 1:
            minimo = min(valores)
            copia = valores.copy()
            copia.remove(minimo)
            descartados = [minimo]
            valores = copia
        resultado = ResultadoTirada(
            dados=valores, dados_descartados=descartados,
            modificador=self._modificador, caras=self.caras,
        )
        self._historial.append(resultado)
        return resultado

    # ── Dado percentil ────────────────────────────────────────────────────────

    def lanzar_percentil(self) -> Tuple[int, int, int]:
        """
        Solo para d10. Simula el d100 percentil de D&D:
        decenas (0-90) + unidades (0-9) = total 1-100.
        Devuelve (decenas, unidades, total).
        """
        if self.caras != 10:
            raise ValueError("lanzar_percentil() solo funciona con d10")
        decenas = random.choice([0, 10, 20, 30, 40, 50, 60, 70, 80, 90])
        unidades = random.randint(0, 9)
        total = decenas + unidades or 100
        return decenas, unidades, total

    # ── Historial y estadísticas ──────────────────────────────────────────────

    @property
    def historial(self) -> List[ResultadoTirada]:
        return list(self._historial)

    def estadisticas(self) -> dict:
        if not self._historial:
            return {"total_tiradas": 0}
        valores_dado = [r.valor_dado for r in self._historial]
        totales      = [r.total for r in self._historial]
        criticos     = sum(1 for r in self._historial if r.es_critico)
        fallos       = sum(1 for r in self._historial if r.es_fallo_critico)
        return {
            "total_tiradas":   len(self._historial),
            "media_dado":      round(sum(valores_dado) / len(valores_dado), 2),
            "media_total":     round(sum(totales) / len(totales), 2),
            "minimo":          min(valores_dado),
            "maximo":          max(valores_dado),
            "criticos":        criticos,
            "fallos_criticos": fallos,
            "tasa_critico":    f"{criticos / len(self._historial) * 100:.1f}%",
        }

    def limpiar_historial(self):
        self._historial.clear()

    # ── Representación ────────────────────────────────────────────────────────

    def __repr__(self) -> str:
        mod_str = signo(self._modificador) if self._modificador else ""
        extras = []
        if self._usar_ventaja:    extras.append("ventaja")
        if self._usar_desventaja: extras.append("desventaja")
        extra_str = f" [{', '.join(extras)}]" if extras else ""
        return f"d{self.caras}{mod_str}{extra_str}"


# ─── Dados estándar D&D ───────────────────────────────────────────────────────

d2   = Dado(2)    # Lanzamiento de moneda / efectos binarios
d3   = Dado(3)    # Armas improvisadas pequeñas
d4   = Dado(4)    # Daga, dardo, vara mágica
d6   = Dado(6)    # Espada corta, hacha de mano
d8   = Dado(8)    # Espada larga, mazo de guerra
d10  = Dado(10)   # Espada bastarda, alabarda
d12  = Dado(12)   # Hacha grande, arco largo
d20  = Dado(20)   # Ataques, salvaciones, habilidades
d100 = Dado(100)  # Tablas de magia salvaje


# ─── Funciones de utilidad ────────────────────────────────────────────────────

def lanzar_dados(cantidad: int, caras: int, mod: int = 0) -> Tuple[List[int], int]:
    """
    Interfaz de compatibilidad: lanza NdX+mod.
    Devuelve (lista de resultados individuales, total con modificador).
    """
    dado = Dado(caras)
    dado.con_modificador(mod)
    resultado = dado.lanzar_multiples(cantidad)
    return resultado.dados, resultado.total


def generar_atributo_4d6() -> Tuple[List[int], int]:
    """Regla oficial D&D 5e: 4d6 descartando el menor."""
    resultado = d6.lanzar_multiples(4, descartar_menor=True)
    todos = resultado.dados + resultado.dados_descartados
    return todos, sum(resultado.dados)


def modificador(puntuacion: int) -> int:
    """Modificador de atributo D&D 5e: (puntuacion - 10) // 2"""
    return (puntuacion - 10) // 2


def signo(valor: int) -> str:
    """Formatea un entero con signo explícito: +2, -1, +0"""
    return f"+{valor}" if valor >= 0 else str(valor)
