# FoodRadar 🍽️📍

Sistema de recomendación de restaurantes cercanos en Ensenada basado en Inteligencia Artificial (K-Nearest Neighbors) mediante un bot de Telegram.

## Estructura del Proyecto

- `restaurantes_ensenada.csv`: Dataset con información de restaurantes (ubicación, precio, tipo de cocina, calificación, dirección y horario).
- `foodradar_knn.py`: Motor de recomendación con `scikit-learn` (algoritmo KNN con cálculo geodésico Haversine y normalización MinMaxScaler).
- `bot.py`: Interfaz conversacional en Telegram (`python-telegram-bot`) con botones interactivos y captura de ubicación por GPS.
- `requirements.txt`: Dependencias del proyecto.

## Instalación

1. Instalar las dependencias:
   ```bash
   pip install -r requirements.txt
   ```

2. Probar el modelo KNN de forma independiente:
   ```bash
   python foodradar_knn.py
   ```

3. Configurar el bot de Telegram:
   - Habla con `@BotFather` en Telegram y crea un bot con `/newbot`.
   - Copia el token que te entregue.
   - Abre `bot.py` y pega tu token en la variable `TOKEN_BOT`.

4. Iniciar el bot:
   ```bash
   python bot.py
   ```
