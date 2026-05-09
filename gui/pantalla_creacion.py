# gui/pantalla_creacion.py
# Pantalla de creación de personaje — flujo por pasos
import pygame
from typing import Callable, Optional, List
from gui.constantes import C, G, Fuente, ANCHO, ALTO
from gui.widgets import (
    Boton, TarjetaSeleccion, InputTexto, BarraStat,
    dibujar_texto, dibujar_rect_redondeado, dibujar_linea_decorativa,
)
from mecanicas.personaje import Personaje, RAZAS, CLASES, guardar_personaje
from mecanicas.dados import generar_atributo_4d6, modificador, signo


# Pasos del flujo de creación
PASO_NOMBRE    = 0
PASO_RAZA      = 1
PASO_CLASE     = 2
PASO_ATRIBUTOS = 3
PASO_RESUMEN   = 4


class PantallaCreacion:
    """
    Creación de personaje en 5 pasos:
    0. Nombre
    1. Raza
    2. Clase
    3. Generación de atributos
    4. Resumen y confirmación
    """

    def __init__(self, on_completar: Callable[[Personaje], None], on_cancelar: Callable):
        self.on_completar = on_completar
        self.on_cancelar  = on_cancelar

        self._paso = PASO_NOMBRE
        self._tiempo = 0.0

        # Datos acumulados
        self._nombre       = ""
        self._raza         = ""
        self._clase        = ""
        self._atributos    = {}   # {nombre: valor}
        self._tiradas_raw  = {}   # {nombre: [d1,d2,d3,d4]}
        self._personaje: Optional[Personaje] = None

        # Fuentes
        self._f_titulo   = Fuente.titulo()
        self._f_sub      = Fuente.subtitulo()
        self._f_cuerpo   = Fuente.cuerpo()
        self._f_pequeña  = Fuente.pequeña()
        self._f_mono     = Fuente.mono()

        # Widgets por paso
        self._input_nombre: Optional[InputTexto] = None
        self._tarjetas_raza: List[TarjetaSeleccion] = []
        self._tarjetas_clase: List[TarjetaSeleccion] = []
        self._botones: List[Boton] = []

        self._inicializar_paso()

    # ── Inicialización de pasos ────────────────────────────────────────────

    def _inicializar_paso(self):
        self._botones = []
        cx = ANCHO // 2

        if self._paso == PASO_NOMBRE:
            self._input_nombre = InputTexto(
                pygame.Rect(cx - 200, 340, 400, 48),
                placeholder="Ej: Aragorn, Gandalf...",
                max_chars=24,
            )
            self._botones.append(Boton(
                pygame.Rect(cx - 140, 430, 280, 46),
                "Continuar →",
                on_click=self._avanzar,
                primario=True,
            ))
            self._botones.append(Boton(
                pygame.Rect(cx - 140, 490, 280, 40),
                "← Cancelar",
                on_click=self.on_cancelar,
            ))

        elif self._paso == PASO_RAZA:
            self._tarjetas_raza = self._crear_tarjetas(
                list(RAZAS.keys()),
                lambda k: RAZAS[k]["descripcion"],
                self._seleccionar_raza,
                y_inicio=230,
            )
            # Restaurar selección previa si el jugador volvió atrás
            for t in self._tarjetas_raza:
                t.seleccionada = (t.valor == self._raza)
            self._botones = self._botones_navegacion()

        elif self._paso == PASO_CLASE:
            self._tarjetas_clase = self._crear_tarjetas(
                list(CLASES.keys()),
                lambda k: CLASES[k]["descripcion"],
                self._seleccionar_clase,
                y_inicio=230,
            )
            # Restaurar selección previa si el jugador volvió atrás
            for t in self._tarjetas_clase:
                t.seleccionada = (t.valor == self._clase)
            self._botones = self._botones_navegacion()

        elif self._paso == PASO_ATRIBUTOS:
            self._generar_atributos()
            self._botones = self._botones_navegacion(con_retirar=True)

        elif self._paso == PASO_RESUMEN:
            self._construir_personaje()
            self._botones.append(Boton(
                pygame.Rect(cx - 300, ALTO - 90, 280, 46),
                "← Volver a editar",
                on_click=self._retroceder,
            ))
            self._botones.append(Boton(
                pygame.Rect(cx + 20, ALTO - 90, 280, 46),
                "¡Comenzar aventura! →",
                on_click=self._confirmar,
                primario=True,
            ))

    def _crear_tarjetas(
        self,
        claves: List[str],
        desc_fn: Callable,
        on_select: Callable,
        y_inicio: int,
    ) -> List[TarjetaSeleccion]:
        n      = len(claves)
        ancho  = 200
        alto   = 130
        gap    = 16
        total  = n * ancho + (n - 1) * gap
        x0     = (ANCHO - total) // 2

        tarjetas = []
        for i, clave in enumerate(claves):
            rect = pygame.Rect(x0 + i * (ancho + gap), y_inicio, ancho, alto)
            t = TarjetaSeleccion(
                rect, clave, desc_fn(clave), clave, on_select=on_select
            )
            tarjetas.append(t)
        return tarjetas

    def _botones_navegacion(self, con_retirar: bool = False) -> List[Boton]:
        cx = ANCHO // 2
        botones = []
        if self._paso > PASO_NOMBRE:
            botones.append(Boton(
                pygame.Rect(cx - 300, ALTO - 90, 180, 46),
                "← Atrás",
                on_click=self._retroceder,
            ))
        botones.append(Boton(
            pygame.Rect(cx + 120, ALTO - 90, 180, 46),
            "Continuar →",
            on_click=self._avanzar,
            primario=True,
        ))
        if con_retirar:
            botones.append(Boton(
                pygame.Rect(cx - 90, ALTO - 90, 180, 46),
                "🎲 Volver a tirar",
                on_click=self._generar_atributos,
            ))
        return botones

    # ── Selección ─────────────────────────────────────────────────────────

    def _seleccionar_raza(self, valor: str):
        self._raza = valor
        for t in self._tarjetas_raza:
            t.seleccionada = (t.valor == valor)

    def _seleccionar_clase(self, valor: str):
        self._clase = valor
        for t in self._tarjetas_clase:
            t.seleccionada = (t.valor == valor)

    def _generar_atributos(self):
        nombres = ["Fuerza", "Destreza", "Constitución",
                   "Inteligencia", "Sabiduría", "Carisma"]
        self._atributos   = {}
        self._tiradas_raw = {}
        for nombre in nombres:
            dados, valor = generar_atributo_4d6()
            self._atributos[nombre]   = valor
            self._tiradas_raw[nombre] = dados

    def _construir_personaje(self):
        if not all([self._nombre, self._raza, self._clase, self._atributos]):
            return
        self._personaje = Personaje(
            nombre=self._nombre,
            raza=self._raza,
            clase=self._clase,
            fuerza=self._atributos.get("Fuerza", 10),
            destreza=self._atributos.get("Destreza", 10),
            constitucion=self._atributos.get("Constitución", 10),
            inteligencia=self._atributos.get("Inteligencia", 10),
            sabiduria=self._atributos.get("Sabiduría", 10),
            carisma=self._atributos.get("Carisma", 10),
        )

    # ── Navegación ────────────────────────────────────────────────────────

    def _avanzar(self):
        # Validaciones por paso
        if self._paso == PASO_NOMBRE:
            nombre = self._input_nombre.texto.strip() if self._input_nombre else ""
            if not nombre:
                return
            self._nombre = nombre
        elif self._paso == PASO_RAZA and not self._raza:
            return
        elif self._paso == PASO_CLASE and not self._clase:
            return

        self._paso += 1
        self._inicializar_paso()

    def _retroceder(self):
        if self._paso > PASO_NOMBRE:
            self._paso -= 1
            self._inicializar_paso()

    def _confirmar(self):
        if self._personaje:
            guardar_personaje(self._personaje)
            self.on_completar(self._personaje)

    # ── Eventos ───────────────────────────────────────────────────────────

    def manejar_evento(self, evento: pygame.event.Event):
        if self._input_nombre:
            self._input_nombre.manejar_evento(evento)

        # Solo procesar las tarjetas del paso activo — evita que
        # tarjetas de pasos anteriores intercepten clicks del paso actual
        tarjetas_activas = []
        if self._paso == PASO_RAZA:
            tarjetas_activas = self._tarjetas_raza
        elif self._paso == PASO_CLASE:
            tarjetas_activas = self._tarjetas_clase

        for t in tarjetas_activas:
            t.manejar_evento(evento)

        for b in self._botones:
            b.manejar_evento(evento)

        # ENTER avanza en el paso de nombre
        if evento.type == pygame.KEYDOWN:
            if evento.key == pygame.K_RETURN and self._paso == PASO_NOMBRE:
                self._avanzar()
            elif evento.key == pygame.K_ESCAPE:
                self.on_cancelar()

    def actualizar(self, dt: float):
        self._tiempo += dt
        if self._input_nombre:
            self._input_nombre.actualizar(dt)

    # ── Dibujo ────────────────────────────────────────────────────────────

    def dibujar(self, surface: pygame.Surface):
        surface.fill(C.FONDO)
        self._dibujar_cabecera(surface)
        self._dibujar_indicador_pasos(surface)

        if self._paso == PASO_NOMBRE:
            self._dibujar_paso_nombre(surface)
        elif self._paso == PASO_RAZA:
            self._dibujar_paso_seleccion(surface, "Elige tu raza",
                                          self._tarjetas_raza, RAZAS,
                                          self._raza, "rasgos")
        elif self._paso == PASO_CLASE:
            self._dibujar_paso_seleccion(surface, "Elige tu clase",
                                          self._tarjetas_clase, CLASES,
                                          self._clase, "salvaciones")
        elif self._paso == PASO_ATRIBUTOS:
            self._dibujar_paso_atributos(surface)
        elif self._paso == PASO_RESUMEN:
            self._dibujar_paso_resumen(surface)

        for b in self._botones:
            b.dibujar(surface)

    def _dibujar_cabecera(self, surface: pygame.Surface):
        pygame.draw.line(surface, C.BORDE, (0, 70), (ANCHO, 70), 1)
        dibujar_texto(surface, "CREACIÓN DE PERSONAJE", self._f_titulo,
                      C.ORO, ANCHO // 2, 36, centrado=True, centrado_v=True)

    def _dibujar_indicador_pasos(self, surface: pygame.Surface):
        pasos = ["Nombre", "Raza", "Clase", "Atributos", "Resumen"]
        n   = len(pasos)
        gap = 160
        x0  = ANCHO // 2 - (n - 1) * gap // 2
        y   = 105

        for i, nombre in enumerate(pasos):
            x = x0 + i * gap
            activo     = (i == self._paso)
            completado = (i < self._paso)

            # Círculo indicador
            color_circulo = C.ORO if activo else (C.VERDE if completado else C.BORDE)
            pygame.draw.circle(surface, color_circulo, (x, y), 8,
                               width=0 if activo else 2)
            if completado:
                # Tick de completado
                dibujar_texto(surface, "✓", self._f_pequeña, C.VERDE,
                              x, y, centrado=True, centrado_v=True)
            elif activo:
                dibujar_texto(surface, str(i + 1), self._f_pequeña, C.FONDO,
                              x, y, centrado=True, centrado_v=True)

            # Etiqueta
            color_label = C.ORO if activo else (C.TEXTO_SEC if completado else C.TEXTO_TENUE)
            dibujar_texto(surface, nombre, self._f_pequeña, color_label,
                          x, y + 16, centrado=True)

            # Línea conectora
            if i < n - 1:
                color_linea = C.ORO_OSCURO if completado else C.BORDE
                pygame.draw.line(surface, color_linea,
                                 (x + 10, y), (x + gap - 10, y), 1)

    def _dibujar_paso_nombre(self, surface: pygame.Surface):
        cx = ANCHO // 2
        dibujar_texto(surface, "¿Cómo se llama tu personaje?",
                      self._f_sub, C.TEXTO, cx, 270, centrado=True)
        dibujar_texto(surface, "Este nombre quedará grabado en las crónicas.",
                      self._f_pequeña, C.TEXTO_SEC, cx, 300, centrado=True)
        if self._input_nombre:
            self._input_nombre.dibujar(surface)

    def _dibujar_paso_seleccion(
        self,
        surface: pygame.Surface,
        titulo: str,
        tarjetas: List[TarjetaSeleccion],
        catalogo: dict,
        seleccion: str,
        clave_extra: str,
    ):
        cx = ANCHO // 2
        dibujar_texto(surface, titulo, self._f_sub, C.TEXTO,
                      cx, 170, centrado=True)

        for t in tarjetas:
            t.dibujar(surface)

        # Panel de detalle de la selección actual
        if seleccion and seleccion in catalogo:
            info = catalogo[seleccion]
            panel = pygame.Rect(cx - 400, 390, 800, 170)
            dibujar_rect_redondeado(surface, C.FONDO_PANEL, panel,
                                     radio=G.RADIO_PANEL,
                                     borde=G.GROSOR_BORDE, color_borde=C.BORDE)

            dibujar_texto(surface, seleccion, self._f_sub, C.ORO,
                          panel.x + G.PADDING, panel.y + 16)

            extra = info.get(clave_extra, [])
            if isinstance(extra, list):
                extra_str = "  ·  ".join(extra)
            else:
                extra_str = str(extra)

            dibujar_texto(surface, extra_str, self._f_pequeña, C.TEXTO_SEC,
                          panel.x + G.PADDING, panel.y + 48,
                          max_ancho=panel.width - 40)

            # Bonus de atributos si es raza
            bonuses = info.get("bonus_atributos", {})
            if bonuses:
                bonus_str = "  ".join(
                    f"{k[:3].upper()} {'+' if v >= 0 else ''}{v}"
                    for k, v in bonuses.items()
                )
                dibujar_texto(surface, bonus_str, self._f_mono, C.ORO,
                              panel.x + G.PADDING, panel.y + 80)

            # Dado de golpe si es clase
            dado_golpe = info.get("dado_golpe")
            if dado_golpe:
                dibujar_texto(surface, f"Dado de golpe: d{dado_golpe}",
                              self._f_pequeña, C.TEXTO_SEC,
                              panel.x + G.PADDING, panel.y + 80)

        elif not seleccion:
            dibujar_texto(surface, "Selecciona una opción para ver los detalles.",
                          self._f_pequeña, C.TEXTO_TENUE, cx, 420, centrado=True)

    def _dibujar_paso_atributos(self, surface: pygame.Surface):
        cx = ANCHO // 2
        dibujar_texto(surface, "Atributos generados (4d6, descarta el menor)",
                      self._f_sub, C.TEXTO, cx, 170, centrado=True)

        nombres = ["Fuerza", "Destreza", "Constitución",
                   "Inteligencia", "Sabiduría", "Carisma"]
        abrevs  = ["FUE", "DES", "CON", "INT", "SAB", "CAR"]

        # Dos columnas de 3
        col_ancho = 340
        x_izq = cx - col_ancho - 20
        x_der = cx + 20
        y0 = 230

        for i, (nombre, abrev) in enumerate(zip(nombres, abrevs)):
            x = x_izq if i < 3 else x_der
            y = y0 + (i % 3) * 100

            valor = self._atributos.get(nombre, 10)
            mod   = modificador(valor)
            dados = self._tiradas_raw.get(nombre, [])

            # Panel de atributo
            panel = pygame.Rect(x, y, col_ancho, 84)
            dibujar_rect_redondeado(surface, C.FONDO_PANEL, panel,
                                     radio=G.RADIO_PANEL,
                                     borde=G.GROSOR_BORDE, color_borde=C.BORDE)

            # Nombre abreviado
            dibujar_texto(surface, abrev, self._f_sub, C.TEXTO_SEC,
                          panel.x + 16, panel.y + 14)

            # Nombre completo
            dibujar_texto(surface, nombre, self._f_pequeña, C.TEXTO_TENUE,
                          panel.x + 16, panel.y + 40)

            # Valor grande
            color_val = C.ORO if valor >= 15 else (C.TEXTO if valor >= 10 else C.ROJO)
            dibujar_texto(surface, str(valor), self._f_titulo, color_val,
                          panel.x + 110, panel.centery, centrado=True, centrado_v=True)

            # Modificador
            color_mod = C.VERDE if mod > 0 else (C.ROJO if mod < 0 else C.TEXTO_SEC)
            dibujar_texto(surface, f"({signo(mod)})", self._f_cuerpo, color_mod,
                          panel.x + 175, panel.centery, centrado_v=True)

            # Tiradas en mono
            if dados:
                descartado = min(dados)
                copia = dados.copy()
                copia.remove(descartado)
                partes = []
                dados_completos = list(dados)
                usados = list(copia)

                dados_str_list = []
                for d in dados_completos:
                    if d == descartado and descartado not in usados:
                        dados_str_list.append(f"[{d}]")
                        descartado = None  # Solo tachar uno
                    else:
                        dados_str_list.append(str(d))
                        if d in usados:
                            usados.remove(d)

                dados_str = " ".join(dados_str_list)
                dibujar_texto(surface, dados_str, self._f_pequeña, C.TEXTO_TENUE,
                              panel.x + 230, panel.centery, centrado_v=True)

        # Suma total de atributos
        total = sum(self._atributos.values())
        dibujar_texto(surface, f"Suma total: {total}",
                      self._f_cuerpo, C.TEXTO_SEC, cx, ALTO - 140, centrado=True)

    def _dibujar_paso_resumen(self, surface: pygame.Surface):
        if not self._personaje:
            return
        p   = self._personaje
        cx  = ANCHO // 2

        dibujar_texto(surface, "Resumen del personaje",
                      self._f_sub, C.TEXTO, cx, 160, centrado=True)
        dibujar_linea_decorativa(surface, cx, 192, ancho=240)

        # Panel principal centrado
        panel = pygame.Rect(cx - 380, 210, 760, 380)
        dibujar_rect_redondeado(surface, C.FONDO_PANEL, panel,
                                 radio=G.RADIO_PANEL,
                                 borde=G.GROSOR_BORDE, color_borde=C.BORDE)

        # Nombre grande
        dibujar_texto(surface, p.nombre, self._f_titulo, C.ORO,
                      panel.centerx, panel.y + 36, centrado=True)
        dibujar_texto(surface, f"{p.raza}  ·  {p.clase}  ·  Nivel 1",
                      self._f_sub, C.TEXTO_SEC,
                      panel.centerx, panel.y + 76, centrado=True)

        # Línea divisora
        pygame.draw.line(surface, C.BORDE,
                         (panel.x + 40, panel.y + 100),
                         (panel.right - 40, panel.y + 100), 1)

        # Stats de combate
        stats = [
            ("PV", p.vida_maxima),
            ("CA", p.clase_armadura),
            ("ATK", signo(p.bonus_ataque)),
        ]
        n_stats = len(stats)
        for i, (etiq, val) in enumerate(stats):
            sx = panel.x + 80 + i * (panel.width - 160) // (n_stats - 1) - 40
            dibujar_texto(surface, str(val), self._f_titulo, C.ORO,
                          sx + 40, panel.y + 138, centrado=True)
            dibujar_texto(surface, etiq, self._f_pequeña, C.TEXTO_SEC,
                          sx + 40, panel.y + 168, centrado=True)

        # Línea divisora
        pygame.draw.line(surface, C.BORDE,
                         (panel.x + 40, panel.y + 190),
                         (panel.right - 40, panel.y + 190), 1)

        # Atributos en dos filas
        attrs = [
            ("FUE", p.fuerza), ("DES", p.destreza), ("CON", p.constitucion),
            ("INT", p.inteligencia), ("SAB", p.sabiduria), ("CAR", p.carisma),
        ]
        col_ancho = (panel.width - 80) // 6
        for i, (abrev, val) in enumerate(attrs):
            ax = panel.x + 40 + i * col_ancho
            ay = panel.y + 220
            mod = modificador(val)
            color = C.ORO if val >= 15 else (C.TEXTO if val >= 10 else C.ROJO)
            dibujar_texto(surface, str(val), self._f_sub, color,
                          ax + col_ancho // 2, ay, centrado=True)
            dibujar_texto(surface, f"({signo(mod)})", self._f_pequeña, C.TEXTO_SEC,
                          ax + col_ancho // 2, ay + 26, centrado=True)
            dibujar_texto(surface, abrev, self._f_pequeña, C.TEXTO_TENUE,
                          ax + col_ancho // 2, ay + 46, centrado=True)

        # Rasgos de raza
        rasgos = RAZAS.get(p.raza, {}).get("rasgos", [])
        if rasgos:
            dibujar_texto(surface, "Rasgos: " + "  ·  ".join(rasgos),
                          self._f_pequeña, C.TEXTO_SEC,
                          panel.centerx, panel.y + 320, centrado=True,
                          max_ancho=panel.width - 80)
