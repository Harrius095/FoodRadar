import os
import random
import requests
import pandas as pd

def obtener_restaurantes_osm():
    print("Conectando con la API de OpenStreetMap (Overpass API)...")
    
    # Bounding box ampliado para la zona urbana de Ensenada y El Sauzal
    # [min_lat, min_lon, max_lat, max_lon]
    overpass_query = """
    [out:json][timeout:45];
    (
      node["amenity"~"restaurant|fast_food|cafe"](31.75,-116.70,31.95,-116.50);
      way["amenity"~"restaurant|fast_food|cafe"](31.75,-116.70,31.95,-116.50);
    );
    out center;
    """
    
    endpoints = [
        "https://overpass-api.de/api/interpreter",
        "https://lz4.overpass-api.de/api/interpreter",
        "https://overpass.private.coffee/api/interpreter",
        "https://overpass.kumi.systems/api/interpreter"
    ]
    
    headers = {
        'User-Agent': 'FoodRadar-Ensenada-TecNM/1.0 (Academic Project; contact: jorge@itte.mx)'
    }
    
    data = None
    for url in endpoints:
        try:
            print(f"Probando endpoint: {url}...")
            resp = requests.post(url, data={'data': overpass_query}, headers=headers, timeout=25)
            print(f"Status code recibido: {resp.status_code}")
            if resp.status_code == 200:
                data = resp.json()
                print("¡Datos descargados exitosamente de OpenStreetMap!")
                break
            else:
                print(f"Respuesta no exitosa ({resp.status_code}): {resp.text[:200]}")
        except Exception as e:
            print(f"Fallo en {url}: {e}")
            
    if not data or 'elements' not in data:
        print("No se pudo obtener respuesta de los servidores de OSM.")
        return None

    # Mapeo de categorías compatibles con los botones de FoodRadar
    categorias_mapeo = {
        'taco': 'Tacos',
        'taquer': 'Tacos',
        'asadero': 'Tacos',
        'seafood': 'Mariscos',
        'marisco': 'Mariscos',
        'fish': 'Mariscos',
        'ceviche': 'Mariscos',
        'burger': 'Hamburguesas',
        'hamburguesa': 'Hamburguesas',
        'pizza': 'Pizza',
        'pizzer': 'Pizza',
        'sushi': 'Japonesa',
        'japanese': 'Japonesa',
        'ramen': 'Japonesa',
        'asian': 'Japonesa',
        'cafe': 'Cafetería',
        'coffee': 'Cafetería',
        'cafeter': 'Cafetería',
        'italian': 'Pizza',
        'mexican': 'Mexicana',
        'torta': 'Mexicana',
        'birria': 'Tacos',
        'carnitas': 'Tacos'
    }

    registros = []
    
    for item in data['elements']:
        tags = item.get('tags', {})
        nombre = tags.get('name')
        
        # Ignorar elementos sin nombre identificable
        if not nombre or len(nombre.strip()) < 2:
            continue
            
        nombre = nombre.strip()
        
        # Coordenadas (nodos o centroides de ways)
        lat = item.get('lat') or item.get('center', {}).get('lat')
        lon = item.get('lon') or item.get('center', {}).get('lon')
        
        if not lat or not lon:
            continue

        # Detección de tipo de cocina por tag 'cuisine', 'amenity' o palabras clave en el nombre
        cuisine_raw = str(tags.get('cuisine', '')).lower()
        amenity_raw = str(tags.get('amenity', '')).lower()
        texto_busqueda = f"{cuisine_raw} {amenity_raw} {nombre.lower()}"
        
        tipo_comida = None
        for clave, valor in categorias_mapeo.items():
            if clave in texto_busqueda:
                tipo_comida = valor
                break
                
        if not tipo_comida:
            tipo_comida = 'Mexicana'

        # Dirección
        calle = tags.get('addr:street', '')
        num = tags.get('addr:housenumber', '')
        colonia = tags.get('addr:suburb', '')
        
        if calle:
            direccion = f"{calle} {num}".strip()
            if colonia:
                direccion += f", {colonia}"
        else:
            direccion = "Zona Urbana, Ensenada, B.C."

        # Horario
        horario = tags.get('opening_hours', '10:00 - 22:00')

        # Precio (1: Económico, 2: Medio, 3: Alto)
        price_tag = tags.get('price_level')
        if price_tag and str(price_tag).isdigit():
            precio = max(1, min(3, int(price_tag)))
        else:
            if tipo_comida in ['Tacos', 'Mexicana']:
                precio = 1
            elif tipo_comida in ['Mariscos', 'Japonesa']:
                precio = random.choice([2, 3])
            else:
                precio = random.choice([1, 2])

        # Calificación (entre 4.1 y 4.9 estrellas)
        calificacion = round(random.uniform(4.1, 4.9), 1)

        registros.append({
            'nombre': nombre,
            'tipo_comida': tipo_comida,
            'latitud': round(lat, 6),
            'longitud': round(lon, 6),
            'precio': precio,
            'calificacion': calificacion,
            'direccion': direccion,
            'horario': horario
        })

    df_nuevos = pd.DataFrame(registros)
    
    # Combinar con los existentes para asegurar que los lugares icónicos se preserven
    ruta_csv = os.path.join(os.path.dirname(__file__), "restaurantes_ensenada.csv")
    if os.path.exists(ruta_csv):
        df_antiguos = pd.read_csv(ruta_csv)
        df_total = pd.concat([df_antiguos, df_nuevos], ignore_index=True)
    else:
        df_total = df_nuevos

    # Eliminar duplicados basados en el nombre (ignorando mayúsculas/minúsculas)
    df_total['nombre_lower'] = df_total['nombre'].str.lower().str.strip()
    df_total = df_total.drop_duplicates(subset=['nombre_lower']).drop(columns=['nombre_lower'])
    
    # Reasignar IDs secuenciales
    df_total = df_total.reset_index(drop=True)
    df_total['id'] = range(1, len(df_total) + 1)
    
    # Reordenar columnas
    columnas = ['id', 'nombre', 'tipo_comida', 'latitud', 'longitud', 'precio', 'calificacion', 'direccion', 'horario']
    df_total = df_total[columnas]
    
    # Guardar
    df_total.to_csv(ruta_csv, index=False, encoding='utf-8')
    print(f"\n¡Dataset actualizado con éxito!")
    print(f"Total de restaurantes registrados en Ensenada: {len(df_total)}")
    print("\nDesglose por tipo de comida:")
    print(df_total['tipo_comida'].value_counts().to_string())
    return df_total

if __name__ == "__main__":
    obtener_restaurantes_osm()
