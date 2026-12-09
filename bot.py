import os
import logging
from telegram import (
    Update,
    ReplyKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardRemove,
    InlineKeyboardMarkup,
    InlineKeyboardButton
)
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ConversationHandler,
    ContextTypes,
    filters
)
from foodradar_knn import FoodRadarRecommender

# Configuración de logs
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

# =====================================================================
# CONFIGURACIÓN DEL TOKEN
# Pega aquí el token que te entregó @BotFather en Telegram
# =====================================================================
TOKEN_BOT = os.getenv("TELEGRAM_BOT_TOKEN", "")

# Cargar dataset de forma relativa al archivo actual
DIR_ACTUAL = os.path.dirname(os.path.abspath(__file__))
RUTA_CSV = os.path.join(DIR_ACTUAL, "restaurantes_ensenada.csv")
recom = FoodRadarRecommender(RUTA_CSV)

# Estados de la conversación
UBICACION, TIPO_COMIDA, PRESUPUESTO, DISTANCIA = range(4)


# --- PASO 1: COMANDO /start ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Da la bienvenida y solicita la ubicación mediante un botón nativo."""
    boton_ubicacion = KeyboardButton(
        text="📍 Compartir mi ubicación actual",
        request_location=True
    )
    teclado = ReplyKeyboardMarkup(
        [[boton_ubicacion]],
        resize_keyboard=True,
        one_time_keyboard=True
    )

    mensaje = (
        "👋 ¡Hola! Bienvenido a *FoodRadar* 🍽️📍\n\n"
        "Soy tu recomendador inteligente de restaurantes en Ensenada "
        "impulsado por Inteligencia Artificial (algoritmo KNN).\n\n"
        "Para encontrar las mejores opciones cerca de ti, por favor "
        "presiona el botón de abajo 👇 para compartir tu ubicación."
    )
    await update.message.reply_text(mensaje, parse_mode="Markdown", reply_markup=teclado)
    return UBICACION


