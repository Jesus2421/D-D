# Creador de personajes de Dungeons & Dragons 5e
import random
import os
def crear_personaje():
    # Atributos
    atributos = {
        "Fuerza": 0,
        "Destreza": 0,
        "Constitución": 0,
        "Inteligencia": 0,
        "Sabiduría": 0,
        "Carisma": 0
    }
    
    # Generar atributos (4d6, descartar el dado más bajo)
    for atributo in atributos:
        dados = [random.randint(1, 6) for _ in range(4)]
        dados.remove(min(dados))
        atributos[atributo] = sum(dados)
    
    # Raza
    razas = ["Humano", "Elfo", "Enano", "Mediano", "Orco"]
    print("Razas disponibles:", ", ".join(razas))
    raza = input("Elige una raza: ")
    
    # Clase
    clases = ["Guerrero", "Mago", "Pícaro", "Clérigo", "Bardo"]
    clase = random.choice(clases)
    
    # Nombre
    nombres = input("Introduce el nombre de tu personaje: ")
    personaje = f"Nombre: {nombres}, Raza: {raza}, Clase: {clase}, Atributos: {atributos}"
    return personaje

def guardar_personaje(personaje):
    with open("personajes.txt", "a") as archivo:
        archivo.write(f"{personaje}\n")

