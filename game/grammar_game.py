import arcade
import random
import math
import time

from config import (
    SCREEN_WIDTH, SCREEN_HEIGHT, SCREEN_TITLE,
    LANES, LANE_WIDTH,   # LANE_WIDTH se mantiene importado por compatibilidad con FallingWord
    HITBOX_HEIGHT, HITBOX_Y,
    START_LIVES,
    BASE_FALL_SPEED
)

from utils.loader import load_data
from game.states import STATE_START, STATE_MENU, STATE_GAME, STATE_GAMEOVER, STATE_PAUSE
from game.falling_word import FallingWord


# NUEVO: settings de dificultad (archivo limpio separado)
from game.difficulty import get_difficulty_settings


class GrammarGame(arcade.Window):
    def __init__(self):
        super().__init__(SCREEN_WIDTH, SCREEN_HEIGHT, SCREEN_TITLE)

        # Pantalla completa por defecto (puedes quitarlo si quieres)
        self.set_fullscreen(True)

        arcade.set_background_color(arcade.color.BLACK)

        # Inicia en pantalla de titulo
        self.current_state = STATE_START

        self.game_data = []
        self.current_sentences = []

        self.word_list = arcade.SpriteList()
        self.current_sentence_idx = 0
        self.current_wave_idx = 0

        self.score = 0
        self.lives = START_LIVES
        self.constructed_sentence = ""

        # Flash feedback
        self.flash_alpha = 0
        self.flash_color = arcade.color.GREEN

        # --- MENU CONFIG ---
        self.selected_difficulty = "facil"          # ids de UI
        self.selected_tense = "presente_simple"     # debe existir en data.json
        self.selected_theme = "comida"              # debe existir en data.json

        # --- Valores base (siempre iguales) ---
        self.base_fall_speed = float(BASE_FALL_SPEED)
        self.base_hitbox_height = float(HITBOX_HEIGHT)

        # --- Valores activos (cambian según dificultad seleccionada al iniciar partida) ---
        self.fall_speed = self.base_fall_speed
        self.hitbox_height = self.base_hitbox_height

        self.menu_buttons = []
        self.start_button = None
        self.menu_y = {}

        self._init_menu_layout()

    # -------------------------
    # RESIZE
    # -------------------------
    def on_resize(self, width, height):
        super().on_resize(width, height)
        self._init_menu_layout()

    # -------------------------
    # DIFFICULTY HELPERS
    # -------------------------
    def _difficulty_ui_to_settings_key(self) -> str:
        """
        Convierte tu ID de UI (facil/normal/dificil) a la llave que usa difficulty.py
        """
        mapping = {
            "facil": "Easy",
            "normal": "Normal",
            "dificil": "Hard",
        }
        return mapping.get(self.selected_difficulty, "Easy")

    def apply_difficulty_settings(self):
        """
        Aplica SOLO al iniciar la partida (cuando el jugador ya seleccionó en el menú).
        Cambia gameplay REAL: velocidad y hitbox.
        """
        # Reset a base (Fácil)
        self.fall_speed = self.base_fall_speed
        self.hitbox_height = self.base_hitbox_height

        # ✅ Actualización: Normal = +3% velocidad, hitbox -25%
        if self.selected_difficulty == "normal":
            self.fall_speed *= 1.70        # +70% velocidad
            self.hitbox_height *= 0.75     # 25% más pequeña

    # -------------------------
    # GAME FLOW
    # -------------------------
    def setup_game(self, tense, category):
        # Aplicar dificultad SOLO cuando se inicia partida desde el menú
        self.apply_difficulty_settings()

        self.game_data = load_data()

        self.current_sentences = [
            s for s in self.game_data
            if s.get("tense") == tense and s.get("category") == category
        ]

        self.current_sentence_idx = 0
        self.current_wave_idx = 0
        self.score = 0
        self.lives = START_LIVES
        self.constructed_sentence = ""
        self.word_list = arcade.SpriteList()

        # Si no hay oraciones, termina de forma clara (evita pantalla “vacía”)
        if not self.current_sentences:
            self.current_state = STATE_GAMEOVER
            return

        self.spawn_wave()
        self.current_state = STATE_GAME

    def spawn_wave(self):
        self.word_list = arcade.SpriteList()

        if self.current_sentence_idx >= len(self.current_sentences):
            self.current_state = STATE_GAMEOVER
            return

        if self.current_wave_idx == 0:
            self.constructed_sentence = ""

        sentence = self.current_sentences[self.current_sentence_idx]
        wave = sentence["waves"][self.current_wave_idx]

        options = [{"text": wave["correct"], "correct": True}]
        for dist in wave["distractors"]:
            options.append({"text": dist, "correct": False})

        random.shuffle(options)

        # Crea exactamente 4 palabras (una por carril)
        for i, option in enumerate(options):
            word = FallingWord(option["text"], i + 1, option["correct"])

            # ✅ Velocidad real según dificultad
            word.change_y = -self.fall_speed

            self.word_list.append(word)

    # -------------------------
    # DRAW
    def on_draw(self):
        self.clear()

        # --- 1. MÁQUINA DE ESTADOS VISUAL (Una sola cadena de if/elif) ---
        if self.current_state == STATE_START:
            self.draw_start()
        elif self.current_state == STATE_MENU:
            self.draw_menu()
        elif self.current_state == STATE_GAME:
            self.draw_gameplay()
        elif self.current_state == STATE_PAUSE:
            self.draw_gameplay()    # Dibujamos el juego de fondo...
            self.draw_pause_menu()  # ...y le ponemos el cartel de pausa encima
        elif self.current_state == STATE_GAMEOVER:
            self.draw_gameover()

        # --- 2. EFECTOS ESPECIALES (Se dibujan encima de cualquier pantalla) ---
        # Flash overlay
        if self.flash_alpha > 0:
            safe_color = (*self.flash_color[:3], int(self.flash_alpha))
            arcade.draw_lrbt_rectangle_filled(0, self.width, 0, self.height, safe_color)

        # --- 3. BOTÓN "X" GLOBAL DE SALIDA ---
        # Se dibuja al final para que siempre esté por encima de todo
        cx = self.width - 30
        cy = self.height - 30
        
        # Calculamos los bordes para un cuadro perfecto de 40x40 píxeles
        arcade.draw_lrbt_rectangle_filled(cx - 20, cx + 20, cy - 20, cy + 20, arcade.color.CRIMSON)
        arcade.draw_lrbt_rectangle_outline(cx - 20, cx + 20, cy - 20, cy + 20, arcade.color.WHITE, 2)
        
        # Agregamos "Arial" para evitar el crash del motor de texto en Windows
        arcade.draw_text(
            "X", cx, cy, 
            arcade.color.WHITE, 20, 
            anchor_x="center", anchor_y="center", bold=True,
            font_name="Arial"
        )

    def draw_start(self):
        W, H = self.width, self.height
        cx, cy = W / 2, H / 2

        # 1. Fondo colorido y alegre (Azul cielo oscuro en RGB para evitar errores)
        arcade.draw_lrbt_rectangle_filled(0, W, 0, H, (34, 64, 104))

        # 2. Título con efecto de sombra (Drop Shadow)
        title_size = int(max(H * 0.09, 45))
        # Sombra (negra, desplazada unos píxeles hacia abajo y derecha)
        arcade.draw_text("GrammarFlow", cx + 4, cy + H * 0.10 - 4, arcade.color.BLACK_LEATHER_JACKET, title_size, anchor_x="center", bold=True, font_name="Arial")
        # Texto principal (Amarillo vibrante)
        arcade.draw_text("GrammarFlow", cx, cy + H * 0.10, arcade.color.YELLOW, title_size, anchor_x="center", bold=True, font_name="Arial")

        # 3. Efecto de texto que "palpita" usando matemáticas
        pulse = (math.sin(time.time() * 5) + 1) / 2  # Oscila entre 0 y 1
        alpha = int(100 + 155 * pulse) # Transparencia que sube y baja
        color_pulsante = (*arcade.color.WHITE[:3], alpha)

        arcade.draw_text(
            "Presiona Enter para jugar", 
            cx, cy - H * 0.05, 
            color_pulsante, 
            int(max(H * 0.025, 18)), 
            anchor_x="center", bold=True, font_name="Arial"
        )

    def draw_menu(self):
        W, H = self.width, self.height
        cx = W / 2

        # --- FONDO DEL MENÚ (Se dibuja PRIMERO para no tapar el texto) ---
        arcade.draw_lrbt_rectangle_filled(0, W, 0, H, (34, 64, 104))

        # --- Título con el mismo estilo del Start ---
        title_size = int(max(H * 0.055, 28))
        arcade.draw_text("GrammarFlow", cx + 2, H * 0.86 - 2, arcade.color.BLACK_LEATHER_JACKET, title_size, anchor_x="center", bold=True, font_name="Arial")
        arcade.draw_text("GrammarFlow", cx, H * 0.86, arcade.color.YELLOW, title_size, anchor_x="center", bold=True, font_name="Arial")
        
        arcade.draw_text(
            "CONFIGURACIÓN DE PARTIDA",
            cx,
            H * 0.81,
            arcade.color.LIGHT_GRAY, # Gris claro contrasta mejor con azul
            int(max(H * 0.018, 12)),
            anchor_x="center",
            font_name="Arial"
        )

        # --- Labels alineados con filas reales ---
        y_diff = self.menu_y.get("difficulty", H * 0.62)
        y_tense = self.menu_y.get("tense", H * 0.42)
        y_theme = self.menu_y.get("theme", H * 0.23)

        label_size = int(max(H * 0.018, 12))
        label_offset = int(max(H * 0.06, 38))

        # Cambiamos a letras blancas y en negrita para que destaquen
        arcade.draw_text("DIFICULTAD", cx, y_diff + label_offset, arcade.color.WHITE, label_size, anchor_x="center", bold=True, font_name="Arial")
        arcade.draw_text("TIEMPO GRAMATICAL", cx, y_tense + label_offset, arcade.color.WHITE, label_size, anchor_x="center", bold=True, font_name="Arial")
        arcade.draw_text("TEMA", cx, y_theme + label_offset, arcade.color.WHITE, label_size, anchor_x="center", bold=True, font_name="Arial")

        # Botones de opciones
        for btn in self.menu_buttons:
            self._draw_button(btn)

        # Botón empezar
        self._draw_start_button()

        # Pie
        arcade.draw_text(
            "Disponible: Fácil/Normal • Presente • Comida / Separación de residuos",
            cx,
            H * 0.05,
            arcade.color.LIGHT_GRAY,
            int(max(H * 0.016, 11)),
            anchor_x="center",
            font_name="Arial"
        )
        
    def draw_gameplay(self):
        W, H = self.width, self.height
        lane_width = W / LANES

        # --- 1. FONDO Y CARRILES (Estilo Piano Tiles) ---
        arcade.draw_lrbt_rectangle_filled(0, W, 0, H, arcade.color.EERIE_BLACK)

        for i in range(LANES):
            x_left = i * lane_width
            x_right = (i + 1) * lane_width
            
            # Alternar entre dos grises muy oscuros para efecto "tecla"
            bg_color = (20, 20, 20) if i % 2 == 0 else (30, 30, 30)
            arcade.draw_lrbt_rectangle_filled(x_left, x_right, 0, H, bg_color)
            
            # Línea divisoria sutil
            arcade.draw_line(x_right, 0, x_right, H, (50, 50, 50), 1)

        # --- 2. LA HITBOX LUMINOSA ---
        bottom_y = HITBOX_Y - self.hitbox_height / 2
        top_y = HITBOX_Y + self.hitbox_height / 2
        
        # Rectángulo translúcido y línea brillante
        arcade.draw_lrbt_rectangle_filled(0, W, bottom_y, top_y, (255, 255, 255, 20))
        arcade.draw_line(0, top_y, W, top_y, arcade.color.CYAN, 3)

        # --- 3. DIBUJAR PALABRAS ---
        # Se dibujan antes que la interfaz para que pasen por "debajo" de los textos superiores
        for word in self.word_list:
            word.draw_text()

        # --- 4. INTERFAZ SUPERIOR (Textos y Datos) ---
        if self.current_sentence_idx < len(self.current_sentences):
            sentence_data = self.current_sentences[self.current_sentence_idx]
            arcade.draw_text(
                f"Español: {sentence_data['spanish']}",
                20, H - 40,
                arcade.color.WHITE, 18, font_name="Arial"
            )
            arcade.draw_text(
                f"Inglés: {self.constructed_sentence} ...",
                20, H - 70,
                arcade.color.YELLOW, 20, bold=True, font_name="Arial"
            )
        # Score (Alineado a la derecha)
        arcade.draw_text(
            f"Puntaje: {self.score}",
            W - 220, H - 40,
            arcade.color.YELLOW, 18, bold=True, font_name="Arial"
        )

        # Vidas
        arcade.draw_text(
            "Vidas: " + "❤" * self.lives,
            20, H - 105,
            arcade.color.PINK, 18, bold=True, font_name="Arial"
        )

        # --- 5. BOTÓN REGRESAR (Pausa) ---
        # Va al final absoluto para que siempre se vea por encima de todo.
        # Lo puse un poco más abajo (H-160 a H-120) para que no choque con los textos de arriba.
        self.back_btn_rect = (20, 130, H - 160, H - 120) 
        
        arcade.draw_lrbt_rectangle_filled(*self.back_btn_rect, (180, 50, 50, 220))
        arcade.draw_lrbt_rectangle_outline(*self.back_btn_rect, arcade.color.WHITE, 2)
        
        arcade.draw_text(
            "< VOLVER", 
            75, H - 140, # Coordenada Y en el centro matemático del botón
            arcade.color.WHITE, 
            14, 
            anchor_x="center", anchor_y="center", 
            bold=True, font_name="Arial"
        )
        
    def draw_pause_menu(self):
        W, H = self.width, self.height
        
        # Fondo oscuro semi-transparente para oscurecer la partida
        arcade.draw_lrbt_rectangle_filled(0, W, 0, H, (0, 0, 0, 180))

        # Títulos
        arcade.draw_text("PARTIDA PAUSADA", W/2, H/2 + 60, arcade.color.YELLOW, 30, 
                         anchor_x="center", font_name="Arial", bold=True)
        arcade.draw_text("¿Seguro que quieres salir?", W/2, H/2 + 20, arcade.color.WHITE, 16, 
                         anchor_x="center", font_name="Arial")

        # Áreas de los botones SI / NO
        self.btn_si_rect = (W/2 - 110, W/2 - 10, H/2 - 60, H/2 - 20)
        self.btn_no_rect = (W/2 + 10, W/2 + 110, H/2 - 60, H/2 - 20)

        # Dibujar botón "SÍ" (CORREGIDO con Arial)
        arcade.draw_lrbt_rectangle_filled(*self.btn_si_rect, arcade.color.CORAL)
        arcade.draw_text("SÍ", W/2 - 60, H/2 - 40, arcade.color.WHITE, 14, 
                         anchor_x="center", anchor_y="center", bold=True, font_name="Arial")

        # Dibujar botón "NO" (CORREGIDO con Arial)
        arcade.draw_lrbt_rectangle_filled(*self.btn_no_rect, arcade.color.PASTEL_GREEN)
        arcade.draw_text("NO", W/2 + 60, H/2 - 40, arcade.color.BLACK, 14, 
                         anchor_x="center", anchor_y="center", bold=True, font_name="Arial")

    def draw_gameover(self):
        W, H = self.width, self.height
        cx, cy = W / 2, H / 2

        arcade.draw_text(
            "FIN DEL JUEGO",
            cx,
            cy + 50,
            arcade.color.GREEN,
            30,
            anchor_x="center"
        )
        arcade.draw_text(
            f"Puntaje Final: {self.score}",
            cx,
            cy,
            arcade.color.WHITE,
            20,
            anchor_x="center"
        )
        arcade.draw_text(
            "Enter para Menú",
            cx,
            cy - 60,
            arcade.color.GRAY,
            14,
            anchor_x="center"
        )

        # Mensaje útil si se quedó sin data por filtro
        if self.current_state == STATE_GAMEOVER and not self.current_sentences:
            arcade.draw_text(
                "No hay oraciones para esa selección.",
                cx,
                cy - 95,
                arcade.color.ORANGE,
                14,
                anchor_x="center"
            )

    # -------------------------
    # UPDATE / INPUT
    # -------------------------
    def on_update(self, delta_time):
        # 1. Animaciones globales (ocurren incluso si el juego está en pausa)
        if self.flash_alpha > 0:
            self.flash_alpha -= 15 # Aumentado a 15 para un flash más rápido y dinámico

        # 2. EL CONGELADOR DE TIEMPO (La Pausa)
        # Si NO estamos en medio de la partida (ej. estamos en Pausa, Menú, o Game Over), 
        # cortamos la función aquí. Las palabras dejan de caer.
        if self.current_state != STATE_GAME:
            return

        # --- 3. LÓGICA DEL JUEGO ACTIVO (Solo corre si STATE_GAME es verdadero) ---
        
        # Actualiza las coordenadas de caída de las palabras
        self.word_list.update(delta_time)

        # Si la palabra correcta salió de pantalla por debajo (Y < 0) sin ser elegida -> miss
        wave_missed = False
        for word in self.word_list:
            if word.is_correct and word.center_y < 0:
                wave_missed = True

        # Aplicar el castigo si dejamos pasar la palabra
        if wave_missed:
            self.lives -= 1
            self.trigger_flash(is_success=False)
            
            if self.lives <= 0:
                self.current_state = STATE_GAMEOVER
                return
                
            self.advance_wave(word_chosen_text="[MISSED]")

    def on_key_press(self, key, modifiers):
        # Toggle fullscreen
        if key == arcade.key.F11:
            self.set_fullscreen(not self.fullscreen)
            return

        # START -> MENU
        if self.current_state == STATE_START:
            if key in (arcade.key.KEY_1, arcade.key.ENTER):
                self.current_state = STATE_MENU
            return

        if self.current_state == STATE_MENU:
            if key == arcade.key.ENTER:
                self.setup_game(self.selected_tense, self.selected_theme)

        elif self.current_state == STATE_GAMEOVER:
            if key == arcade.key.ENTER:
                self.current_state = STATE_MENU

        elif self.current_state == STATE_GAME:
            lane_pressed = 0
            if key == arcade.key.KEY_1:
                lane_pressed = 1
            elif key == arcade.key.KEY_2:
                lane_pressed = 2
            elif key == arcade.key.KEY_3:
                lane_pressed = 3
            elif key == arcade.key.KEY_4:
                lane_pressed = 4

            if lane_pressed != 0:
                self.check_collision(lane_pressed)

    def on_mouse_press(self, x, y, button, modifiers):
        # --- 1. BOTÓN "X" GLOBAL DE SALIDA ---
        # Funciona en CUALQUIER pantalla
        l = self.width - 50
        r = self.width - 10
        b = self.height - 50
        t = self.height - 10
        
        if l <= x <= r and b <= y <= t:
            arcade.exit() # Cierra el juego inmediatamente
            return

        # --- 2. LÓGICA DURANTE EL JUEGO (Botón de Pausa) ---
        if self.current_state == STATE_GAME:
            # Comprobamos si el jugador hace clic en el botón "< VOLVER"
            if hasattr(self, 'back_btn_rect') and self._point_in_rect(x, y, self.back_btn_rect):
                self.current_state = STATE_PAUSE
            return

        # --- 3. LÓGICA EN EL MENÚ DE PAUSA ---
        if self.current_state == STATE_PAUSE:
            # Comprobamos si hace clic en "SÍ" o "NO"
            if hasattr(self, 'btn_si_rect') and self._point_in_rect(x, y, self.btn_si_rect):
                self.current_state = STATE_MENU # Cancela la partida y vuelve al menú
            elif hasattr(self, 'btn_no_rect') and self._point_in_rect(x, y, self.btn_no_rect):
                self.current_state = STATE_GAME # Reanuda la partida donde se quedó
            return

        # --- 4. LÓGICA DEL MENÚ PRINCIPAL ---
        # Si no estamos en el menú, no evaluamos lo que sigue
        if self.current_state != STATE_MENU:
            return

        # Click en opciones de dificultad/tema
        for btn in self.menu_buttons:
            if self._point_in_rect(x, y, btn["rect"]):
                if btn["enabled"]:
                    self._set_selected_id(btn["group"], btn["id"])
                return

        # Click en el botón de ¡EMPEZAR!
        if self.start_button and self._point_in_rect(x, y, self.start_button["rect"]):
            self.setup_game(self.selected_tense, self.selected_theme)

    # -------------------------
    # COLLISION / GAME LOGIC
    # -------------------------
    def check_collision(self, lane):
        hit_something = False

        for word in self.word_list:
            if word.lane == lane:
                distance_y = abs(word.center_y - HITBOX_Y)

                # ✅ Hitbox real: ahora usa self.hitbox_height
                if distance_y <= (self.hitbox_height / 2):
                    hit_something = True

                    if word.is_correct:
                        self.score += 100
                        self.trigger_flash(is_success=True)
                        self.advance_wave(word_chosen_text=word.text)
                    else:
                        self.score -= 50
                        self.lives -= 1
                        self.trigger_flash(is_success=False)
                        if self.lives <= 0:
                            self.current_state = STATE_GAMEOVER
                            return
                        self.advance_wave(word_chosen_text=f"({word.text})")
                    break

        if not hit_something:
            self.score -= 10
            self.lives -= 1
            self.trigger_flash(is_success=False)
            if self.lives <= 0:
                self.current_state = STATE_GAMEOVER

    def advance_wave(self, word_chosen_text):
        self.constructed_sentence += " " + word_chosen_text
        sentence = self.current_sentences[self.current_sentence_idx]

        if self.current_wave_idx < len(sentence["waves"]) - 1:
            self.current_wave_idx += 1
            self.spawn_wave()
        else:
            self.current_sentence_idx += 1
            self.current_wave_idx = 0
            self.spawn_wave()

    def trigger_flash(self, is_success):
        self.flash_alpha = 150
        self.flash_color = arcade.color.NEON_GREEN if is_success else arcade.color.RED

    # -------------------------
    # MENU UI HELPERS
    # -------------------------
    def _init_menu_layout(self):
        self.menu_buttons = []
        self.menu_y = {}

        W, H = self.width, self.height
        cx = W / 2

        # Tamaños responsivos
        gap = max(int(W * 0.02), 14)
        h_small = max(int(H * 0.05), 34)
        h_big = max(int(H * 0.075), 52)

        w_diff = max(int(W * 0.14), 120)       # dificultad
        w_big = max(int(W * 0.20), 180)        # tense / theme

        # --- CORRECCIÓN 1: Ajuste de alturas para subir todo un poco ---
        y_diff = H * 0.65
        y_tense = H * 0.47
        y_theme = H * 0.29

        self.menu_y["difficulty"] = y_diff
        self.menu_y["tense"] = y_tense
        self.menu_y["theme"] = y_theme

        # --- CORRECCIÓN 2: Función interna para centrado perfecto ---
        def centrar_3_botones(group, items, y, w, h):
            # offsets: mueve el botón 0 a la izq, el 1 se queda en el centro, el 2 a la der
            offsets = [-(w + gap), 0, (w + gap)]
            for i, it in enumerate(items):
                btn_cx = cx + offsets[i]
                l = btn_cx - w / 2
                r = btn_cx + w / 2
                b = y - h / 2
                t = y + h / 2
                self.menu_buttons.append({
                    "group": group,
                    "id": it["id"],
                    "label": it["label"],
                    "enabled": it["enabled"],
                    "rect": (l, r, b, t),
                })

        # Dificultad
        diff_items = [
            {"id": "facil", "label": "Fácil", "enabled": True},
            {"id": "normal", "label": "Normal", "enabled": True},
            {"id": "dificil", "label": "Difícil", "enabled": False},
        ]
        centrar_3_botones("difficulty", diff_items, y_diff, w_diff, h_small)

        # Tiempo gramatical
        tense_items = [
            {"id": "presente_simple", "label": "Presente", "enabled": True},
            {"id": "pasado", "label": "Pasado", "enabled": False},
            {"id": "futuro", "label": "Futuro", "enabled": False},
        ]
        centrar_3_botones("tense", tense_items, y_tense, w_big, h_big)

        # Tema
        theme_items = [
            {"id": "comida", "label": "Comida", "enabled": True},
            {"id": "separacion_residuos", "label": "Separación de residuos", "enabled": True},
            {"id": "viajes", "label": "Viajes", "enabled": False},
        ]
        centrar_3_botones("theme", theme_items, y_theme, w_big, h_big)

        # --- CORRECCIÓN 3: Botón empezar anclado más arriba (14% de la altura) ---
        y_start = H * 0.14  
        w_start = max(int(W * 0.18), 220)
        h_start = max(int(H * 0.07), 55)

        l = cx - w_start / 2
        r = cx + w_start / 2
        b = y_start - h_start / 2
        t = y_start + h_start / 2
        self.start_button = {"rect": (l, r, b, t), "label": "¡EMPEZAR!"}

    def _add_row_buttons(self, group, items, y, w, h, gap, start_x):
        x = start_x
        for it in items:
            l = x
            r = x + w
            b = y - h / 2
            t = y + h / 2
            self.menu_buttons.append({
                "group": group,
                "id": it["id"],
                "label": it["label"],
                "enabled": it["enabled"],
                "rect": (l, r, b, t),
            })
            x += w + gap

    def _point_in_rect(self, x, y, rect):
        l, r, b, t = rect
        return l <= x <= r and b <= y <= t

    def _get_selected_id(self, group):
        if group == "difficulty":
            return self.selected_difficulty
        if group == "tense":
            return self.selected_tense
        if group == "theme":
            return self.selected_theme
        return None

    def _set_selected_id(self, group, value):
        if group == "difficulty":
            self.selected_difficulty = value
        elif group == "tense":
            self.selected_tense = value
        elif group == "theme":
            self.selected_theme = value

    def _draw_button(self, btn):
        l, r, b, t = btn["rect"]
        enabled = btn["enabled"]
        selected = (btn["id"] == self._get_selected_id(btn["group"]))

        if enabled:
            arcade.draw_lrbt_rectangle_filled(l, r, b, t, arcade.color.DARK_SLATE_GRAY)
        else:
            arcade.draw_lrbt_rectangle_filled(l, r, b, t, arcade.color.DIM_GRAY)

        border_color = arcade.color.CYAN if selected else arcade.color.LIGHT_GRAY
        arcade.draw_lrbt_rectangle_outline(l, r, b, t, border_color, 2)

        label = btn["label"] + ("" if enabled else " 🔒")
        arcade.draw_text(
            label,
            (l + r) / 2,
            (b + t) / 2,
            arcade.color.WHITE,
            14,
            anchor_x="center",
            anchor_y="center",
            font_name="Arial"   # <--- AGREGA ESTO
        )

    def _draw_start_button(self):
        l, r, b, t = self.start_button["rect"]
        arcade.draw_lrbt_rectangle_filled(l, r, b, t, arcade.color.GOLD)
        arcade.draw_lrbt_rectangle_outline(l, r, b, t, arcade.color.WHITE, 2)
        arcade.draw_text(
            self.start_button["label"],
            (l + r) / 2,
            (b + t) / 2,
            arcade.color.BLACK,
            16,
            anchor_x="center",
            anchor_y="center",
            bold=True
        )