# --- PASO 2: RECIBIR UBICACIÓN Y PEDIR TIPO DE COMIDA ---
async def recibir_ubicacion(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Guarda las coordenadas del usuario y muestra las categorías de comida."""
    ubicacion = update.message.location
    context.user_data['latitud'] = ubicacion.latitude
    context.user_data['longitud'] = ubicacion.longitude

    teclado_comida = [
        [InlineKeyboardButton("🍔 Hamburguesas", callback_data="Hamburguesas"),
         InlineKeyboardButton("🌮 Tacos", callback_data="Tacos")],
        [InlineKeyboardButton("🦐 Mariscos", callback_data="Mariscos"),
         InlineKeyboardButton("🍕 Pizza", callback_data="Pizza")],
        [InlineKeyboardButton("🍣 Japonesa / Sushi", callback_data="Japonesa"),
         InlineKeyboardButton("🇲🇽 Mexicana", callback_data="Mexicana")],
        [InlineKeyboardButton("☕ Cafetería", callback_data="Cafetería")]
    ]
    markup = InlineKeyboardMarkup(teclado_comida)

    await update.message.reply_text(
        "📍 ¡Ubicación recibida con éxito!\n\n¿Qué tipo de comida se te antoja hoy?",
        reply_markup=ReplyKeyboardRemove()
    )
    await update.message.reply_text("Selecciona una opción:", reply_markup=markup)
    return TIPO_COMIDA


# --- PASO 3: RECIBIR TIPO DE COMIDA Y PEDIR PRESUPUESTO ---
async def recibir_tipo_comida(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Guarda la categoría elegida y pide el rango de precio deseado."""
    query = update.callback_query
    await query.answer()

    context.user_data['tipo_comida'] = query.data

    teclado_presupuesto = [
        [InlineKeyboardButton("💵 Económico ($)", callback_data="1")],
        [InlineKeyboardButton("💳 Moderado ($$)", callback_data="2")],
        [InlineKeyboardButton("💎 Alto ($$$)", callback_data="3")]
    ]
    markup = InlineKeyboardMarkup(teclado_presupuesto)

    await query.edit_message_text(
        f"Elegiste: *{query.data}* ✅\n\n¿Cuál es tu rango de presupuesto preferido?",
        parse_mode="Markdown",
        reply_markup=markup
    )
    return PRESUPUESTO


# --- PASO 4: RECIBIR PRESUPUESTO Y PEDIR DISTANCIA MÁXIMA ---
async def recibir_presupuesto(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Guarda el presupuesto y pregunta qué distancia máxima prefiere el usuario."""
    query = update.callback_query
    await query.answer()

    context.user_data['presupuesto'] = int(query.data)

    teclado_distancia = [
        [InlineKeyboardButton("🚶 Muy cerca / Caminando (< 2 km)", callback_data="2.0")],
        [InlineKeyboardButton("🚗 En auto / Zona urbana (< 5 km)", callback_data="5.0")],
        [InlineKeyboardButton("🌐 Toda la ciudad (< 15 km)", callback_data="15.0")]
    ]
    markup = InlineKeyboardMarkup(teclado_distancia)

    await query.edit_message_text(
        "¿Qué distancia máxima prefieres para tus recomendaciones? 📏",
        reply_markup=markup
    )
    return DISTANCIA


# --- PASO 5: EJECUTAR KNN Y RETORNAR RECOMENDACIONES ---
async def procesar_recomendacion(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Ejecuta el modelo KNN filtrando por radio y envía el Top 3 de recomendaciones."""
    query = update.callback_query
    await query.answer()

    radio_max = float(query.data)
    context.user_data['radio_max'] = radio_max

    presupuesto = context.user_data['presupuesto']
    lat = context.user_data['latitud']
    lon = context.user_data['longitud']
    tipo = context.user_data['tipo_comida']

    await query.edit_message_text("🤖 *Analizando las opciones más cercanas con el modelo KNN...*", parse_mode="Markdown")

    # Ejecutar recomendador con radio y pesos de cercanía
    top_3 = recom.recomendar(
        user_lat=lat,
        user_lon=lon,
        tipo_deseado=tipo,
        presupuesto_deseado=presupuesto,
        k=3,
        radio_max_km=radio_max
    )

    respuesta = "🎯 *TOP 3 RECOMENDACIONES DE FOODRADAR*\n"
    respuesta += "Basadas en tu cercanía física, calificación y presupuesto:\n\n"

    for i, (_, row) in enumerate(top_3.iterrows(), 1):
        precio_icono = "$" * int(row['precio'])
        respuesta += f"*{i}. {row['nombre']}* ({row['tipo_comida']})\n"
        respuesta += f"⭐ Calificación: {row['calificacion']} / 5.0\n"
        respuesta += f"📏 Distancia: `{row['distancia_km']} km` de ti\n"
        respuesta += f"💰 Rango: {precio_icono}\n"
        respuesta += f"📍 Dirección: {row['direccion']}\n"
        respuesta += f"🕒 Horario: {row['horario']}\n"
        respuesta += f"🎯 Similitud KNN: `{row['similitud_score'] * 100:.1f}%`\n"
        respuesta += "──────────────────────\n"

    respuesta += "\n¿Deseas buscar otra opción? Escribe /start"

    await query.message.reply_text(respuesta, parse_mode="Markdown")
    return ConversationHandler.END


# --- CANCELAR FLUJO ---
async def cancelar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Cancela la consulta actual."""
    await update.message.reply_text(
        "Búsqueda cancelada. Si deseas volver a buscar, escribe /start",
        reply_markup=ReplyKeyboardRemove()
    )
    return ConversationHandler.END


# --- FUNCIÓN PRINCIPAL ---
def main():
    if TOKEN_BOT == "PEGA_AQUI_TU_TOKEN_DE_TELEGRAM":
        print("\n" + "=" * 65)
        print("¡ATENCIÓN! Debes colocar tu token de Telegram en bot.py")
        print("Obtén uno hablando con @BotFather en Telegram.")
        print("=" * 65 + "\n")
        return

    app = ApplicationBuilder().token(TOKEN_BOT).build()

    conv_handler = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            UBICACION: [
                MessageHandler(filters.LOCATION, recibir_ubicacion)
            ],
            TIPO_COMIDA: [
                CallbackQueryHandler(recibir_tipo_comida)
            ],
            PRESUPUESTO: [
                CallbackQueryHandler(recibir_presupuesto)
            ],
            DISTANCIA: [
                CallbackQueryHandler(procesar_recomendacion)
            ]
        },
        fallbacks=[CommandHandler("cancelar", cancelar)]
    )

    app.add_handler(conv_handler)

    print("🤖 FoodRadar Bot está en ejecución y esperando mensajes...")
    app.run_polling()


if __name__ == "__main__":
    main()
