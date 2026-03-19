# mecanicas/combate.py
# Simulador de combate D&D 5e con iniciativa, turnos, críticos y condiciones
import time
from typing import Optional

from mecanicas.personaje import Personaje, guardar_personaje, signo
from mecanicas.enemigo import Enemigo
from mecanicas.dados import d20, d6, modificador
from mecanicas.progresion import SistemaProgresion, barra_xp, xp_para_siguiente
from ui.terminal import UI


class SimuladorCombate:
    """
    Implementa el flujo de combate oficial D&D 5e:
    1. Tirada de iniciativa (d20 + mod Destreza)
    2. Turno del primero en orden
    3. Acción de ataque → tirada d20 vs CA
    4. Si impacta → tirada de daño
    5. Crítico en 20 natural → daño doble
    6. Fallo en 1 natural → fallo automático
    7. Continúa hasta que uno cae
    """

    def __init__(self, ui: Optional[UI] = None):
        self.ui = ui or UI()
        self.ronda = 0
        self.log_combate = []
        self.progresion = SistemaProgresion(self.ui)

    def _registrar(self, mensaje: str):
        self.log_combate.append(mensaje)

    def _pausa(self, segundos: float = 0.6):
        time.sleep(segundos)

    def _barra_vida_personaje(self, p: Personaje) -> str:
        ratio = p.vida_actual / max(1, p.vida_maxima)
        ancho = 18
        llenos = int(ratio * ancho)
        vacios = ancho - llenos
        return f"[{'█' * llenos}{'░' * vacios}] {p.vida_actual}/{p.vida_maxima} PV"

    def _mostrar_estado(self, personaje: Personaje, enemigo: Enemigo):
        self.ui.separador()
        self.ui.log(f"  {personaje.nombre:<20} {self._barra_vida_personaje(personaje)}")
        self.ui.log(f"  {enemigo.nombre:<20} {enemigo.barra_vida()}")
        self.ui.separador()

    def _tirada_iniciativa(self, personaje: Personaje, enemigo: Enemigo) -> bool:
        """
        Determina quién actúa primero.
        Devuelve True si el personaje va primero.
        """
        mod_des_personaje = modificador(personaje.destreza)
        mod_des_enemigo   = modificador(enemigo.destreza)

        tirada_p = d20.con_modificador(mod_des_personaje).lanzar()
        tirada_e = d20.con_modificador(mod_des_enemigo).lanzar()

        self.ui.subtitulo("🎲 INICIATIVA")
        self.ui.log(f"  {personaje.nombre}: {tirada_p}")
        self.ui.log(f"  {enemigo.nombre}:   {tirada_e}")

        if tirada_p.total >= tirada_e.total:
            self.ui.exito(f"  ¡{personaje.nombre} actúa primero!")
            return True
        else:
            self.ui.alerta(f"  ¡{enemigo.nombre} actúa primero!")
            return False

    def _turno_personaje(self, personaje: Personaje, enemigo: Enemigo) -> bool:
        """
        Turno del jugador. Devuelve True si el enemigo muere.
        """
        self.ui.subtitulo(f"⚔  Turno de {personaje.nombre}")

        # Menú de acción
        self.ui.log("  Acciones disponibles:")
        self.ui.opcion(1, "Atacar", f"Tirada de ataque {signo(personaje.bonus_ataque)} vs CA {enemigo.clase_armadura}")
        self.ui.opcion(2, "Defenderse", "Acción de esquivar: el enemigo tiene desventaja en ataques")
        self.ui.opcion(3, "Usar poción", f"Cura 2d4+2 PV (PV actual: {personaje.vida_actual}/{personaje.vida_maxima})")

        accion = self.ui.pedir_opcion(3)

        if accion == 1:
            return self._accion_atacar(personaje, enemigo)
        elif accion == 2:
            self._accion_defender(personaje)
        elif accion == 3:
            self._accion_pocion(personaje)
        return False

    def _accion_atacar(self, atacante: Personaje, defensor: Enemigo) -> bool:
        """Resuelve una acción de ataque. Devuelve True si el defensor muere."""
        tirada = atacante.tirar_ataque()

        self.ui.log(f"\n  Tirada de ataque: {tirada}")

        if tirada.es_fallo_critico:
            self.ui.alerta("  ¡Fallo crítico! El ataque falla automáticamente.")
            self._registrar(f"R{self.ronda}: {atacante.nombre} falla crítico")
            return False

        if tirada.es_critico:
            self.ui.exito("  ✨ ¡GOLPE CRÍTICO! ¡Dados de daño dobles!")

        if tirada.total >= defensor.clase_armadura or tirada.es_critico:
            daño_tirada = atacante.tirar_daño(critico=tirada.es_critico)
            daño_real = defensor.recibir_daño(daño_tirada.total)

            self.ui.exito(f"  ¡Impacto! Daño: {daño_tirada}  → {daño_real} daño real")
            self._registrar(f"R{self.ronda}: {atacante.nombre} golpea {defensor.nombre} por {daño_real}")

            if not defensor.esta_vivo:
                self.ui.exito(f"\n  ☠  ¡{defensor.nombre} ha sido derrotado!")
                return True
        else:
            self.ui.alerta(f"  Fallo — {tirada.total} no supera CA {defensor.clase_armadura}")
            self._registrar(f"R{self.ronda}: {atacante.nombre} falla contra {defensor.nombre}")

        return False

    def _accion_defender(self, personaje: Personaje):
        self.ui.log(f"\n  {personaje.nombre} adopta postura defensiva.")
        self.ui.log("  El siguiente ataque enemigo tiene desventaja.")
        personaje.condiciones.append("defendiendo")
        self._registrar(f"R{self.ronda}: {personaje.nombre} se defiende")

    def _accion_pocion(self, personaje: Personaje):
        from mecanicas.dados import Dado
        tirada = Dado(4).con_modificador(2).lanzar_multiples(2)
        recuperados = personaje.curar(tirada.total)
        self.ui.exito(f"\n  🧪 Poción de curación: {tirada}  → recuperas {recuperados} PV")
        self._registrar(f"R{self.ronda}: {personaje.nombre} usa poción, cura {recuperados}")

    def _turno_enemigo(self, enemigo: Enemigo, personaje: Personaje) -> bool:
        """Turno del enemigo (IA básica). Devuelve True si el personaje muere."""
        self.ui.subtitulo(f"👹 Turno de {enemigo.nombre}")

        con_desventaja = "defendiendo" in personaje.condiciones
        if con_desventaja:
            self.ui.log("  (El personaje se está defendiendo — desventaja en el ataque)")
            personaje.condiciones.remove("defendiendo")

        tirada = enemigo.tirar_ataque(desventaja=con_desventaja)
        self.ui.log(f"\n  Tirada de ataque: {tirada}")

        if tirada.es_fallo_critico:
            self.ui.exito("  ¡Fallo crítico del enemigo! Su ataque falla.")
            return False

        if tirada.es_critico:
            self.ui.alerta("  ⚠  ¡GOLPE CRÍTICO ENEMIGO!")

        if tirada.total >= personaje.clase_armadura or tirada.es_critico:
            daño_tirada = enemigo.tirar_daño(critico=tirada.es_critico)
            daño_real = personaje.recibir_daño(daño_tirada.total)

            self.ui.alerta(f"  ¡Impacto! Daño: {daño_tirada}  → {daño_real} daño recibido")
            self._registrar(f"R{self.ronda}: {enemigo.nombre} golpea {personaje.nombre} por {daño_real}")

            if not personaje.esta_vivo:
                self.ui.error(f"\n  ☠  ¡{personaje.nombre} ha caído en combate!")
                return True
        else:
            self.ui.log(f"  Fallo — {tirada.total} no supera tu CA {personaje.clase_armadura}")

        return False

    def simular(self, personaje: Personaje, enemigo: Enemigo) -> bool:
        """
        Ejecuta el combate completo.
        Devuelve True si el personaje gana, False si pierde.
        """
        self.ronda = 0
        self.log_combate = []

        self.ui.titulo(f"⚔  COMBATE: {personaje.nombre.upper()} vs {enemigo.nombre.upper()}")
        self.ui.log(f"\n  {enemigo.descripcion}")
        if enemigo.rasgos:
            self.ui.log(f"  Rasgos: {', '.join(enemigo.rasgos)}")
        self.ui.log("")

        self._mostrar_estado(personaje, enemigo)
        self._pausa(0.5)

        # Iniciativa
        personaje_primero = self._tirada_iniciativa(personaje, enemigo)
        self._pausa(0.5)

        # Bucle de combate
        while personaje.esta_vivo and enemigo.esta_vivo:
            self.ronda += 1
            self.ui.log(f"\n{'─' * 40}")
            self.ui.log(f"  RONDA {self.ronda}")

            if personaje_primero:
                if self._turno_personaje(personaje, enemigo):
                    break
                self._pausa(0.3)
                if enemigo.esta_vivo:
                    if self._turno_enemigo(enemigo, personaje):
                        break
            else:
                if self._turno_enemigo(enemigo, personaje):
                    break
                self._pausa(0.3)
                if personaje.esta_vivo:
                    if self._turno_personaje(personaje, enemigo):
                        break

            self._mostrar_estado(personaje, enemigo)
            self._pausa(0.3)

            # Límite de seguridad: 20 rondas máximo
            if self.ronda >= 20:
                self.ui.alerta("  El combate se prolonga demasiado — ¡empate!")
                return False

        # Resultado
        self.ui.separador("═")
        if personaje.esta_vivo:
            self.ui.exito(f"  🏆 ¡VICTORIA! {personaje.nombre} ha derrotado a {enemigo.nombre}.")

            # Otorgar XP y comprobar subida de nivel
            subio = self.progresion.otorgar_xp(personaje, enemigo.recompensa_xp)

            if not subio:
                nivel_act, xp_sig, faltante = xp_para_siguiente(personaje.xp_total)
                self.ui.log(f"  {barra_xp(personaje.xp_total)}  — faltan {faltante} XP para nivel {nivel_act + 1}")

            guardar_personaje(personaje)
            return True
        else:
            self.ui.error(f"  💀 DERROTA. {personaje.nombre} ha sido derrotado por {enemigo.nombre}.")
            return False
