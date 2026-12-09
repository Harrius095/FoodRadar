import numpy as np
import pandas as pd
from math import radians, cos, sin, asin, sqrt
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import MinMaxScaler

def calcular_distancia_haversine(lat1, lon1, lat2, lon2):
    """
    Calcula la distancia geodésica en kilómetros entre dos puntos
    usando la fórmula de Haversine.
    """
    R = 6371.0  # Radio de la Tierra en kilómetros
    lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
    
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    
    a = sin(dlat / 2)**2 + cos(lat1) * cos(lat2) * sin(dlon / 2)**2
    c = 2 * asin(sqrt(a))
    return R * c


class FoodRadarRecommender:
    def __init__(self, dataset_path="restaurantes_ensenada.csv"):
        self.df = pd.read_csv(dataset_path)
        self.scaler = MinMaxScaler()
        self.categorias_comida = sorted(self.df['tipo_comida'].unique().tolist())
        
    def recomendar(self, user_lat, user_lon, tipo_deseado, presupuesto_deseado, k=3, radio_max_km=5.0):
        """
        Genera el Top K de restaurantes recomendados mediante KNN basado en contenido.
        
        Parámetros:
        - user_lat, user_lon: Coordenadas del usuario
        - tipo_deseado: Categoría de comida (ej. 'Hamburguesas', 'Tacos', 'Mariscos')
        - presupuesto_deseado: 1 (Económico), 2 (Medio), 3 (Alto)
        - k: Número de recomendaciones a devolver (por defecto 3)
        - radio_max_km: Distancia máxima en km (por defecto 5.0 km)
        """
        datos = self.df.copy()
        
        # 1. Calcular distancia en kilómetros para cada restaurante
        datos['distancia_km'] = datos.apply(
            lambda r: calcular_distancia_haversine(user_lat, user_lon, r['latitud'], r['longitud']),
            axis=1
        )
        
        # 2. Filtrar por radio de distancia máximo preferido
        if radio_max_km and radio_max_km > 0:
            candidatos_radio = datos[datos['distancia_km'] <= radio_max_km].copy()
            # Si hay suficientes opciones dentro del radio, usamos el subconjunto
            if len(candidatos_radio) >= k:
                datos = candidatos_radio
            else:
                # Si hay menos de k, expandimos ordenando por distancia para asegurar resultados cercanos
                datos = datos.sort_values(by='distancia_km').copy()
        
        datos = datos.reset_index(drop=True)
        
        # 3. Codificar One-Hot del tipo de comida
        for cat in self.categorias_comida:
            datos[f'cat_{cat}'] = (datos['tipo_comida'] == cat).astype(float)
            
        # Columnas numéricas a escalar
        columnas_numericas = ['distancia_km', 'precio', 'calificacion']
        columnas_categorias = [f'cat_{cat}' for cat in self.categorias_comida]
        
        # 4. Normalizar características entre 0 y 1
        caracteristicas_num = self.scaler.fit_transform(datos[columnas_numericas])
        caracteristicas_cat = datos[columnas_categorias].values
        
        # Ponderación de importancia:
        # Se asigna un peso alto a la cercanía física para evitar sugerencias lejanas
        peso_distancia = 3.0    # Mayor prioridad a la distancia física más corta
        peso_precio = 1.0       # Coincidencia de presupuesto
        peso_calificacion = 0.8 # Calidad del restaurante
        peso_categoria = 2.5    # Alta coincidencia con el tipo de comida deseado
        
        # Aplicar pesos al dataset
        caracteristicas_num[:, 0] *= peso_distancia     # Distancia
        caracteristicas_num[:, 1] *= peso_precio        # Precio
        caracteristicas_num[:, 2] *= peso_calificacion  # Calificación
        caracteristicas_cat *= peso_categoria          # Categoría
        
        # Matriz final de entrenamiento
        X = np.hstack([caracteristicas_num, caracteristicas_cat])
        
        # 5. Construir el vector objetivo del usuario ideal
        # Distancia deseada = 0 km (lo más cercano posible)
        # Precio deseado = presupuesto del usuario (1, 2 o 3)
        # Calificación deseada = 5.0 (máxima calificación posible)
        df_usuario_num = pd.DataFrame(
            [[0.0, float(presupuesto_deseado), 5.0]],
            columns=columnas_numericas
        )
        vector_usuario_num = self.scaler.transform(df_usuario_num)
        
        # Aplicar los mismos pesos al vector del usuario
        vector_usuario_num[:, 0] *= peso_distancia
        vector_usuario_num[:, 1] *= peso_precio
        vector_usuario_num[:, 2] *= peso_calificacion
        
        # One-hot para la categoría deseada por el usuario
        vector_usuario_cat = np.zeros((1, len(self.categorias_comida)))
        if tipo_deseado in self.categorias_comida:
            idx = self.categorias_comida.index(tipo_deseado)
            vector_usuario_cat[0, idx] = 1.0 * peso_categoria
            
        vector_usuario = np.hstack([vector_usuario_num, vector_usuario_cat])
        
        # 6. Ajustar modelo KNN y buscar los k vecinos más cercanos
        knn = NearestNeighbors(n_neighbors=min(k, len(datos)), metric='euclidean')
        knn.fit(X)
        
        distancias_knn, indices = knn.kneighbors(vector_usuario)
        
        # 7. Extraer y formatear resultados
        recomendaciones = datos.iloc[indices[0]].copy()
        recomendaciones['similitud_score'] = np.round(1 / (1 + distancias_knn[0]), 3)
        recomendaciones['distancia_km'] = np.round(recomendaciones['distancia_km'], 2)
        
        columnas_salida = [
            'id', 'nombre', 'tipo_comida', 'precio', 
            'calificacion', 'distancia_km', 'direccion', 'horario', 'similitud_score'
        ]
        return recomendaciones[columnas_salida]


# --- PRUEBA INDEPENDIENTE DEL MODELO ---
if __name__ == "__main__":
    import os
    ruta_csv = os.path.join(os.path.dirname(__file__), "restaurantes_ensenada.csv")
    recom = FoodRadarRecommender(ruta_csv)
    
    # Coordenadas de prueba en Ensenada (ej. Parque Revolución)
    lat_usuario = 31.865412
    lon_usuario = -116.618451
    
    tipo_comida = "Hamburguesas"
    presupuesto = 1  # 1 = Económico
    
    print("\n--- PRUEBA DE CONSULTA DE USUARIO ---")
    print(f"Ubicación: ({lat_usuario}, {lon_usuario})")
    print(f"Preferencia: {tipo_comida}")
    print(f"Presupuesto: Económico (1)")
    print("Buscando las 3 mejores opciones con KNN...\n")
    
    top_3 = recom.recomendar(
        user_lat=lat_usuario,
        user_lon=lon_usuario,
        tipo_deseado=tipo_comida,
        presupuesto_deseado=presupuesto,
        k=3
    )
    
    print("=" * 70)
    print("TOP 3 RECOMENDACIONES DE FOODRADAR (KNN)")
    print("=" * 70)
    for i, (_, row) in enumerate(top_3.iterrows(), 1):
        precio_simbolo = "$" * int(row['precio'])
        print(f"{i}. {row['nombre']} ({row['tipo_comida']})")
        print(f"   Distancia: {row['distancia_km']} km | Precio: {precio_simbolo} | Rating: {row['calificacion']}/5.0")
        print(f"   Direccion: {row['direccion']}")
        print(f"   Horario:   {row['horario']}")
        print(f"   Similitud KNN: {row['similitud_score']}")
        print("-" * 70)
