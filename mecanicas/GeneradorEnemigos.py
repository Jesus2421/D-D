#Generador de enemigos para Dungeons & Dragons 5e
import random
def generar_enemigo():
    enemigos = ["Goblin", "Orco", "Troll", "Esqueleto", "Zombi"]
    enemigo = random.choice(enemigos)
    return enemigo