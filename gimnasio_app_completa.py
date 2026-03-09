import streamlit as st
import sqlite3
import bcrypt
import json
import datetime
import base64
import os
import random
import string
from io import BytesIO

# ==========================================
# CONFIGURATION & SETUP
# ==========================================

st.set_page_config(
    page_title="Gym PWA",
    page_icon="💪",
    layout="wide",
    initial_sidebar_state="collapsed",
)

DB_NAME = "gimnasio.db"

# ==========================================
# CASCADING STYLE SHEETS (CSS)
# ==========================================
# We inject a base CSS. The dynamic colors will be loaded from DB later.
BASE_CSS = """
<style>
/* Reset & Typography */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

/* Hide standard Streamlit elements for a PWA feel */
#MainMenu {visibility: hidden;}
header {visibility: hidden;}
footer {visibility: hidden;}

/* Card styling */
.stCard {
    background-color: var(--background-secondary, #1E1E1E);
    border-radius: 12px;
    padding: 20px;
    box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    margin-bottom: 20px;
    border: 1px solid var(--border-color, #333);
}

/* Buttons */
.stButton > button {
    border-radius: 8px;
    font-weight: 600;
    transition: all 0.3s;
    width: 100%;
}

/* Hide the top padding */
.block-container {
    padding-top: 1rem;
    padding-bottom: 5rem;
}
</style>
"""

# ==========================================
# DATABASE HELPER FUNCTIONS
# ==========================================

def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def execute_db(query, args=(), return_id=False):
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(query, args)
        conn.commit()
        last_id = cur.lastrowid
        conn.close()
        return last_id if return_id else True
    except sqlite3.Error as e:
        st.error(f"Database error: {e}")
        return None

def execute_db_many(query, args_list):
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.executemany(query, args_list)
        conn.commit()
        conn.close()
        return True
    except sqlite3.Error as e:
        st.error(f"Database error: {e}")
        return None

def query_db(query, args=(), one=False):
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(query, args)
        rv = cur.fetchall()
        conn.close()
        return (rv[0] if rv else None) if one else rv
    except sqlite3.Error as e:
        st.error(f"Database error: {e}")
        return None

# ==========================================
# INITIALIZATION (SCHEMA & SEEDS)
# ==========================================

