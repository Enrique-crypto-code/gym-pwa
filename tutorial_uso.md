# Manual de Instalación y Uso: Gym PWA V5

¡Bienvenido! Este es tu sistema integral que funciona como **Entrenador Virtual** y **Nutriólogo Dinámico**.

## Requisitos Previos

Necesitas tener **Python** instalado en tu computadora (se recomienda versión 3.9 o superior).

## Instalación Paso a Paso

1. Descarga o clona la carpeta del proyecto en tu computadora.
2. Abre la consola (Terminal, Símbolo del Sistema o PowerShell) y navega hasta la carpeta del proyecto.
   ```bash
   cd ruta/hacia/gym_pwa
   ```
3. Instala las dependencias necesarias ejecutando el siguiente comando:
   ```bash
   pip install -r requirements.txt
   ```
4. ¡Inicia el servidor! Para encender el sistema, ejecuta:
   ```bash
   python -m streamlit run gimnasio_app_completa.py
   ```
5. Esto abrirá automáticamente la aplicación en la dirección de tu navegador: `http://localhost:8501`.

## Entorno de Administrador

Para gestionar el gimnasio, ve a la pestaña **"Soy Administrador"** en la página de inicio.
- **Contraseña Maestra:** `GymAdmin2025`

Desde ahí podrás:
- **Generar códigos de acceso** que entregarás a tus nuevos clientes.
- Añadir **Recetas**, **Alimentos Base** y **Ejercicios**.
- Visualizar el número de miembros inscritos y sus fechas de vigencia.

## Entorno del Socio (Cliente)

Para que tus clientes usen la app:
1. Pídeles que accedan desde su celular a la página (estando en la misma red Wi-Fi o si subes el sistema a la nube).
2. Deberán hacer clic en **Registrarme** y usar el *Código de Acceso* que tú les diste.
3. El sistema les hará un cuestionario interactivo sobre su *Tipo de Cuerpo* y sus *Días de entrenamiento*.
4. Automáticamente la app calculará su BMR y los dotará de rutina y dieta súper personalizada en la pestaña de **Hoy** (El Entrenador/Nutriólogo Dedicado).

¡Disfruta ver crecer tu negocio!
