"""
Gestor centralizado de carga de assets gráficos.
Cachea sprites para evitar recargas innecesarias.
"""

import pygame
import os
from typing import Optional, Dict, Tuple

class AssetLoader:
    """Cargador de sprites con caché."""
    
    def __init__(self, base_path: str = "assets/Dungeon Crawl Stone Soup Full"):
        self.base_path = base_path
        self.cache: Dict[str, pygame.Surface] = {}
        
        # Verificar que la carpeta existe
        if not os.path.exists(self.base_path):
            print(f"⚠️  Carpeta de assets no encontrada: {self.base_path}")
    
    def cargar_sprite(self, ruta: str, escala: Optional[Tuple[int, int]] = None) -> Optional[pygame.Surface]:
        """
        Carga un sprite desde la ruta relativa.
        
        Args:
            ruta: Ruta relativa dentro de assets (ej: "player/base/human.png")
            escala: Tupla (ancho, alto) para escalar la imagen
        
        Returns:
            Superficie de Pygame o None si falla
        """
        cache_key = f"{ruta}:{escala}" if escala else ruta
        
        # Devolver del caché si existe
        if cache_key in self.cache:
            return self.cache[cache_key]
        
        ruta_completa = os.path.join(self.base_path, ruta)
        
        try:
            img = pygame.image.load(ruta_completa).convert_alpha()
            
            if escala:
                img = pygame.transform.scale(img, escala)
            
            self.cache[cache_key] = img
            return img
            
        except FileNotFoundError:
            print(f"❌ Sprite no encontrado: {ruta_completa}")
            return None
        except Exception as e:
            print(f"❌ Error cargando {ruta}: {e}")
            return None
    
    def cargar_lote(self, rutas: Dict[str, str], escala: Optional[Tuple[int, int]] = None) -> Dict[str, Optional[pygame.Surface]]:
        """
        Carga varios sprites a la vez.
        
        Args:
            rutas: Dict con {nombre: ruta_relativa}
            escala: Tamaño a aplicar a todos
        
        Returns:
            Dict con {nombre: Surface}
        """
        resultado = {}
        for nombre, ruta in rutas.items():
            resultado[nombre] = self.cargar_sprite(ruta, escala)
        return resultado
    
    def limpiar_cache(self):
        """Libera memoria del caché."""
        self.cache.clear()


# Instancia global (singleton)
_loader: Optional[AssetLoader] = None

def obtener_loader() -> AssetLoader:
    """Obtiene la instancia global del loader."""
    global _loader
    if _loader is None:
        _loader = AssetLoader()
    return _loader