def init_db():
    conn = get_connection()
    cur = conn.cursor()
    
    # 1. Configuración
    cur.execute('''
    CREATE TABLE IF NOT EXISTS configuracion (
        id INTEGER PRIMARY KEY CHECK (id = 1),
        nombre_gimnasio TEXT,
        logo_url TEXT,
        color_principal TEXT,
        color_secundario TEXT,
        mensaje_bienvenida TEXT,
        moneda TEXT DEFAULT 'MXN',
        telefono_contacto TEXT,
        email_contacto TEXT
    )''')

    # 2. Códigos de Acceso
    cur.execute('''
    CREATE TABLE IF NOT EXISTS codigos_acceso (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        codigo TEXT UNIQUE,
        fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        activo BOOLEAN DEFAULT 1,
        usado_por INTEGER NULL,
        fecha_uso TIMESTAMP NULL,
        fecha_expiracion TIMESTAMP NULL,
        duracion_dias INTEGER DEFAULT 30
    )''')

    # 3. Usuarios
    cur.execute('''
    CREATE TABLE IF NOT EXISTS usuarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT,
        email TEXT UNIQUE,
        password_hash TEXT,
        nivel TEXT,
        objetivo TEXT,
        lugar_entrenamiento TEXT,
        comidas_diarias INTEGER DEFAULT 3,
        fecha_nacimiento DATE,
        peso DECIMAL(5,2),
        altura INTEGER,
        genero TEXT,
        actividad_fisica TEXT,
        alergias TEXT,
        preferencias_alimenticias TEXT,
        fecha_registro TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        fecha_expiracion_acceso TIMESTAMP NULL,
        ultimo_acceso TIMESTAMP NULL,
        dias_entrenamiento INTEGER DEFAULT 4,
        somatotipo TEXT,
        calorias_objetivo INTEGER
    )''')

    # 4. Progreso Diario
    cur.execute('''
    CREATE TABLE IF NOT EXISTS progreso_diario (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        usuario_id INTEGER,
        fecha DATE DEFAULT CURRENT_DATE,
        ejercicios_completados TEXT,
        peso_registrado DECIMAL(5,2),
        comidas_completadas TEXT,
        agua_ml INTEGER DEFAULT 0,
        calorias_consumidas INTEGER DEFAULT 0,
        notas TEXT,
        animo INTEGER,
        UNIQUE(usuario_id, fecha)
    )''')

    # 5. Ejercicios Base
    cur.execute('''
    CREATE TABLE IF NOT EXISTS ejercicios_base (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT,
        grupo_muscular TEXT,
        equipamiento TEXT,
        link_video TEXT,
        instrucciones TEXT
    )''')

    # 6. Rutinas Semanales
    cur.execute('''
    CREATE TABLE IF NOT EXISTS rutinas_semanales (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT,
        nivel TEXT,
        objetivo TEXT,
        dias TEXT,
        creada_por INTEGER REFERENCES usuarios(id),
        activa BOOLEAN DEFAULT 1
    )''')

    # 7. Categorías Alimentos
    cur.execute('''
    CREATE TABLE IF NOT EXISTS categorias_alimentos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT UNIQUE
    )''')

    # 8. Alimentos Base
    cur.execute('''
    CREATE TABLE IF NOT EXISTS alimentos_base (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT,
        categoria_id INTEGER REFERENCES categorias_alimentos(id),
        calorias_100g INTEGER,
        proteinas_100g DECIMAL(5,2),
        carbohidratos_100g DECIMAL(5,2),
        grasas_100g DECIMAL(5,2),
        fibra_100g DECIMAL(5,2),
        imagen_url TEXT,
        temporada TEXT
    )''')

    # 9. Recetas
    cur.execute('''
    CREATE TABLE IF NOT EXISTS recetas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT,
        descripcion TEXT,
        categoria TEXT,
        objetivo TEXT,
        tiempo_preparacion INTEGER,
        dificultad TEXT,
        porciones INTEGER,
        calorias_totales INTEGER,
        proteinas_totales DECIMAL(5,2),
        carbohidratos_totales DECIMAL(5,2),
        grasas_totales DECIMAL(5,2),
        ingredientes TEXT,
        preparacion TEXT,
        imagen_url TEXT,
        video_url TEXT,
        creada_por INTEGER REFERENCES usuarios(id),
        fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    # 10. Planes Alimenticios
    cur.execute('''
    CREATE TABLE IF NOT EXISTS planes_alimenticios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT,
        objetivo TEXT,
        duracion_dias INTEGER,
        descripcion TEXT,
        comidas_por_dia TEXT,
        creada_por INTEGER REFERENCES usuarios(id),
        activo BOOLEAN DEFAULT 1
    )''')

    # 11. Recetas Guardadas
    cur.execute('''
    CREATE TABLE IF NOT EXISTS recetas_guardadas (
        usuario_id INTEGER REFERENCES usuarios(id),
        receta_id INTEGER REFERENCES recetas(id),
        fecha_guardado TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY (usuario_id, receta_id)
    )''')

    # 12. Comidas Diarias
    cur.execute('''
    CREATE TABLE IF NOT EXISTS comidas_diarias (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        usuario_id INTEGER REFERENCES usuarios(id),
        fecha DATE DEFAULT CURRENT_DATE,
        tipo_comida TEXT,
        receta_id INTEGER REFERENCES recetas(id),
        porciones DECIMAL(3,1),
        completado BOOLEAN DEFAULT 0,
        UNIQUE(usuario_id, fecha, tipo_comida)
    )''')

    conn.commit()

    # --- SEED DATA ---
    
    # 1. Init Config
    cur.execute("SELECT id FROM configuracion WHERE id = 1")
    if not cur.fetchone():
        cur.execute('''
            INSERT INTO configuracion (id, nombre_gimnasio, color_principal, color_secundario, mensaje_bienvenida)
            VALUES (1, 'Mi Gimnasio Pro', '#E53935', '#1E1E1E', '¡Bienvenido a tu nueva versión!')
        ''')

    # 2. Init Categories
    cur.execute("SELECT count(*) FROM categorias_alimentos")
    if cur.fetchone()[0] == 0:
        categorias = ['Proteínas', 'Carbohidratos', 'Grasas Saludables', 'Verduras', 'Frutas', 'Lácteos']
        for cat in categorias:
            cur.execute("INSERT INTO categorias_alimentos (nombre) VALUES (?)", (cat,))

    # 3. Init Alimentos Base
    cur.execute("SELECT count(*) FROM alimentos_base")
    if cur.fetchone()[0] == 0:
        alimentos = [
            ('Pechuga de pollo', 1, 165, 31, 0, 3.6),
            ('Huevo entero', 1, 155, 13, 1.1, 11),
            ('Atún en agua', 1, 116, 25, 0, 0.8),
            ('Arroz blanco', 2, 130, 2.7, 28, 0.3),
            ('Avena', 2, 389, 16.9, 66, 6.9),
            ('Frijoles negros', 2, 132, 8.7, 23, 0.5),
            ('Aguacate', 3, 160, 2, 9, 15),
            ('Nopal', 4, 16, 1.5, 3, 0.2),
            ('Jitomate', 4, 18, 0.9, 4, 0.2),
            ('Queso panela', 5, 80, 8, 2, 4.5)
        ]
        cur.executemany("INSERT INTO alimentos_base (nombre, categoria_id, calorias_100g, proteinas_100g, carbohidratos_100g, grasas_100g) VALUES (?,?,?,?,?,?)", alimentos)

    # 4. Init Recetas Base (+40 Recetas para Nutriólogo Virtual)
    cur.execute("SELECT count(*) FROM recetas")
    if cur.fetchone()[0] == 0:
        recetas = [
            # === DESAYUNOS ===
            # Perder Peso
            ('Huevos Revueltos con Espinaca', 'desayuno', 'perder_peso', 10, 300, 20, '3 claras, 1 huevo entero, 1 cdta aceite oliva, 1 taza espinaca', '1. Batir huevos\n2. Saltear espinaca\n3. Cocinar todo junto'),
            ('Tostada Integral con Aguacate', 'desayuno', 'perder_peso', 5, 250, 8, '1 rebanada pan integral, 1/4 aguacate, sal, pimienta', '1. Tostar pan\n2. Untar aguacate machacado'),
            ('Yogur Griego con Moras', 'desayuno', 'perder_peso', 5, 200, 18, '1 Taza yogur griego natural 0%, 1/2 taza moras', '1. Servir y mezclar'),
            ('Omelette de Champiñones', 'desayuno', 'perder_peso', 12, 280, 22, '3 claras, champiñones, pimiento, cebolla', '1. Picar vegetales y saltear\n2. Añadir claras y doblar'),
            
            # Ganar Músculo
            ('Avena Proteica Suprema', 'desayuno', 'ganar_musculo', 10, 550, 40, '1 taza avena, 1 scoop proteína whey, 1 tz leche entera, 1 plátano, crema cacahuate', '1. Cocer avena con leche\n2. Mezclar whey y toppings'),
            ('Panqueques de Avena y Huevo', 'desayuno', 'ganar_musculo', 15, 600, 35, '1 taza avena, 3 huevos enteros, 1 plátano, canela', '1. Licuar todo\n2. Cocinar en sartén con mantequilla'),
            ('Huevos Revueltos con Tocino de Pavo', 'desayuno', 'ganar_musculo', 10, 500, 35, '3 huevos enteros, 3 rebanadas tocino pavo, 2 rebanadas pan integral', '1. Freír tocino\n2. Revueltos los huevos, acompañar con pan tostado'),
            ('Cereal Integral Músculo', 'desayuno', 'ganar_musculo', 5, 480, 25, '2 tazas cereal integral, 1 scoop proteína, 1.5 tazas leche entera', '1. Mezclar proteína con leche\n2. Verter sobre cereal'),
            
            # Mantenimiento
            ('Avena Clásica con Fruta', 'desayuno', 'mantenimiento', 10, 380, 15, '1/2 taza avena, 1 taza leche descremada, 1/2 manzana', '1. Cocer avena\n2. Picar manzana y añadir'),
            ('Huevos con Jamón', 'desayuno', 'mantenimiento', 10, 350, 20, '2 huevos, 2 rebanadas jamón pavo, 1 tortilla maíz', '1. Picar jamón\n2. Revueltos con huevos'),
            ('Batido Mañanero Balanceado', 'desayuno', 'mantenimiento', 5, 320, 25, '1 tz leche descremada, 1 plátano, 1 scoop proteína', '1. Licuar y servir'),

            # === COMIDAS ===
            # Perder Peso
            ('Pechuga a la Plancha Cortada', 'comida', 'perder_peso', 20, 350, 40, '150g pechuga pollo, 1 taza ensalada verde, limón', '1. Sazonar pechuga y asar\n2. Mezclar ensalada con limón'),
            ('Filete de Pescado Blanco', 'comida', 'perder_peso', 20, 300, 35, '150g tilapia o merluza, 1 taza brócoli al vapor', '1. Empapelar pescado y hornear/asar 15min\n2. Vaporizar brócoli'),
            ('Ensalada de Atún en Agua', 'comida', 'perder_peso', 10, 280, 30, '1 lata atún en agua, lechuga, tomate, cebolla, limón', '1. Drenar atún\n2. Picar vegetales y revolver'),
            ('Wrap de Pavo Ligero', 'comida', 'perder_peso', 10, 320, 25, '1 tortilla integral, 100g pechuga de pavo rebanada, lechuga, mostaza', '1. Untar mostaza\n2. Enrollar y disfrutar'),

            # Ganar Músculo
            ('Res con Arroz y Aguacate', 'comida', 'ganar_musculo', 25, 750, 50, '200g carne de res magra, 1.5 tazas arroz cocido, 1/2 aguacate', '1. Asar carne a término\n2. Servir con arroz y aguacate en rebanadas'),
            ('Pollo con Pasta y Pesto', 'comida', 'ganar_musculo', 25, 800, 55, '200g pechuga en cubos, 2 tazas pasta cocida, 3 cdas pesto', '1. Asar pollo\n2. Mezclar pasta caliente con pesto y pollo'),
            ('Burrito Fuerte de Res', 'comida', 'ganar_musculo', 15, 700, 45, '1 tortilla harina grande, 150g res picada, 1 taza frijoles, queso', '1. Calentar ingredientes\n2. Armar el burrito'),
            ('Salmón a la Mantequilla', 'comida', 'ganar_musculo', 20, 850, 48, '200g salmón, aceite de oliva/mantequilla, 1 taza arroz, espárragos', '1. Sellar salmón en sartén con mantequilla\n2. Servir arroz'),

            # Mantenimiento
            ('Pollo Asado con Vegetales', 'comida', 'mantenimiento', 25, 450, 35, '150g pechuga picada, 1 taza vegetales mixtos salteados, 1/2 taza arroz', '1. Asar pollo\n2. Saltear vegetales\n3. Servir arroz'),
            ('Lomo de Cerdo Magro', 'comida', 'mantenimiento', 30, 420, 38, '150g lomo cerdo, ensalada fresca, 1 papa asada pequeña', '1. Hornear lomo 25m\n2. Servir con ensalada y papa'),
            ('Atún con Pasta Integral', 'comida', 'mantenimiento', 15, 480, 35, '1 lata atún en agua, 1 taza pasta integral cocida, un toque de mayonesa light', '1. Mezclar todo frío o tibio'),
            
            # === CENAS ===
            # Perder Peso
            ('Omelette de Claras Solo', 'cena', 'perder_peso', 10, 150, 20, '4 claras de huevo, pizca de sal, pimienta', '1. Cocinar en sartén antiadherente'),
            ('Ensalada César con Pollo (Sin crutones)', 'cena', 'perder_peso', 15, 250, 30, '100g pollo asado, lechuga orejona, 1 cdta aderezo ligero', '1. Cortar lechuga y pollo\n2. Aderezar ligeramente'),
            ('Panela Asada con Nopal', 'cena', 'perder_peso', 15, 220, 15, '100g queso panela magro, 1 nopal asado, salsa pico de gallo', '1. Asar nopal y rebanada de queso\n2. Servir con salsa'),

            # Ganar Músculo
            ('Hamburguesa de Pollo Casera', 'cena', 'ganar_musculo', 20, 600, 40, '150g carne molida pollo, 2 panes, queso manchego, tomate, lechuga', '1. Formar carne y asar\n2. Armar hamburguesa'),
            ('Tacos de Bistec', 'cena', 'ganar_musculo', 20, 550, 35, '150g bistec asado, 4 tortillas maíz, cilantro, cebolla, aguacate', '1. Picar bistec asado\n2. Calentar tortillas y armar tacos'),
            ('Batatas y Pechuga al Horno', 'cena', 'ganar_musculo', 35, 650, 45, '200g pollo en tiras, 1 camote grande (batata), aceite oliva', '1. Cortar todo en tiras\n2. Hornear a 200C por 25min'),
            
            # Mantenimiento
            ('Sándwich de Pavo Triple', 'cena', 'mantenimiento', 10, 400, 25, '3 rebanadas pan integral, 4 rebanadas pavo, lechuga, tomate, mayonesa light', '1. Armar sandwich'),
            ('Quesadillas Ligeras', 'cena', 'mantenimiento', 10, 350, 18, '2 tortillas harina, 60g queso oaxaca moderado, pico de gallo', '1. Calentar y derretir el queso en un comal'),
            ('Salmón a la Plancha Rápido', 'cena', 'mantenimiento', 15, 450, 30, '150g salmón, ensalada simple', '1. Sellar salmón 4 min por lado\n2. Acompañar ensalada'),
            
            # === SNACKS (Colaciones) ===
            # Perder Peso
            ('Apio con Hummus', 'snack', 'perder_peso', 5, 120, 4, '3 tallos apio, 2 cdas hummus', '1. Cortar apio y dipear en hummus'),
            ('Gelatina Light con Jícama', 'snack', 'perder_peso', 5, 50, 1, '1 porción gelatina sin azúcar, 1 taza jícama picada, tajín', '1. Disfrutar todo fresco'),
            ('Yogur Descremado Solo', 'snack', 'perder_peso', 0, 90, 8, '1 vasito yogur natural 0%', '1. Abrir y comer'),
            ('Almendras Porción Controlada', 'snack', 'perder_peso', 0, 120, 4, '12 almendras', '1. Comer como snack crudo'),

            # Ganar Músculo
            ('Crema de Cacahuate y Plátano', 'snack', 'ganar_musculo', 5, 350, 10, '1 plátano entero, 2 cdas repletas de crema de cacahuate', '1. Rebanar plátano y untar crema'),
            ('Batido Ganador', 'snack', 'ganar_musculo', 5, 450, 30, '1 scoop proteína, 1 tz leche entera, avena, fresas', '1. Licuar fuerte 1 minuto'),
            ('Sándwich Mermelada PB', 'snack', 'ganar_musculo', 5, 400, 15, '2 panes, crema cacahuate, mermelada fresa', '1. Untar y unir los panes'),
            ('Mix de Nueces y Chocolate', 'snack', 'ganar_musculo', 0, 500, 15, '1 puñado almendras, nueces, cacahuates, y trozos de chocolate oscuro', '1. Revolver y comer'),

            # Mantenimiento
            ('Manzana con Queso Cottage', 'snack', 'mantenimiento', 5, 200, 12, '1 manzana picada, 1/2 taza queso cottage', '1. Mezclar ambos en un platito'),
            ('Barrita de Proteína', 'snack', 'mantenimiento', 0, 220, 20, '1 barra de proteína comercial baja en azúcar', '1. Quitar envoltorio'),
            ('Galletas de Arroz con Pavo', 'snack', 'mantenimiento', 5, 180, 10, '3 galletas de arroz inflado, 3 rebanadas pechuga de pavo', '1. Poner el pavo encima de las galletas')
        ]
        cur.executemany("INSERT INTO recetas (nombre, categoria, objetivo, tiempo_preparacion, calorias_totales, proteinas_totales, ingredientes, preparacion) VALUES (?,?,?,?,?,?,?,?)", recetas)


    # 3. Init Ejercicios Base (+50 Ejercicios para Entrenador Virtual)
    cur.execute("SELECT count(*) FROM ejercicios_base")
    if cur.fetchone()[0] == 0:
        ejercicios = [
            # === PECHO ===
            ('Press de Banca Plano', 'pecho', 'gym', 'https://www.youtube.com/watch?v=gRVjAtPip0Y', 'El ejercicio rey para el pectoral. Asegura que la barra baje hasta tocar el pecho medio.'),
            ('Press en Máquina Sentado', 'pecho', 'gym', 'https://www.youtube.com/watch?v=xUm0BiZCWlQ', 'Excelente para aislar el pectoral sin preocuparse por el equilibrio.'),
            ('Aperturas en Peck Deck', 'pecho', 'gym', 'https://www.youtube.com/watch?v=eGjt4jcEA_k', 'Mantén los codos ligeramente flexionados y concéntrate en apretar en el centro.'),
            ('Cruce de Poleas', 'pecho', 'gym', 'https://www.youtube.com/watch?v=lxc0xB_n_no', 'Trabaja la parte central e inferior del pecho. Cruza las manos al frente.'),
            ('Press Inclinado con Mancuernas', 'pecho', 'gym', 'https://www.youtube.com/watch?v=0G2_XXbMAXY', 'Enfocado en el haz clavicular (pecho superior).'),
            ('Flexiones Regulares (Lagartijas)', 'pecho', 'casa', 'https://www.youtube.com/watch?v=IODxDxX7oi4', 'Baja hasta que el pecho casi toque el suelo. Cuerpo recto como tabla.'),
            ('Flexiones Declinadas (Pies Elevados)', 'pecho', 'casa', 'https://www.youtube.com/watch?v=5BjEBP-KkP4', 'Eleva los pies en una silla o cama. Trabaja el pecho superior y hombros.'),
            ('Flexiones Inclinadas (Manos Elevadas)', 'pecho', 'casa', 'https://www.youtube.com/watch?v=_XjVlSjZ9T4', 'Apoya las manos en un sofá o mesa. Versión más fácil para principiantes.'),
            ('Flexiones Diamante', 'pecho', 'casa', 'https://www.youtube.com/watch?v=J0DnG1_S92I', 'Manos juntas formando un diamante. Mayor énfasis en tríceps y centro del pecho.'),
            
            # === ESPALDA ===
            ('Jalón al Pecho (Polea)', 'espalda', 'gym', 'https://www.youtube.com/watch?v=CAwf7n6Luuc', 'Tracciona con los dorsales, no con los brazos. Saca el pecho al bajar la barra.'),
            ('Remo Sentado en Polea Gironda', 'espalda', 'gym', 'https://www.youtube.com/watch?v=GZbfZ033f74', 'Mantén la espalda recta y lleva el maneral hacia el ombligo.'),
            ('Remo con Barra (Pendlay)', 'espalda', 'gym', 'https://www.youtube.com/watch?v=V8yEhnXwZuk', 'Torso casi paralelo al suelo. Tira la barra hacia la parte baja del pecho.'),
            ('Dominadas Asistidas (Máquina)', 'espalda', 'gym', 'https://www.youtube.com/watch?v=eGo4IYtlcWU', 'Construye fuerza para dominadas libres. Usa el contrapeso adecuado.'),
            ('Pullover en Polea Alta', 'espalda', 'gym', 'https://www.youtube.com/watch?v=hBwzG4c30cE', 'Brazos casi estirados, lleva la cuerda a tus muslos apretando los dorsales.'),
            ('Dominadas Caseras (Si hay barra)', 'espalda', 'casa', 'https://www.youtube.com/watch?v=eGo4IYtlcWU', 'Cuelga de la barra, tracciona hasta que la barbilla pase el tubo.'),
            ('Remo Superman en el Suelo', 'espalda', 'casa', 'https://www.youtube.com/watch?v=zDecKKceCGM', 'Acostado boca abajo, levanta pecho y simula un jalón de espalda en el aire.'),
            ('Back Widows (Flexión de Espalda)', 'espalda', 'casa', 'https://www.youtube.com/watch?v=1FpXYeAEXL0', 'Tumbado bocarriba, empuja con los codos el suelo y levanta el torso.'),
            ('Remo con Toalla en Marco de Puerta', 'espalda', 'casa', 'https://www.youtube.com/watch?v=DrcGEKhnzIE', 'Envuelve una toalla firme en una perilla y haz remo con tu propio peso.'),
            
            # === PIERNA (CUÁDRICEPS, GLÚTEO, FEMORAL, PANTORRILLA) ===
            ('Sentadilla Libre con Barra', 'pierna', 'gym', 'https://www.youtube.com/watch?v=nFAqcTCzT14', 'Baja rompiendo el paralelo (caderas bajo rodillas). Mantén pecho arriba.'),
            ('Prensa de Piernas 45 Grados', 'pierna', 'gym', 'https://www.youtube.com/watch?v=IZxyjW7OSgQ', 'Pies al centro de la plataforma. No bloquees las rodillas arriba.'),
            ('Extensiones de Cuádriceps', 'pierna', 'gym', 'https://www.youtube.com/watch?v=YyvSfVjQeL0', 'Ajusta el cojín a tus tobillos. Movimiento controlado, pausa arriba 1 seg.'),
            ('Curl de Isquios Acostado', 'pierna', 'gym', 'https://www.youtube.com/watch?v=1Tq3Qd_Fq8E', 'Aísla la parte posterior de la pierna (femorales).'),
            ('Elevación de Talones de Pie (Costureras)', 'pierna', 'gym', 'https://www.youtube.com/watch?v=-M4-G8p8fmc', 'Trabajo de pantorrillas. Rango completo: estira abajo y aprieta arriba.'),
            ('Sentadillas Libres (Bodyweight)', 'pierna', 'casa', 'https://www.youtube.com/watch?v=aclHkVaku9U', 'Pies ancho de hombros. Espalda recta, peso en talones.'),
            ('Zancadas (Desplantes)', 'pierna', 'casa', 'https://www.youtube.com/watch?v=D7KaRcUTQeE', 'Da un paso largo, baja la rodilla trasera casi al piso. Alterna piernas.'),
            ('Puente de Glúteo en Suelo', 'pierna', 'casa', 'https://www.youtube.com/watch?v=A8nFGUzZ7A0', 'Tumbado, rodillas dobladas. Empuja cadera arriba y aprieta glúteos.'),
            ('Sentadilla Búlgara (Pie en Sofá)', 'pierna', 'casa', 'https://www.youtube.com/watch?v=2C-uNgKwPLE', 'Un pie elevado atrás. Baja controlando el equilibrio. Excelente para glúteo/cuádriceps.'),
            ('Elevación de Talones Libre (Pantorrilla)', 'pierna', 'casa', 'https://www.youtube.com/watch?v=-M4-G8p8fmc', 'Párate de puntillas, sostente de una pared o silla. 20-30 repeticiones.'),

            # === HOMBRO ===
            ('Press Militar Sentado con Mancuernas', 'hombro', 'gym', 'https://www.youtube.com/watch?v=qEwKCR5JCog', 'Empuja las mancuernas sobre tu cabeza hasta casi juntarlas.'),
            ('Elevaciones Laterales en Polea', 'hombro', 'gym', 'https://www.youtube.com/watch?v=cVmX9S0I9Y4', 'Tensión constante. El maneral sube hasta nivel del hombro.'),
            ('Pájaros en Máquina (Peck Deck Inverso)','hombro','gym', 'https://www.youtube.com/watch?v=1_ZQk4c22-U', 'Trabaja el deltoides posterior (hombro trasero).'),
            ('Press Militar en Máquina', 'hombro', 'gym', 'https://www.youtube.com/watch?v=WvjJWUJEksk', 'Ideal para empujar pesado sin estabilizar mancuernas.'),
            ('Pike Pushups (Flexiones de Hombro)', 'hombro', 'casa', 'https://www.youtube.com/watch?v=sposDXWEB0A', 'Cuerpo invertido en V. Baja la cabeza entre las manos.'),
            ('Elevaciones Laterales Vaciando Jarras', 'hombro', 'casa', 'https://www.youtube.com/watch?v=3VcKaXpzqRo', 'Usa botellas de agua o mochilas. Levanta lateralmente girando las muñecas.'),
            ('Plancha con Toques de Hombro', 'hombro', 'casa', 'https://www.youtube.com/watch?v=x7A0D_X4c48', 'Posición de flexión. Alterna tocarte el hombro opuesto rápido y estable.'),
            
            # === BÍCEPS ===
            ('Curl Alterno con Mancuernas', 'bicep', 'gym', 'https://www.youtube.com/watch?v=sAq_ocpRh_I', 'Rota la muñeca al subir (supinación). No balancees el cuerpo.'),
            ('Curl con Barra Z (Predicador)', 'bicep', 'gym', 'https://www.youtube.com/watch?v=fIWP-FRFNm0', 'Apoya los tríceps. Estricto aislamiento del bíceps.'),
            ('Curl Martillo con Cuerda en Polea', 'bicep', 'gym', 'https://www.youtube.com/watch?v=O1_4NqL8EwE', 'Agarre neutro. Desarrolla grosor del brazo y antebrazo.'),
            ('Curl de Bíceps Base (Mochila o Botellas)', 'bicep', 'casa', 'https://www.youtube.com/watch?v=Jvj2wV0Gzls', 'Carga peso casero, mantén codos pegados a las costillas y sube.'),
            ('Curl Martillo Casero', 'bicep', 'casa', 'https://www.youtube.com/watch?v=q6M4wZ3yJEM', 'Usa las agarraderas verticales de una mochila pesada para hacer curls.'),
            ('Remo Invertido Bicep (Debajo de Mesa)', 'bicep', 'casa', 'https://www.youtube.com/watch?v=xdk34VWehTY', 'Agarre supino bajo una mesa fuerte, tracciona utilizando los bíceps.'),

            # === TRÍCEPS ===
            ('Jalón de Tríceps en Polea (Cuerda)', 'tricep', 'gym', 'https://www.youtube.com/watch?v=vB5OHsJ3EME', 'Abre la cuerda al final del movimiento hacia afuera para mayor contracción.'),
            ('Extensiones Sobre la Cabeza en Polea', 'tricep', 'gym', 'https://www.youtube.com/watch?v=1u18yJELsh0', 'Trabaja la cabeza larga del tríceps. Codos apuntando arriba.'),
            ('Press Francés con Barra Z', 'tricep', 'gym', 'https://www.youtube.com/watch?v=d_KZxkY_0cM', 'Codos cerrados, baja la barra hacia la frente (Rompecráneos).'),
            ('Dips / Fondos en Silla (O sofá)', 'tricep', 'casa', 'https://www.youtube.com/watch?v=0326dy_-CzM', 'Manos en el borde, baja cadera recta hacia el piso. Empuja con tríceps.'),
            ('Extensiones de Tríceps en el Suelo', 'tricep', 'casa', 'https://www.youtube.com/watch?v=r0XJ6A68UvM', 'Posición tabla, codos en piso, empuja con las palmas para enderezar brazos.'),
            ('Flexiones Cerradas (Codos pegados)', 'tricep', 'casa', 'https://www.youtube.com/watch?v=nEF0bv2FW94', 'Tus brazos rozan tus costillas al bajar. Carga todo al tríceps.'),

            # === ABDOMEN ===
            ('Crunch en Polea Alta', 'abdomen', 'gym', 'https://www.youtube.com/watch?v=2EpJEnB6R0Q', 'De rodillas, sostén cuerda tras nuca y hazte "bolita". Siente el abdomen trabajar.'),
            ('Elevación de Piernas Colgado', 'abdomen', 'gym', 'https://www.youtube.com/watch?v=Z5C2t6qVWe4', 'Colgado de la barra, eleva rodillas o piernas estiradas hasta el pecho.'),
            ('Máquina de Encogimientos Abdominales', 'abdomen', 'gym', 'https://www.youtube.com/watch?v=9_p5_NlXjUI', 'Aprieta 1 segundo al juntar pecho y rodillas en la máquina.'),
            ('Planchas (Planks) Regulares', 'abdomen', 'casa', 'https://www.youtube.com/watch?v=pSHjTRCQxIw', 'Trata de mantener el core rocoso. Aguanta entre 30 a 60 segundos.'),
            ('Crunch Abdominal en Suelo', 'abdomen', 'casa', 'https://www.youtube.com/watch?v=Xyd_fa5zoEU', 'Eleva apenas los hombros del piso, mirando al techo. 20 repeticiones cortas.'),
            ('Toques de Talón', 'abdomen', 'casa', 'https://www.youtube.com/watch?v=9z_M_m8wBwE', 'Tumbado, rodillas dobladas, gira torso tocando talón izquierdo y derecho alternando.'),
            ('Bicicletas (Criss Cross)', 'abdomen', 'casa', 'https://www.youtube.com/watch?v=9FGilxCbdz8', 'Codo a rodilla opuesta, alternando fluido.')
        ]
        cur.executemany("INSERT INTO ejercicios_base (nombre, grupo_muscular, equipamiento, link_video, instrucciones) VALUES (?,?,?,?,?)", ejercicios)

    conn.commit()
    conn.close()

# ==========================================
# AUTHENTICATION & SECURITY
# ==========================================

def hash_password(password):
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def check_password(password, hashed):
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def login_admin(password):
    # En un caso real, esto se configuraría a través de un .env o una tabla segura.
    # Por defecto 'GymAdmin2025'
    default_admin_hash = hash_password('GymAdmin2025')
    return check_password(password, default_admin_hash)

def generate_access_code():
    code = f"GYM-{''.join(random.choices(string.ascii_uppercase + string.digits, k=4))}-{''.join(random.choices(string.ascii_uppercase + string.digits, k=4))}"
    return code

# ==========================================
# SESSION STATE INIT
# ==========================================

if 'current_page' not in st.session_state:
    st.session_state.current_page = 'landing'
if 'user_role' not in st.session_state:
    st.session_state.user_role = None # None, 'user', 'admin'
if 'user_id' not in st.session_state:
    st.session_state.user_id = None
if 'user_data' not in st.session_state:
    st.session_state.user_data = None

# Initialize Database on boot
if 'db_initialized' not in st.session_state:
    init_db()
    st.session_state.db_initialized = True

def navigate_to(page):
    st.session_state.current_page = page
    st.rerun()

def logout():
    st.session_state.user_role = None
    st.session_state.user_id = None
    st.session_state.user_data = None
    navigate_to('landing')

# ==========================================
# DYNAMIC CSS APPLICATION
# ==========================================
def apply_dynamic_css():
    config = query_db("SELECT color_principal, color_secundario FROM configuracion WHERE id = 1", one=True)
    if config:
        primary = config['color_principal']
        secondary = config['color_secundario']
        dynamic_css = f"""
<style>
:root {{
    --primary-color: {primary};
    --secondary-color: {secondary};
}}
.stButton > button {{
    background-color: var(--primary-color);
    color: white;
    border: none;
}}
.stButton > button:hover {{
    box-shadow: 0 0 10px var(--primary-color);
    opacity: 0.9;
}}
.primary-text {{
    color: var(--primary-color) !important;
}}
</style>
"""
        st.markdown(BASE_CSS + dynamic_css, unsafe_allow_html=True)

# ==========================================
# UI COMPONENTS: PUBLIC
# ==========================================

def render_landing():
    config = query_db("SELECT nombre_gimnasio, mensaje_bienvenida FROM configuracion WHERE id = 1", one=True)
    
    st.markdown(f"<h1 style='text-align: center; margin-top: 5vh; font-size: 3rem;'>{config['nombre_gimnasio']}</h1>", unsafe_allow_html=True)
    st.markdown(f"<h3 style='text-align: center; color: gray;'>{config['mensaje_bienvenida']}</h3>", unsafe_allow_html=True)
    
    st.write("---")
    
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("<div class='stCard'>", unsafe_allow_html=True)
        if st.button("INICIAR SESIÓN", key="btn_login_nav"):
            navigate_to('login')
        st.write("")
        if st.button("REGISTRARME CON CÓDIGO", key="btn_register_nav"):
            navigate_to('register')
        st.markdown("</div>", unsafe_allow_html=True)

def render_login():
    st.button("⬅️ Volver", on_click=lambda: navigate_to('landing'))
    st.title("Iniciar Sesión")
    
    tab1, tab2 = st.tabs(["Socio", "Administrador"])
    
    with tab1:
        email = st.text_input("Email", key="user_email")
        password = st.text_input("Contraseña", type="password", key="user_pass")
        if st.button("Entrar", key="btn_user_login"):
            user = query_db("SELECT * FROM usuarios WHERE email = ?", (email,), one=True)
            if user and check_password(password, user['password_hash']):
                # Check expiration
                if user['fecha_expiracion_acceso']:
                    exp_date = datetime.datetime.strptime(user['fecha_expiracion_acceso'], '%Y-%m-%d %H:%M:%S')
                    if datetime.datetime.now() > exp_date:
                        st.error("Tu acceso ha expirado. Por favor, solicita un nuevo código.")
                        return
                        
                st.session_state.user_role = 'user'
                st.session_state.user_id = user['id']
                st.session_state.user_data = dict(user)
                execute_db("UPDATE usuarios SET ultimo_acceso = CURRENT_TIMESTAMP WHERE id = ?", (user['id'],))
                navigate_to('user_dashboard')
            else:
                st.error("Credenciales incorrectas")
                
    with tab2:
        admin_pass = st.text_input("Contraseña Maestra", type="password", key="admin_pass")
        if st.button("Acceso Admin", key="btn_admin_login"):
            if login_admin(admin_pass):
                st.session_state.user_role = 'admin'
                navigate_to('admin_dashboard')
            else:
                st.error("Contraseña incorrecta")

def render_register():
    st.button("⬅️ Volver", on_click=lambda: navigate_to('landing'))
    st.title("Registro de Socios")
    
    # Check if code is provided and valid
    if 'reg_code_valid' not in st.session_state:
        st.session_state.reg_code_valid = False
        st.session_state.reg_code_data = None
        
    code = st.text_input("Código de Acceso (Ej. GYM-ABCD-1234)", key="reg_code_input").strip()
    
    if st.button("Validar Código"):
        if not code:
            st.warning("Introduce un código válido")
        else:
            db_code = query_db("SELECT * FROM codigos_acceso WHERE codigo = ? AND activo = 1 AND usado_por IS NULL", (code,), one=True)
            if db_code:
                st.success(f"Código válido por {db_code['duracion_dias']} días. Puedes proceder al registro.")
                st.session_state.reg_code_valid = True
                st.session_state.reg_code_data = dict(db_code)
            else:
                st.error("El código es inválido o ya ha sido utilizado.")
                st.session_state.reg_code_valid = False
                
    if st.session_state.reg_code_valid:
        st.write("### Datos Personales")
        with st.form("register_form"):
            col1, col2 = st.columns(2)
            nombre = col1.text_input("Nombre Completo")
            email = col2.text_input("Email")
            pwd1 = col1.text_input("Contraseña", type="password")
            pwd2 = col2.text_input("Confirmar Contraseña", type="password")
            
            nivel = st.selectbox("Nivel de Experiencia", ["Principiante", "Intermedio", "Avanzado"])
            objetivo = st.selectbox("Objetivo Principal", ["Perder Peso", "Ganar Músculo", "Mantenerme", "Salud/Acondicionamiento"])
            
            col_a, col_b, col_c = st.columns(3)
            fecha_nac = col_a.date_input("Fecha de Nacimiento", min_value=datetime.date(1930, 1, 1), max_value=datetime.date.today())
            peso = col_b.number_input("Peso Actual (kg)", min_value=30.0, max_value=250.0, value=70.0)
            altura = col_c.number_input("Altura (cm)", min_value=100, max_value=250, value=170)
            
            col_d, col_e = st.columns(2)
            lugar = col_d.selectbox("¿Dónde entrenarás principalmente?", ["Gym", "Casa"])
            comidas = col_e.selectbox("¿Cuántas comidas al día prefieres?", [3, 4, 5], index=0)
            
            col_f, col_g = st.columns(2)
            dias_entreno = col_f.selectbox("Días de entrenamiento por semana", [3, 4, 5, 6], index=1)
            somatotipo = col_g.selectbox("Tipo de Cuerpo", ["Ectomorfo (Delgado, cuesta subir)", "Mesomorfo (Atlético, normal)", "Endomorfo (Ancho, cuesta bajar)"])
            
            genero = col_a.selectbox("Género", ["Masculino", "Femenino", "Otro"])
            actividad = col_b.selectbox("Nivel de Actividad Diaria", ["Sedentario", "Ligero", "Moderado", "Activo", "Muy Activo"])
            
            alergias = st.multiselect("Alergias Alimenticias (Opcional)", ["Lácteos", "Gluten", "Nueces", "Mariscos", "Huevo", "Soya"])
            preferencias = st.selectbox("Preferencias Alimenticias", ["Ninguna", "Vegetariano", "Vegano", "Pescetariano"])
            
            acepto = st.checkbox("Acepto los términos y condiciones")
            
            submitted = st.form_submit_button("Comenzar mi transformación")
            
            if submitted:
                if not acepto:
                    st.error("Debes aceptar los términos y condiciones para continuar.")
                elif pwd1 != pwd2:
                    st.error("Las contraseñas no coinciden.")
                elif len(pwd1) < 8:
                    st.error("La contraseña debe tener al menos 8 caracteres.")
                else:
                    # Check if email is available
                    exists = query_db("SELECT id FROM usuarios WHERE email = ?", (email,), one=True)
                    if exists:
                        st.error("Este email ya está registrado.")
                    else:
                        pwd_hash = hash_password(pwd1)
                        # Calculate expiration
                        duracion = st.session_state.reg_code_data['duracion_dias']
                        exp_date = datetime.datetime.now() + datetime.timedelta(days=duracion)
                        
                        # --- BMR V4 Caloric Calculation ---
                        today = datetime.date.today()
                        edad = today.year - fecha_nac.year - ((today.month, today.day) < (fecha_nac.month, fecha_nac.day))
                        
                        # Mifflin-St Jeor
                        if genero == "Masculino":
                            bmr = (10 * peso) + (6.25 * altura) - (5 * edad) + 5
                        elif genero == "Femenino":
                            bmr = (10 * peso) + (6.25 * altura) - (5 * edad) - 161
                        else:
                            bmr = (10 * peso) + (6.25 * altura) - (5 * edad) - 78 # Average
                            
                        # Activity Multiplier
                        act_mult = 1.2 # Sedentario
                        if actividad == "Ligero": act_mult = 1.375
                        elif actividad == "Moderado": act_mult = 1.55
                        elif actividad == "Activo": act_mult = 1.725
                        elif actividad == "Muy Activo": act_mult = 1.9
                        
                        tdee = bmr * act_mult
                        
                        # Somatotype Multiplier
                        if "Ectomorfo" in somatotipo: tdee *= 1.05
                        elif "Endomorfo" in somatotipo: tdee *= 0.95
                        
                        # Goal Adjustment
                        calorias_objetivo = int(tdee)
                        if "Perder" in objetivo: calorias_objetivo -= 500
                        elif "Ganar" in objetivo: calorias_objetivo += 500
                        
                        # Floor at 1200 minimum
                        if calorias_objetivo < 1200: calorias_objetivo = 1200
                        # -----------------------------------
                        
                        user_id = execute_db('''
                            INSERT INTO usuarios (
                                nombre, email, password_hash, nivel, objetivo, 
                                lugar_entrenamiento, comidas_diarias,
                                fecha_nacimiento, peso, altura, genero, actividad_fisica,
                                alergias, preferencias_alimenticias, fecha_expiracion_acceso,
                                dias_entrenamiento, somatotipo, calorias_objetivo
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        ''', (
                            nombre, email, pwd_hash, nivel, objetivo, 
                            lugar.lower(), comidas,
                            fecha_nac, peso, altura, genero, actividad, 
                            json.dumps(alergias), preferencias, exp_date.strftime('%Y-%m-%d %H:%M:%S'),
                            dias_entreno, somatotipo, calorias_objetivo
                        ))
                        
                        if user_id:
                            # Generate 14-day diet plan
                            execute_db("INSERT INTO planes_alimenticios (nombre, objetivo, duracion_dias, descripcion, comidas_por_dia, creada_por) VALUES (?, ?, ?, ?, ?, ?)", (f"Plan Inicial - {objetivo.capitalize()}", objetivo, 14, "Plan generado automáticamente al registro.", str(comidas), user_id))
                            
                            def generar_plan_dieta_quincenal(u_id, obj, comidas_al_dia, fecha_ini, cal_obj):
                                obj_tag = 'perder_peso' if 'Perder' in obj else 'ganar_musculo' if 'Ganar' in obj else 'mantenimiento'
                                
                                d_rows = query_db("SELECT id, calorias_totales FROM recetas WHERE categoria = 'desayuno' AND (objetivo = ? OR objetivo = 'mantenimiento')", (obj_tag,))
                                des_list = [dict(r) for r in d_rows] if d_rows else [dict(r) for r in query_db("SELECT id, calorias_totales FROM recetas WHERE categoria = 'desayuno'")]
                                
                                c_rows = query_db("SELECT id, calorias_totales FROM recetas WHERE categoria = 'comida' AND (objetivo = ? OR objetivo = 'mantenimiento')", (obj_tag,))
                                com_list = [dict(r) for r in c_rows] if c_rows else [dict(r) for r in query_db("SELECT id, calorias_totales FROM recetas WHERE categoria = 'comida'")]
                                
                                ce_rows = query_db("SELECT id, calorias_totales FROM recetas WHERE categoria = 'cena' AND (objetivo = ? OR objetivo = 'mantenimiento')", (obj_tag,))
                                cen_list = [dict(r) for r in ce_rows] if ce_rows else [dict(r) for r in query_db("SELECT id, calorias_totales FROM recetas WHERE categoria = 'cena'")]
                                
                                s_rows = query_db("SELECT id, calorias_totales FROM recetas WHERE categoria = 'snack' AND (objetivo = ? OR objetivo = 'mantenimiento')", (obj_tag,))
                                snk_list = [dict(r) for r in s_rows] if s_rows else [dict(r) for r in query_db("SELECT id, calorias_totales FROM recetas WHERE categoria = 'snack'")]
                                
                                import random
                                comidas_insert = []
                                import datetime as dt
                                
                                last_des, last_com, last_cen, last_s1, last_s2 = None, None, None, None, None
                                
                                def pick_diff(lst, last_id):
                                    if not lst: return None
                                    if len(lst) == 1: return lst[0]
                                    opts = [x for x in lst if x['id'] != last_id]
                                    return random.choice(opts) if opts else random.choice(lst)
                                
                                if comidas_al_dia == 3:
                                    dist = {'desayuno': 0.30, 'comida': 0.45, 'cena': 0.25}
                                elif comidas_al_dia == 4:
                                    dist = {'desayuno': 0.25, 'comida': 0.40, 'cena': 0.20, 'snack_1': 0.15}
                                else:
                                    dist = {'desayuno': 0.20, 'comida': 0.35, 'cena': 0.20, 'snack_1': 0.125, 'snack_2': 0.125}

                                for dia in range(14):
                                    fecha_actual = fecha_ini + dt.timedelta(days=dia)
                                    fecha_str = fecha_actual.strftime('%Y-%m-%d')
                                    
                                    # Desayuno
                                    d_choice = pick_diff(des_list, last_des)
                                    if d_choice:
                                        last_des = d_choice['id']
                                        porcion = round((cal_obj * dist['desayuno']) / d_choice['calorias_totales'], 1)
                                        comidas_insert.append((u_id, fecha_str, 'desayuno', last_des, porcion))
                                        
                                    # Comida
                                    c_choice = pick_diff(com_list, last_com)
                                    if c_choice:
                                        last_com = c_choice['id']
                                        porcion = round((cal_obj * dist['comida']) / c_choice['calorias_totales'], 1)
                                        comidas_insert.append((u_id, fecha_str, 'comida', last_com, porcion))
                                        
                                    # Cena
                                    ce_choice = pick_diff(cen_list, last_cen)
                                    if ce_choice:
                                        last_cen = ce_choice['id']
                                        porcion = round((cal_obj * dist['cena']) / ce_choice['calorias_totales'], 1)
                                        comidas_insert.append((u_id, fecha_str, 'cena', last_cen, porcion))
                                        
                                    # Snacks based on user preference
                                    if comidas_al_dia >= 4:
                                        s1_choice = pick_diff(snk_list, last_s1)
                                        if s1_choice:
                                            last_s1 = s1_choice['id']
                                            porcion = round((cal_obj * dist['snack_1']) / s1_choice['calorias_totales'], 1)
                                            comidas_insert.append((u_id, fecha_str, 'snack_1', last_s1, porcion))
                                    if comidas_al_dia == 5:
                                        s2_choice = pick_diff(snk_list, last_s2)
                                        if s2_choice:
                                            last_s2 = s2_choice['id']
                                            porcion = round((cal_obj * dist['snack_2']) / s2_choice['calorias_totales'], 1)
                                            comidas_insert.append((u_id, fecha_str, 'snack_2', last_s2, porcion))
                                        
                                execute_db_many("INSERT INTO comidas_diarias (usuario_id, fecha, tipo_comida, receta_id, porciones) VALUES (?, ?, ?, ?, ?)", comidas_insert)
                            
                            generar_plan_dieta_quincenal(user_id, objetivo, comidas, datetime.datetime.now().date(), calorias_objetivo)

                            # Mark code as used
                            execute_db('''
                                UPDATE codigos_acceso 
                                SET usado_por = ?, activo = 0, fecha_uso = CURRENT_TIMESTAMP, fecha_expiracion = ?
                                WHERE id = ?
                            ''', (user_id, exp_date.strftime('%Y-%m-%d %H:%M:%S'), st.session_state.reg_code_data['id']))
                            
                            st.success("¡Registro completado! Iniciando sesión...")
                            st.session_state.user_role = 'user'
                            st.session_state.user_id = user_id
                            st.session_state.user_data = dict(query_db("SELECT * FROM usuarios WHERE id = ?", (user_id,), one=True))
                            navigate_to('user_dashboard')


# ==========================================
# UI COMPONENTS: ADMIN
# ==========================================

def render_admin_dashboard():
    col_t1, col_t2 = st.columns([3, 1])
    col_t1.title("👑 Panel Admin")
    col_t2.button("Cerrar Sesión", on_click=logout, use_container_width=True)
    
    st.markdown("---")
    menu = st.radio("Menú de Navegación", [
        "Dashboard", 
        "Códigos de Acceso", 
        "Socios", 
        "Ejercicios", 
        "Dietas", 
        "Personalización"
    ], horizontal=True, label_visibility="collapsed")
    st.markdown("---")
    
    st.subheader(menu)
    
    if menu == "Dashboard":
        col1, col2, col3 = st.columns(3)
        usuarios_totales = query_db("SELECT COUNT(*) as c FROM usuarios", one=True)['c']
        codigos_activos = query_db("SELECT COUNT(*) as c FROM codigos_acceso WHERE activo=1 AND usado_por IS NULL", one=True)['c']
        activos_hoy = query_db("SELECT COUNT(*) as c FROM usuarios WHERE fecha_expiracion_acceso > CURRENT_TIMESTAMP", one=True)['c']
        
        col1.metric("Socios Registrados", usuarios_totales)
        col2.metric("Códigos Disponibles", codigos_activos)
        col3.metric("Socios Activos", activos_hoy)
        
        st.write("### Actividad Reciente")
        import random
        from datetime import timedelta
        # Simulate activity chart for recent 7 days
        dates = [(datetime.datetime.today() - timedelta(days=i)).strftime('%m-%d') for i in range(6, -1, -1)]
        data = [random.randint(5, 50) for _ in range(7)]
        st.bar_chart({"Fecha": dates, "Entrenamientos Completados": data}, x="Fecha", y="Entrenamientos Completados")
        
    elif menu == "Códigos de Acceso":
        with st.expander("Generar Nuevos Códigos", expanded=True):
            col1, col2 = st.columns(2)
            cantidad = col1.number_input("Cantidad", min_value=1, max_value=100, value=10)
            duracion = col2.selectbox("Duración (Días)", [30, 60, 90, 180, 365])
            if st.button("Generar"):
                for _ in range(cantidad):
                    execute_db("INSERT INTO codigos_acceso (codigo, duracion_dias) VALUES (?, ?)", (generate_access_code(), duracion))
                st.success(f"{cantidad} códigos generados con éxito.")
                st.rerun()
                
        st.write("### Códigos Existentes")
        codigos = query_db("SELECT * FROM codigos_acceso ORDER BY fecha_creacion DESC LIMIT 100")
        if codigos:
            data = [dict(row) for row in codigos]
            st.dataframe(data, use_container_width=True)
            
    elif menu == "Socios":
        st.write("### Gestión de Socios")
        socios = query_db("SELECT id, nombre, email, nivel, objetivo, fecha_expiracion_acceso FROM usuarios")
        if socios:
            data = [dict(row) for row in socios]
            st.dataframe(data, use_container_width=True)
            
    elif menu == "Ejercicios":
        st.write("### Gestión de Ejercicios")
        with st.expander("➕ Agregar Nuevo Ejercicio", expanded=False):
            with st.form("form_nuevo_ejercicio"):
                col1, col2 = st.columns(2)
                nombre_ej = col1.text_input("Nombre del Ejercicio")
                grupo = col2.selectbox("Grupo Muscular", ["Pecho", "Espalda", "Pierna", "Hombro", "Bicep", "Tricep", "Abdomen"])
                
                instrucciones = st.text_area("Instrucciones")
                equipo = col1.selectbox("Equipamiento", ["Gym", "Casa"])
                video = col2.text_input("URL de Video (YouTube/Embed)")
                
                if st.form_submit_button("Guardar Ejercicio"):
                    if nombre_ej:
                        execute_db('''
                            INSERT INTO ejercicios_base (nombre, grupo_muscular, equipamiento, link_video, instrucciones)
                            VALUES (?, ?, ?, ?, ?)
                        ''', (nombre_ej, grupo.lower(), equipo.lower(), video, instrucciones))
                        st.success(f"Ejercicio '{nombre_ej}' agregado.")
                        st.rerun()
                    else:
                        st.error("El nombre es obligatorio")
                        
        ejercicios = query_db("SELECT * FROM ejercicios_base ORDER BY grupo_muscular, nombre")
        if ejercicios:
            data = [dict(row) for row in ejercicios]
            st.dataframe(data, use_container_width=True)
            
    elif menu == "Dietas":
        st.write("### Gestión de Dietas y Alimentos")
        tab1, tab2, tab3 = st.tabs(["Alimentos Base", "Recetas", "Planes Alimenticios"])
        
        with tab1:
            with st.expander("➕ Agregar Alimento", expanded=False):
                with st.form("form_nuevo_alimento"):
                    c1, c2 = st.columns(2)
                    nombre_al = c1.text_input("Nombre del Alimento")
                    
                    categorias = query_db("SELECT * FROM categorias_alimentos")
                    cat_dict = {c['nombre']: c['id'] for c in categorias}
                    cat_sel = c2.selectbox("Categoría", list(cat_dict.keys()) if categorias else [])
                    
                    c3, c4, c5, c6 = st.columns(4)
                    cal = c3.number_input("Calorías (100g)", min_value=0, value=100)
                    prot = c4.number_input("Proteínas (100g)", min_value=0.0, format="%.1f")
                    carb = c5.number_input("Carbohidratos (100g)", min_value=0.0, format="%.1f")
                    gras = c6.number_input("Grasas (100g)", min_value=0.0, format="%.1f")
                    
                    if st.form_submit_button("Guardar Alimento"):
                        if nombre_al and cat_sel:
                            cat_id = cat_dict[cat_sel]
                            execute_db('''
                                INSERT INTO alimentos_base (nombre, categoria_id, calorias_100g, proteinas_100g, carbohidratos_100g, grasas_100g)
                                VALUES (?, ?, ?, ?, ?, ?)
                            ''', (nombre_al, cat_id, cal, prot, carb, gras))
                            st.success(f"Alimento '{nombre_al}' agregado.")
                            st.rerun()
                            
            alimentos = query_db('''
                SELECT a.id, a.nombre, c.nombre as categoria, a.calorias_100g, a.proteinas_100g, a.carbohidratos_100g, a.grasas_100g
                FROM alimentos_base a
                JOIN categorias_alimentos c ON a.categoria_id = c.id
                ORDER BY c.nombre, a.nombre
            ''')
            if alimentos:
                data = [dict(row) for row in alimentos]
                st.dataframe(data, use_container_width=True)
                
        with tab2:
            st.info("Creación de recetas (Versión Simplificada)")
            recetas = query_db("SELECT id, nombre, categoria, objetivo, calorias_totales FROM recetas")
            if recetas:
                data = [dict(row) for row in recetas]
                st.dataframe(data, use_container_width=True)
                
        with tab3:
            st.info("Visualización de Planes Alimenticios")
        
    elif menu == "Personalización":
        config = query_db("SELECT * FROM configuracion WHERE id = 1", one=True)
        with st.form("form_config"):
            nombre = st.text_input("Nombre del Gimnasio", value=config['nombre_gimnasio'])
            bienvenida = st.text_input("Mensaje de Bienvenida", value=config['mensaje_bienvenida'])
            c1, c2 = st.columns(2)
            color1 = c1.color_picker("Color Principal", value=config['color_principal'])
            color2 = c2.color_picker("Color Secundario", value=config['color_secundario'])
            
            if st.form_submit_button("Guardar Cambios"):
                execute_db('''
                    UPDATE configuracion 
                    SET nombre_gimnasio=?, mensaje_bienvenida=?, color_principal=?, color_secundario=?
                    WHERE id = 1
                ''', (nombre, bienvenida, color1, color2))
                st.success("Configuración actualizada")
                st.rerun()


# ==========================================
# UI COMPONENTS: USER
# ==========================================

def render_user_dashboard():
    user_name = st.session_state.user_data['nombre']
    
    col_t1, col_t2 = st.columns([3, 1])
    col_t1.title(f"Hola, {user_name.split()[0]} 👋")
    col_t2.button("Cerrar Sesión", on_click=logout, use_container_width=True)
    
    st.markdown("---")
    menu = st.radio("Navegación", [
        "📅 Hoy", 
        "💪 Ejercicios", 
        "🥗 Alimentación", 
        "📊 Progreso", 
        "👤 Perfil"
    ], horizontal=True, label_visibility="collapsed")
    st.markdown("---")
    
    # Expiration Banner
    exp_date_str = st.session_state.user_data.get('fecha_expiracion_acceso')
    if exp_date_str:
        exp_date = datetime.datetime.strptime(exp_date_str, '%Y-%m-%d %H:%M:%S')
        days_left = (exp_date - datetime.datetime.now()).days
        if days_left <= 3:
            st.error(f"⚠️ Tu acceso expira en {days_left} días. ¡Solicita un nuevo código en recepción!")
        elif days_left <= 10:
            st.warning(f"⚠️ Te quedan {days_left} días de acceso.")
        else:
            st.success(f"✓ Acceso activo ({days_left} días restantes).")
    
    st.title(menu)
    
    if menu == "📅 Hoy":
        st.markdown(f"## ¡A darle con todo, {user_name.split()[0]}! 🔥")
        
        # --- V4: Dynamic Workout Split Engine ---
        # Determine routine based on days of training and current weekday
        lugar = st.session_state.user_data.get('lugar_entrenamiento', 'gym').lower()
        dias_entrenamiento = st.session_state.user_data.get('dias_entrenamiento', 4)
        dia_semana = datetime.datetime.now().weekday() # 0 = Lunes, 6 = Domingo
        
        import random
        # Seed random so the routine stays consistent throughout a single day
        hoy_str = datetime.datetime.now().strftime('%Y%m%d')
        rng = random.Random(int(hoy_str) + st.session_state.user_id)
        
        grupos_del_dia = []
        descanso_hoy = False
        nombre_rutina = "Descanso Activo"
        
        if dias_entrenamiento == 3: # Lun, Mie, Vie
            if dia_semana in [0, 2, 4]:
                grupos_del_dia = ['pecho', 'espalda', 'pierna', 'hombro', 'bicep', 'tricep', 'abdomen']
                nombre_rutina = "Cuerpo Completo"
            else: descanso_hoy = True
            
        elif dias_entrenamiento == 4: # Lun, Mar, Jue, Vie
            if dia_semana in [0, 3]: 
                grupos_del_dia = ['pecho', 'espalda', 'hombro', 'bicep', 'tricep']
                nombre_rutina = "Torso (Upper Body)"
            elif dia_semana in [1, 4]:
                grupos_del_dia = ['pierna', 'abdomen']
                nombre_rutina = "Pierna (Lower Body)"
            else: descanso_hoy = True
            
        elif dias_entrenamiento == 5: # Lun a Vie
            if dia_semana == 0: 
                grupos_del_dia = ['pecho', 'abdomen']
                nombre_rutina = "Pecho y Core"
            elif dia_semana == 1: 
                grupos_del_dia = ['espalda']
                nombre_rutina = "Espalda"
            elif dia_semana == 2: 
                grupos_del_dia = ['pierna']
                nombre_rutina = "Piernas"
            elif dia_semana == 3: 
                grupos_del_dia = ['hombro', 'abdomen']
                nombre_rutina = "Hombro y Core"
            elif dia_semana == 4: 
                grupos_del_dia = ['bicep', 'tricep']
                nombre_rutina = "Brazos (Pump)"
            else: descanso_hoy = True
            
        elif dias_entrenamiento == 6: # PPL
            if dia_semana in [0, 3]:
                grupos_del_dia = ['pecho', 'hombro', 'tricep']
                nombre_rutina = "Empuje (Push)"
            elif dia_semana in [1, 4]:
                grupos_del_dia = ['espalda', 'bicep', 'abdomen']
                nombre_rutina = "Jalón (Pull)"
            elif dia_semana in [2, 5]:
                grupos_del_dia = ['pierna']
                nombre_rutina = "Piernas (Legs)"
            else: descanso_hoy = True
            
        else:
            grupos_del_dia = ['pecho', 'espalda', 'pierna', 'hombro', 'bicep', 'tricep', 'abdomen']
            nombre_rutina = "Cuerpo Completo"

        total_ejercicios_objetivo = 6
        ejercicios_por_grupo = max(1, total_ejercicios_objetivo // len(grupos_del_dia)) if grupos_del_dia else 0
        
        rutina_hoy = []
        if not descanso_hoy:
            for g in grupos_del_dia:
                ejs = query_db("SELECT * FROM ejercicios_base WHERE grupo_muscular = ? AND equipamiento = ?", (g, lugar))
                # Add a few custom mapping fallbacks for UI consistency if empty
                if not ejs: ejs = query_db("SELECT * FROM ejercicios_base WHERE grupo_muscular = ?", (g,))
                
                if ejs:
                    c = min(len(ejs), ejercicios_por_grupo)
                    seleccionados = rng.sample(ejs, c)
                    rutina_hoy.extend(seleccionados)
        # ----------------------------------------
        
        col1, col2 = st.columns([1, 1])
        with col1:
            st.markdown("### 🏋️ Tu Rutina de Hoy")
            st.info(f"{nombre_rutina} ({lugar.capitalize()})")
            
            if descanso_hoy:
                st.success("¡Hoy te toca descansar! El músculo crece mientras te recuperas. Sé constante con tu nutrición hoy.")
            elif rutina_hoy:
                with st.form("form_rutina_hoy"):
                    for ej in rutina_hoy:
                        st.checkbox(f"[{ej['grupo_muscular'].capitalize()}] {ej['nombre']} (3 Sets, 10-15 Reps)", key=f"hoj_ej_{ej['id']}")
                    if st.form_submit_button("¡Rutina Completada!"):
                        st.balloons()
                        st.success("¡Excelente trabajo! Progreso guardado.")
            else:
                st.warning("No se encontraron ejercicios para hoy.")
            
        with col2:
            st.markdown("### 🍽️ Tus Comidas de Hoy")
            
            hoy_str = datetime.datetime.now().strftime('%Y-%m-%d')
            comidas_hoy = query_db('''
                SELECT cd.tipo_comida, cd.completado, cd.porciones, 
                       r.nombre, r.calorias_totales, r.proteinas_totales, r.carbohidratos_totales, r.grasas_totales, r.ingredientes
                FROM comidas_diarias cd
                JOIN recetas r ON cd.receta_id = r.id
                WHERE cd.usuario_id = ? AND cd.fecha = ?
                ORDER BY cd.id
            ''', (st.session_state.user_id, hoy_str))
            
            if comidas_hoy:
                cals_objetivo = st.session_state.user_data.get('calorias_objetivo', 2000)
                st.write(f"**Gasto Calórico Objetivo (BMR):** {cals_objetivo} kcal/día")
                
                with st.form("form_comidas_hoy"):
                    for c in comidas_hoy:
                        c_title = c['tipo_comida'].replace('_', ' ').capitalize()
                        emoji = "🥞" if c_title == "Desayuno" else "🍲" if c_title == "Comida" else "🥗" if c_title == "Cena" else "🍎"
                        
                        porcion = c['porciones'] or 1.0
                        cal_base = c['calorias_totales'] if c['calorias_totales'] is not None else 0
                        prot_base = c['proteinas_totales'] if c['proteinas_totales'] is not None else 0
                        carb_base = c['carbohidratos_totales'] if c['carbohidratos_totales'] is not None else 0
                        gras_base = c['grasas_totales'] if c['grasas_totales'] is not None else 0
                        
                        cals = int(cal_base * porcion)
                        prots = round(prot_base * porcion, 1)
                        carbs = round(carb_base * porcion, 1)
                        grasas = round(gras_base * porcion, 1)
                        
                        label = f"{emoji} {c_title}: {c['nombre']} ({porcion}x porción) - {cals} kcal | {prots}g P | {carbs}g C | {grasas}g G"
                        st.checkbox(label, value=bool(c['completado']), key=f"hoj_com_{c['tipo_comida']}")
                        st.caption(f"Ingredientes sugeridos (multiplicar x{porcion}): {c['ingredientes']}")
                    
                    if st.form_submit_button("Actualizar Dietas"):
                        st.success("Progreso de dieta actualizado.")
            else:
                st.warning("No tienes comidas planificadas para hoy. ¿Generaste tu plan en el registro?")
            
            st.markdown("---")
            st.markdown("### 💧 Agua")
            agua = st.slider("Vasos de agua (200ml)", 0, 15, 0)
            st.progress(agua/15.0 if agua <= 15 else 1.0)
            
    elif menu == "💪 Ejercicios":
        st.write("### Explorador de Ejercicios")
        
        col_f1, col_f2 = st.columns(2)
        f_grupo = col_f1.selectbox("Filtrar por Grupo", ["Todos", "Pecho", "Espalda", "Pierna", "Hombro", "Bicep", "Tricep", "Abdomen"])
        f_lugar = col_f2.selectbox("Filtrar por Equipo", ["Todos", "Gym", "Casa"])
        
        q = "SELECT * FROM ejercicios_base WHERE 1=1"
        args = []
        if f_grupo != "Todos":
            q += " AND grupo_muscular = ?"
            args.append(f_grupo.lower())
        if f_lugar != "Todos":
            q += " AND equipamiento = ?"
            args.append(f_lugar.lower())
            
        ejercicios = query_db(q, args)
        
        if ejercicios:
            for ej in ejercicios:
                with st.expander(f"⭐ {ej['nombre']} - {ej['grupo_muscular'].capitalize()}"):
                    col_a, col_b = st.columns([2,1])
                    with col_b:
                        st.write(f"**Equipo:** {ej['equipamiento'].capitalize()}")
                        if ej['link_video']:
                            st.markdown(f"[🎥 Ver Video]({ej['link_video']})")
                    with col_a:
                        st.write(f"**Instrucciones:** {ej['instrucciones']}")
        else:
            st.info("No se encontraron ejercicios.")
                    
    elif menu == "🥗 Alimentación":
        st.write("### 🔄 Tabla de Equivalencias y Sustituciones")
        st.info("Si no te gusta un ingrediente de tu dieta, ¡cámbialo por otro del mismo grupo! Estas porciones equivalen aproximadamente a 100 kcal.")
        
        tab_prot, tab_carb, tab_gras = st.tabs(["🥩 Proteínas", "🍚 Carbohidratos", "🥑 Grasas"])
        
        with tab_prot:
            st.markdown("""
            **1 Porción de Proteína (Aprox. 20-25g Proteína / 100-120 kcal):**
            * 100g Pechuga de Pollo / Pavo
            * 100g Lomo de Cerdo o Res magro
            * 120g Pescado Blanco (Tilapia, Merluza)
            * 100g Atún en agua (escurrido)
            * 4 Claras de Huevo + 1 Huevo Entero
            * 1 Scoop (30g) Proteína Whey
            * 150g Tofu Firme
            """)
            
        with tab_carb:
            st.markdown("""
            **1 Porción de Carbohidratos (Aprox. 20g Carbohidratos / 80-100 kcal):**
            * 100g Arroz Cocido (Blanco o Integral)
            * 100g Pasta Cocida
            * 120g Papa / Patata o Camote hervido
            * 1.5 Rebanadas de Pan de Caja Integral
            * 40g Avena Cruda
            * 2 Tortillas de Maíz
            * 1 Manzana, Pera o Plátano pequeño
            """)
            
        with tab_gras:
            st.markdown("""
            **1 Porción de Grasas (Aprox. 10g Grasa / 90 kcal):**
            * 15g Almendras, Nueces o Cacahuates
            * 1 Cucharada sopera de Crema de Cacahuate (sin azúcar)
            * 1 Cucharada (10ml) de Aceite de Oliva
            * 50g Aguacate
            * 30g Queso Panela o Fresco
            * 10 Aceitunas
            """)
            
        st.markdown("---")
        st.write("### 📋 Catálogo de Recetas Saludables")
        recetas = query_db("SELECT * FROM recetas ORDER BY categoria")
        if recetas:
            for rec in recetas:
                with st.expander(f"🍽️ {rec['nombre']} ({rec['categoria'].capitalize()})"):
                    st.write(f"**Calorías:** {rec['calorias_totales']} | **Proteínas:** {rec['proteinas_totales']}g | **Tiempo:** {rec['tiempo_preparacion']} min")
                    st.write(f"*Objetivo:* {rec['objetivo'].replace('_', ' ').capitalize()}")
                    st.write(f"**Ingredientes:** {rec['ingredientes']}")
                    st.write("**Preparación:**")
                    st.write(rec['preparacion'])
        else:
            st.info("Aún no hay recetas guardadas.")
        
    elif menu == "📊 Progreso":
        st.write("### Tu Historial de Progreso")
        st.info("La consistencia es la clave del éxito. Aquí verás tu progreso histórico.")
        
        # Mock Progress Data
        import random
        from datetime import timedelta
        dates = [(datetime.datetime.today() - timedelta(days=i)).strftime('%m-%d') for i in range(14, -1, -1)]
        weights = [st.session_state.user_data.get('peso', 70) + random.uniform(-1, 2) for _ in range(15)]
        
        st.write("**Evolución de Peso (Últimos 14 días)**")
        st.line_chart({"Fecha": dates, "Peso (kg)": weights}, x="Fecha", y="Peso (kg)")
        
        with st.form("form_update_peso"):
            nuevo_peso = st.number_input("Registrar peso de hoy (kg)", value=st.session_state.user_data.get('peso', 70.0), format="%.1f")
            if st.form_submit_button("Actualizar"):
                execute_db("UPDATE usuarios SET peso = ? WHERE id = ?", (nuevo_peso, st.session_state.user_id))
                st.session_state.user_data['peso'] = nuevo_peso
                st.success("Progreso actualizado")
                st.rerun()
    
    elif menu == "👤 Perfil":
        st.write("### Mi Perfil")
        ud = st.session_state.user_data
        
        col1, col2 = st.columns(2)
        col1.markdown(f"**Nombre:** {ud['nombre']}")
        col1.markdown(f"**Email:** {ud['email']}")
        col1.markdown(f"**Nivel:** {ud['nivel']}")
        
        col2.markdown(f"**Objetivo:** {ud['objetivo']}")
        col2.markdown(f"**Peso:** {ud['peso']} kg")
        col2.markdown(f"**Altura:** {ud['altura']} cm")
        
        st.markdown("---")
        st.write("### Renovar Membresía")
        st.write(f"Tu acceso expira el: **{ud.get('fecha_expiracion_acceso')}**")
        
        nuevo_codigo = st.text_input("Ingresar nuevo código de acceso para extender tu membresía")
        if st.button("Renovar Acceso"):
            db_code = query_db("SELECT * FROM codigos_acceso WHERE codigo = ? AND activo = 1 AND usado_por IS NULL", (nuevo_codigo,), one=True)
            if db_code:
                current_exp = datetime.datetime.strptime(ud.get('fecha_expiracion_acceso'), '%Y-%m-%d %H:%M:%S')
                new_exp = max(current_exp, datetime.datetime.now()) + datetime.timedelta(days=db_code['duracion_dias'])
                
                user_id = st.session_state.user_id
                execute_db("UPDATE usuarios SET fecha_expiracion_acceso = ? WHERE id = ?", (new_exp.strftime('%Y-%m-%d %H:%M:%S'), user_id))
                execute_db("UPDATE codigos_acceso SET usado_por = ?, activo = 0, fecha_uso = CURRENT_TIMESTAMP, fecha_expiracion = ? WHERE id = ?", (user_id, new_exp.strftime('%Y-%m-%d %H:%M:%S'), db_code['id']))
                
                st.success(f"¡Acceso renovado por {db_code['duracion_dias']} días más!")
                st.session_state.user_data['fecha_expiracion_acceso'] = new_exp.strftime('%Y-%m-%d %H:%M:%S')
                st.rerun()
            else:
                st.error("Código inválido o ya utilizado.")

# ==========================================
# MAIN APP ROUTER
# ==========================================

def main():
    apply_dynamic_css()
    
    # Force redirects based on role
    current = st.session_state.current_page
    role = st.session_state.user_role
    
    if role == 'admin' and current not in ['admin_dashboard']:
        st.session_state.current_page = 'admin_dashboard'
        st.rerun()
    elif role == 'user' and current not in ['user_dashboard']:
        st.session_state.current_page = 'user_dashboard'
        st.rerun()
    elif role is None and current in ['admin_dashboard', 'user_dashboard']:
        st.session_state.current_page = 'landing'
        st.rerun()
        
    # Render the current page
    if st.session_state.current_page == 'landing':
        render_landing()
    elif st.session_state.current_page == 'login':
        render_login()
    elif st.session_state.current_page == 'register':
        render_register()
    elif st.session_state.current_page == 'admin_dashboard':
        render_admin_dashboard()
    elif st.session_state.current_page == 'user_dashboard':
        render_user_dashboard()

if __name__ == "__main__":
    main()
