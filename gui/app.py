# gui/app.py
# Punto de entrada — bucle principal con gestor de pantallas
import sys
import pygame
from typing import Optional
from gui.constantes import ANCHO, ALTO, TITULO, FPS, C
from gui.pantalla_menu import PantallaMenu
from gui.pantalla_creacion import PantallaCreacion
from gui.pantalla_exploracion import PantallaExploracion
from gui.pantalla_combate import PantallaCombate
from mecanicas.personaje import Personaje, cargar_personaje
from Tableros.tablero import Tablero


class Estado:
    MENU             = "menu"
    CREAR_PERSONAJE  = "crear_personaje"
    CARGAR_PERSONAJE = "cargar_personaje"
    EXPLORACION      = "exploracion"
    COMBATE          = "combate"
    SALIR            = "salir"


class App:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption(TITULO)
        self._pantalla = pygame.display.set_mode((ANCHO, ALTO))
        self._reloj    = pygame.time.Clock()
        self._estado   = Estado.MENU
        self._personaje: Optional[Personaje] = None
        self._tablero:   Optional[Tablero]   = None
        self._pantalla_activa = None
        self._cambiar_a(Estado.MENU)

    def _cambiar_a(self, estado: str):
        self._estado = estado

        if estado == Estado.MENU:
            import os
            cargar_cb = lambda: self._cargar_si_existe() if os.path.exists("datos/partida_guardada.json") else None
            self._pantalla_activa = PantallaMenu({
                "nueva_partida":  lambda: self._cambiar_a(Estado.CREAR_PERSONAJE),
                "cargar_partida": cargar_cb,
                "creditos":       lambda: None,
                "salir":          lambda: self._cambiar_a(Estado.SALIR),
            })

        elif estado == Estado.CREAR_PERSONAJE:
            self._pantalla_activa = PantallaCreacion(
                on_completar=self._personaje_creado,
                on_cancelar=lambda: self._cambiar_a(Estado.MENU),
            )

        elif estado == Estado.CARGAR_PERSONAJE:
            if self.cargar_partida():
                self._cambiar_a(self._estado)  # Go to the loaded state
            else:
                self._cambiar_a(Estado.MENU)  # If no save, back to menu

        elif estado == Estado.EXPLORACION:
            if self._personaje is None:
                self._cambiar_a(Estado.MENU)
                return
            self._pantalla_activa = PantallaExploracion(
                personaje=self._personaje,
                tablero=self._tablero,
                on_combate=self._iniciar_combate,
                on_menu=lambda: self._cambiar_a(Estado.MENU),
                on_save=lambda: self.guardar_partida(),
            )
            # Restaurar tablero si existe
            if self._tablero and isinstance(self._pantalla_activa, PantallaExploracion):
                self._pantalla_activa.tablero = self._tablero

        elif estado == Estado.COMBATE:
            if self._personaje is None:
                self._cambiar_a(Estado.MENU)
                return
            self._pantalla_activa = PantallaCombate(
                personaje=self._personaje,
                on_victoria=self._victoria_combate,
                on_derrota=self._derrota_combate,
            )

        elif estado == Estado.SALIR:
            pygame.quit()
            sys.exit()

    def _personaje_creado(self, personaje: Personaje):
        self._personaje = personaje
        self._cambiar_a(Estado.EXPLORACION)

    def _iniciar_combate(self, personaje: Personaje, tablero: Tablero):
        self._personaje = personaje
        self._tablero   = tablero
        self._cambiar_a(Estado.COMBATE)

    def _victoria_combate(self, personaje: Personaje):
        self._personaje = personaje
        # Volver a exploración con el mismo tablero, nuevo enemigo en posición aleatoria
        import random
        if self._tablero:
            nx = random.randint(5, 9)
            ny = random.randint(5, 9)
            self._tablero.colocar_enemigo(nx, ny)
        self._cambiar_a(Estado.EXPLORACION)

    def _derrota_combate(self):
        self._personaje = None
        self._tablero   = None
        self._cambiar_a(Estado.MENU)

    def guardar_partida(self):
        """Guarda la partida actual en un archivo JSON."""
        if self._personaje is None:
            return False
        import json
        import os
        ruta = "datos/partida_guardada.json"
        os.makedirs(os.path.dirname(ruta), exist_ok=True)
        data = {
            "personaje": self._personaje.to_dict(),
            "tablero": self._tablero.to_dict() if self._tablero else None,
            "estado": self._estado,
        }
        with open(ruta, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print("Partida guardada exitosamente.")
        return True

    def _cargar_si_existe(self):
        import os
        if os.path.exists("datos/partida_guardada.json"):
            self._cambiar_a(Estado.CARGAR_PERSONAJE)
        else:
            # Stay in menu or show message, but since no message, just stay
            pass

    def cargar_partida(self):
        """Carga la partida guardada desde el archivo JSON."""
        import json
        import os
        ruta = "datos/partida_guardada.json"
        if not os.path.exists(ruta):
            return False
        try:
            with open(ruta, "r", encoding="utf-8") as f:
                data = json.load(f)
            from mecanicas.personaje import Personaje
            from Tableros.tablero import Tablero
            self._personaje = Personaje.from_dict(data["personaje"])
            if data["tablero"]:
                self._tablero = Tablero.from_dict(data["tablero"])
            else:
                self._tablero = None
            self._estado = data["estado"]
            return True
        except Exception as e:
            print(f"Error loading save: {e}")
            return False

    def ejecutar(self):
        while self._estado != Estado.SALIR:
            dt = self._reloj.tick(FPS) / 1000.0

            for evento in pygame.event.get():
                if evento.type == pygame.QUIT:
                    self._cambiar_a(Estado.SALIR)
                if self._pantalla_activa:
                    self._pantalla_activa.manejar_evento(evento)

            if self._pantalla_activa:
                self._pantalla_activa.actualizar(dt)

            if self._pantalla_activa:
                self._pantalla_activa.dibujar(self._pantalla)

            pygame.display.flip()

        pygame.quit()
        sys.exit()


def main():
    app = App()
    app.ejecutar()


if __name__ == "__main__":
    main()
