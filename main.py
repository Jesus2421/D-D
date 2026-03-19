# main.py
# Punto de entrada — bucle de juego principal con estados
import sys
import os
from typing import Optional

# Asegurar que el directorio del proyecto está en el path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ui.terminal import UI, c, Color
from mecanicas.personaje import (
    Personaje,
    crear_personaje_interactivo, guardar_personaje, cargar_personaje, RAZAS, CLASES, signo, modificador
)
from mecanicas.enemigo import generar_enemigo, generar_enemigo_por_nivel
from mecanicas.combate import SimuladorCombate
from mecanicas.progresion import barra_xp, xp_para_siguiente, SistemaProgresion
from Tableros.tablero import Tablero


# ─── Estados del juego ────────────────────────────────────────────────────────

class EstadoJuego:
    MENU_PRINCIPAL  = "menu_principal"
    CREAR_PERSONAJE = "crear_personaje"
    CARGAR_PERSONAJE = "cargar_personaje"
    EXPLORACION     = "exploracion"
    COMBATE         = "combate"
    GAME_OVER       = "game_over"
    SALIR           = "salir"


# ─── Clase principal ──────────────────────────────────────────────────────────

class Juego:
    def __init__(self):
        self.ui      : UI                    = UI()
        self.estado  : str                   = EstadoJuego.MENU_PRINCIPAL
        self.personaje: Optional[Personaje]  = None
        self.tablero  : Optional[Tablero]    = None
        self.combate  : SimuladorCombate     = SimuladorCombate(self.ui)

    # ── Menú principal ──────────────────────────────────────────────────────

    def menu_principal(self):
        self.ui.banner()
        self.ui.titulo("MENÚ PRINCIPAL")

        self.ui.opcion(1, "Nueva partida",     "Crea un nuevo personaje y comienza la aventura")
        self.ui.opcion(2, "Cargar partida",    "Continúa con un personaje guardado")
        self.ui.opcion(3, "Créditos")
        self.ui.opcion(4, "Salir")
        print()

        eleccion = self.ui.pedir_opcion(4)

        if eleccion == 1:
            self.estado = EstadoJuego.CREAR_PERSONAJE
        elif eleccion == 2:
            self.estado = EstadoJuego.CARGAR_PERSONAJE
        elif eleccion == 3:
            self._mostrar_creditos()
        elif eleccion == 4:
            self.estado = EstadoJuego.SALIR

    def _mostrar_creditos(self):
        self.ui.titulo("CRÉDITOS")
        self.ui.log("  Dungeons & Dragons 5e — Terminal Edition")
        self.ui.log()
        self.ui.log(c(Color.GRIS, "  Sistema de reglas basado en D&D 5e SRD (Creative Commons)"))
        self.ui.log(c(Color.GRIS, "  Desarrollado en Python 3.10+"))
        self.ui.esperar()

    # ── Creación de personaje ───────────────────────────────────────────────

    def crear_personaje(self):
        self.personaje = crear_personaje_interactivo()
        guardar_personaje(self.personaje)
        self.ui.esperar("Personaje guardado. Pulsa ENTER para comenzar la exploración.")
        self._iniciar_mapa()
        self.estado = EstadoJuego.EXPLORACION

    # ── Cargar personaje ────────────────────────────────────────────────────

    def cargar_personaje(self):
        self.ui.titulo("CARGAR PERSONAJE")
        nombre = self.ui.pedir_texto("Nombre del personaje a cargar")
        self.personaje = cargar_personaje(nombre)

        if self.personaje:
            self.ui.exito(f"  ¡{self.personaje.nombre} cargado correctamente!")
            self.ui.log(f"  {self.personaje.raza} {self.personaje.clase} — PV {self.personaje.vida_actual}/{self.personaje.vida_maxima}")
            self.ui.esperar()
            self._iniciar_mapa()
            self.estado = EstadoJuego.EXPLORACION
        else:
            self.ui.error(f"  No se encontró ningún personaje llamado '{nombre}'.")
            self.ui.esperar()
            self.estado = EstadoJuego.MENU_PRINCIPAL

    # ── Mapa / Exploración ──────────────────────────────────────────────────

    def _iniciar_mapa(self):
        """Genera un nuevo mapa con personaje, enemigo y obstáculos."""
        self.tablero = Tablero()
        self.tablero.colocar_personaje(0, 0)
        self.tablero.colocar_enemigo(9, 9)
        self.tablero.generar_obstaculos(8)

    def exploracion(self):
        if self.personaje is None or self.tablero is None:
            self.estado = EstadoJuego.MENU_PRINCIPAL
            return
        self.ui.limpiar()
        self.ui.subtitulo(f"🗺  EXPLORACIÓN — {self.personaje.nombre}")

        # HUD con XP
        nivel_act, xp_sig, faltante = xp_para_siguiente(self.personaje.xp_total)
        self.ui.log(
            f"  PV {self.personaje.vida_actual}/{self.personaje.vida_maxima}  │  "
            f"CA {self.personaje.clase_armadura}  │  "
            f"Nivel {self.personaje.nivel}  │  "
            f"XP {self.personaje.xp_total}"
        )
        self.ui.log(f"  {barra_xp(self.personaje.xp_total)}  — {faltante} XP para nivel {nivel_act + 1}")

        self.tablero.mostrar_tablero()

        dist = self.tablero.distancia_al_enemigo()
        if dist is not None:
            self.ui.log(c(Color.GRIS, f"  Distancia al enemigo: {dist} casillas"))

        self.ui.subtitulo("Acciones")
        self.ui.opcion(1, "Mover",           "N=Norte  S=Sur  E=Este  O=Oeste")
        self.ui.opcion(2, "Atacar",          "Iniciar combate (solo si estás adyacente)")
        self.ui.opcion(3, "Descanso",        "Recupera 1d6 PV (acción de turno completo)")
        self.ui.opcion(4, "Hoja de personaje", "Ver atributos, rasgos y progresión")
        self.ui.opcion(5, "Menú",            "Volver al menú principal")
        print()

        accion = self.ui.pedir_opcion(5)

        if accion == 1:
            self._accion_mover()
        elif accion == 2:
            self._accion_iniciar_combate()
        elif accion == 3:
            self._accion_descanso()
        elif accion == 4:
            self._mostrar_hoja_personaje()
        elif accion == 5:
            if self.ui.confirmar("¿Volver al menú principal? (el progreso se guarda)"):
                guardar_personaje(self.personaje)
                self.estado = EstadoJuego.MENU_PRINCIPAL

    def _accion_mover(self):
        if self.personaje is None or self.tablero is None:
            return
        direccion = self.ui.pedir_texto("Dirección (N/S/E/O)")
        resultado = self.tablero.mover_personaje(direccion)

        if resultado.exito:
            self.ui.exito(f"  {resultado.mensaje}")
            if resultado.hay_daño:
                self.personaje.recibir_daño(resultado.daño)
                self.ui.alerta(f"  PV restantes: {self.personaje.vida_actual}/{self.personaje.vida_maxima}")
                if not self.personaje.esta_vivo:
                    self.estado = EstadoJuego.GAME_OVER
                    return
            # El enemigo avanza tras cada movimiento del personaje
            mov_enemigo = self.tablero.mover_enemigo()
            if mov_enemigo.exito:
                self.ui.log(c(Color.GRIS, f"  {mov_enemigo.mensaje}"))
        else:
            self.ui.alerta(f"  {resultado.mensaje}")

    def _accion_iniciar_combate(self):
        if self.personaje is None or self.tablero is None:
            return
        if not self.tablero.personaje_adyacente_al_enemigo():
            dist = self.tablero.distancia_al_enemigo()
            self.ui.alerta(f"  Estás demasiado lejos para atacar (distancia: {dist}). ¡Acércate!")
            return

        enemigo = generar_enemigo_por_nivel(self.personaje.nivel)
        victoria = self.combate.simular(self.personaje, enemigo)

        if victoria:
            self.ui.esperar("Pulsa ENTER para continuar explorando.")
            # Generar un nuevo enemigo en otra posición
            import random
            nx = random.randint(5, 9)
            ny = random.randint(5, 9)
            self.tablero.colocar_enemigo(nx, ny)
        else:
            self.estado = EstadoJuego.GAME_OVER

    def _accion_descanso(self):
        if self.personaje is None:
            return
        from mecanicas.dados import lanzar_dados
        _, curación = lanzar_dados(1, 6)
        recuperados = self.personaje.curar(curación)
        self.ui.exito(f"  Descansas y recuperas {recuperados} PV. PV total: {self.personaje.vida_actual}/{self.personaje.vida_maxima}")
        guardar_personaje(self.personaje)

    def _mostrar_hoja_personaje(self):
        """Pantalla completa de hoja de personaje con progresión."""
        if self.personaje is None:
            return
        from mecanicas.progresion import bonus_competencia, rasgos_del_nivel, TABLA_XP, NIVEL_MAXIMO
        p = self.personaje

        self.ui.limpiar()
        self.ui.titulo(f"📜 HOJA DE PERSONAJE — {p.nombre.upper()}")

        # Identidad
        self.ui.subtitulo("Identidad")
        self.ui.log(f"  Nombre:  {p.nombre}")
        self.ui.log(f"  Raza:    {p.raza}")
        self.ui.log(f"  Clase:   {p.clase}")
        self.ui.log(f"  Nivel:   {p.nivel}")

        # Stats principales
        self.ui.subtitulo("Stats de combate")
        self.ui.log(f"  Puntos de vida:      {p.vida_actual} / {p.vida_maxima}")
        self.ui.log(f"  Clase de armadura:   {p.clase_armadura}")
        self.ui.log(f"  Bonus de ataque:     {signo(p.bonus_ataque)}")
        self.ui.log(f"  Bonus competencia:   +{bonus_competencia(p.nivel)}")

        # Atributos detallados
        self.ui.subtitulo("Atributos")
        attrs = [
            ("Fuerza",       p.fuerza),
            ("Destreza",     p.destreza),
            ("Constitución", p.constitucion),
            ("Inteligencia", p.inteligencia),
            ("Sabiduría",    p.sabiduria),
            ("Carisma",      p.carisma),
        ]
        for nombre_a, valor in attrs:
            mod = modificador(valor)
            barra = "█" * valor + "░" * (20 - valor)
            self.ui.log(f"  {nombre_a:<14} {valor:>2} ({signo(mod):>3})  [{barra[:20]}]")

        # Progresión XP
        self.ui.subtitulo("Experiencia")
        nivel_act, xp_sig, faltante = xp_para_siguiente(p.xp_total)
        self.ui.log(f"  XP total:   {p.xp_total}")
        self.ui.log(f"  {barra_xp(p.xp_total, ancho=30)}")
        if p.nivel < NIVEL_MAXIMO:
            self.ui.log(c(Color.GRIS, f"  Faltan {faltante} XP para nivel {p.nivel + 1}  (se necesitan {xp_sig} en total)"))
        else:
            self.ui.log(c(Color.ORO, "  ¡Nivel máximo alcanzado!"))

        # Tabla de niveles próximos (los 3 siguientes)
        if p.nivel < NIVEL_MAXIMO:
            self.ui.log(f"\n  {'Nv':<5} {'XP requerida':<16} {'Estado'}")
            self.ui.log(c(Color.GRIS, f"  {'─'*40}"))
            for nv in range(p.nivel, min(p.nivel + 4, NIVEL_MAXIMO + 1)):
                xp_req = TABLA_XP[nv]
                if p.xp_total >= xp_req:
                    estado = c(Color.VERDE_B, "✓ Alcanzado")
                elif nv == p.nivel + 1:
                    estado = c(Color.AMARILLO_B, f"→ Faltan {xp_req - p.xp_total} XP")
                else:
                    estado = c(Color.GRIS, f"  {xp_req - p.xp_total} XP restantes")
                self.ui.log(f"  {nv:<5} {xp_req:<16} {estado}")

        # Rasgos obtenidos
        if p.rasgos_obtenidos:
            self.ui.subtitulo("Rasgos obtenidos")
            for rasgo in p.rasgos_obtenidos:
                self.ui.log(c(Color.GRIS, f"  · {rasgo}"))

        # Próximos rasgos
        proximos = []
        for nv in range(p.nivel + 1, min(p.nivel + 4, NIVEL_MAXIMO + 1)):
            rasgos = rasgos_del_nivel(p.clase, nv)
            for r in rasgos:
                proximos.append((nv, r))
        if proximos:
            self.ui.subtitulo("Próximos rasgos")
            for nv, rasgo in proximos[:4]:
                xp_req = TABLA_XP[nv]
                self.ui.log(c(Color.GRIS, f"  Nv{nv} ({xp_req} XP): {rasgo}"))

        self.ui.esperar()

    # ── Game Over ───────────────────────────────────────────────────────────

    def game_over(self):
        self.ui.limpiar()
        self.ui.titulo("☠  GAME OVER")
        nombre = self.personaje.nombre if self.personaje else "El aventurero"
        self.ui.error(f"  {nombre} ha perecido en las mazmorras.")
        self.ui.log()
        self.ui.log(c(Color.GRIS, "  Su historia quedará grabada en las crónicas..."))
        self.ui.log()

        self.ui.opcion(1, "Nueva partida")
        self.ui.opcion(2, "Menú principal")
        self.ui.opcion(3, "Salir")
        print()

        eleccion = self.ui.pedir_opcion(3)
        if eleccion == 1:
            self.personaje = None
            self.estado = EstadoJuego.CREAR_PERSONAJE
        elif eleccion == 2:
            self.personaje = None
            self.estado = EstadoJuego.MENU_PRINCIPAL
        elif eleccion == 3:
            self.estado = EstadoJuego.SALIR

    # ── Bucle principal ─────────────────────────────────────────────────────

    def ejecutar(self):
        """
        Bucle de juego principal.
        Despacha al método correspondiente según el estado actual.
        """
        tabla_estados = {
            EstadoJuego.MENU_PRINCIPAL:   self.menu_principal,
            EstadoJuego.CREAR_PERSONAJE:  self.crear_personaje,
            EstadoJuego.CARGAR_PERSONAJE: self.cargar_personaje,
            EstadoJuego.EXPLORACION:      self.exploracion,
            EstadoJuego.GAME_OVER:        self.game_over,
        }

        while self.estado != EstadoJuego.SALIR:
            try:
                accion = tabla_estados.get(self.estado)
                if accion:
                    accion()
                else:
                    self.ui.error(f"Estado desconocido: {self.estado}")
                    self.estado = EstadoJuego.MENU_PRINCIPAL
            except KeyboardInterrupt:
                print()
                if self.ui.confirmar("¿Salir del juego?"):
                    break
                continue

        self.ui.limpiar()
        print(c(Color.ORO, "\n  Hasta la próxima aventura, viajero.\n"))


# ─── Punto de entrada ─────────────────────────────────────────────────────────

def main():
    juego = Juego()
    juego.ejecutar()


if __name__ == "__main__":
    main()
