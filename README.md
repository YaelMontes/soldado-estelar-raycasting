# Soldado Estelar — Shooter en Primera Persona (Raycasting) con Pygame

## ¿Por qué hice este proyecto?
Como estudiante de Ingeniería Mecatrónica, desarrollé **Soldado Estelar** (`3D.py`), un videojuego *shooter* en primera persona utilizando *raycasting* y sprites generados por código en `pygame`. El proyecto incluye 10 planetas con distintas paletas, 4 tipos de enemigos, colonos y criaturas neutrales, misiones de rescate de rehenes y minimapa. El reto técnico principal fue combinar el trazado de rayos por columna con un *Z-buffer* para que los sprites queden ocultos detrás de las paredes y generar mapas navegables mediante búsqueda en anchura (`deque`).

## Cómo ejecutarlo
### Requisitos
- **Python 3** (probado con Python 3.14 en Windows y Geany).
- Librería **`pygame`**.

### Instalación y ejecución
1. Clona el repositorio:
   ```bash
   git clone [https://github.com/YaelMontes/soldado-estelar-raycasting.git](https://github.com/YaelMontes/soldado-estelar-raycasting.git)
   Instala pygame y ejecuta el juego:
   pip install pygame
python 3D.py
Controles
W / S o Flechas Arriba / Abajo: avanzar / retroceder.

A / D: moverse lateralmente.

Ratón o Flechas Izquierda / Derecha: girar cámara.

Clic izquierdo o ESPACIO: disparar.

M: mostrar u ocultar minimapa.

ESC: pausar.
