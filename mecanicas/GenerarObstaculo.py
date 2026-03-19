#Generar obstaculo para Dungeons & Dragons 5e
import random
def generar_obstaculo():
    obstaculos = ["Pared de piedra", "Trampa de pinchos", "Lago de ácido", "Foso sin fondo", "Muro de fuego"]
    obstaculo = random.choice(obstaculos)
    return obstaculo