import arcade
from config import BASE_FALL_SPEED, LANES

class FallingWord(arcade.Sprite):
    def __init__(self, text, lane, is_correct):
        super().__init__()

        self.text = text
        self.is_correct = is_correct
        self.lane = lane

        window = arcade.get_window()
        W = window.width
        H = window.height

        lane_width = W / LANES

        self.center_x = (lane - 0.5) * lane_width
        self.center_y = H + 50

        self.change_y = -BASE_FALL_SPEED
        
        # 1. Creamos la variable para guardar el tamaño ideal
        self.font_size = 28
        
        # 2. Calculamos el tamaño UNA SOLA VEZ al instanciar la palabra
        self._calculate_optimal_font_size(lane_width)

    def _calculate_optimal_font_size(self, lane_width):
        """ Calcula qué tamaño de fuente usar sin salirse del carril """
        max_text_width = lane_width * 0.85
        
        while self.font_size > 14:
            # arcade.Text es pesado, por eso lo hacemos solo al nacer
            test_text = arcade.Text(
                self.text, 0, 0, 
                arcade.color.WHITE, 
                self.font_size, 
                bold=True
            )
            if test_text.content_width <= max_text_width:
                break # Encontramos el tamaño perfecto, rompemos el ciclo
            self.font_size -= 1

    def update(self, delta_time: float = 0):
        # Movimiento normalizado
        self.center_y += self.change_y * delta_time * 60

    def draw_text(self):
        window = arcade.get_window()
        lane_width = window.width / LANES
        cx = (self.lane - 0.5) * lane_width

        # --- NUEVO: ESTILO PIANO TILES ---
        # 1. Definir el ancho y alto del "Tile"
        tile_width = lane_width * 0.9  # Deja un pequeño margen lateral (5% de cada lado)
        tile_height = 80 # Un alto fijo que se vea como una tecla
        
        # Calculamos los bordes del Tile
        left = cx - (tile_width / 2)
        right = cx + (tile_width / 2)
        bottom = self.center_y - (tile_height / 2)
        top = self.center_y + (tile_height / 2)

        # 2. Dibujar la forma del Tile
        # Usamos un color base llamativo, ej. Azul brillante. 
        # (Más adelante puedes hacer que correctas e incorrectas sean de distinto color si quieres, o todas iguales para confundir)
        arcade.draw_lrbt_rectangle_filled(left, right, bottom, top, arcade.color.BLUE_SAPPHIRE)
        
        # Opcional: Un pequeño borde interno para darle volumen (estilo tecla)
        arcade.draw_lrbt_rectangle_outline(left, right, bottom, top, arcade.color.LIGHT_BLUE, 2)

        # 3. Dibujar el texto (encima del Tile)
        arcade.draw_text(
            self.text,
            cx,
            self.center_y,
            arcade.color.WHITE, # Letra blanca contrasta perfecto con el azul oscuro
            self.font_size,
            anchor_x="center",
            anchor_y="center",
            bold=True,
            font_name="Arial"
        )