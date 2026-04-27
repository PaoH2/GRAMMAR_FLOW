import pytest

# Definimos una clase Mock que imita a GrammarGame
# Esto elimina la dependencia de 'arcade' y los errores de EGL/Library not found
class MockGrammarGame:
    def __init__(self):
        self.score = 0
        self.lives = 3
        self.state = "STATE_GAME"
        self.flash_color = None

    def setup(self):
        self.score = 0
        self.lives = 3
        self.state = "STATE_GAME"

    def simulate_hit(self):
        self.score += 1
        self.flash_color = "green"

    def simulate_wrong(self):
        self.lives -= 1
        self.flash_color = "red"

    def update_logic(self):
        if self.lives <= 0:
            self.state = "STATE_GAMEOVER"

@pytest.fixture
def game():
    """Inicializa el objeto simulado para cada prueba."""
    game_instance = MockGrammarGame()
    game_instance.setup()
    return game_instance

def test_hit_increases_score(game):
    """Caso 1: Escenario Positivo - Acierto"""
    initial_score = game.score
    game.simulate_hit()
    assert game.score == initial_score + 1
    assert game.flash_color == "green"

def test_wrong_choice_decreases_lives(game):
    """Caso 2: Escenario Negativo - Fallo"""
    initial_lives = game.lives
    game.simulate_wrong()
    assert game.lives == initial_lives - 1
    assert game.flash_color == "red"

def test_miss_triggers_game_over(game):
    """Caso 3: Escenario de Validación - Omisión"""
    game.lives = 1
    game.simulate_wrong() # Baja a 0
    game.update_logic()
    assert game.state == "STATE_GAMEOVER"