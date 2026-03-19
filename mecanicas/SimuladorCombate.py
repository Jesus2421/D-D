# Simulador de combate de Dungeons & Dragons 5e
import random
def SIMULADOR_COMBATE(PERSONAJE, ENEMIGO):
    print(f"¡{PERSONAJE} se enfrenta a {ENEMIGO}!")
    # Aquí podrías implementar la lógica de combate, tiradas de dados, etc.
    # Por ahora, solo simularé un resultado aleatorio.
    resultado = random.choice(["victoria", "derrota"])
    print(f"El resultado del combate es: {resultado}")
    