import pygame
import random
import sys
import json
import os
import math
from enum import Enum

# Initialize Pygame
pygame.init()
pygame.mixer.init()

# Game constants
WINDOW_WIDTH = 900
WINDOW_HEIGHT = 700
GRID_SIZE = 20
GRID_WIDTH = (WINDOW_WIDTH - 200) // GRID_SIZE  # Leave space for UI
GRID_HEIGHT = (WINDOW_HEIGHT - 100) // GRID_SIZE

# Colors
BLACK = (0, 0, 0)
GREEN = (0, 255, 0)
RED = (255, 0, 0)
WHITE = (255, 255, 255)
DARK_GREEN = (0, 150, 0)
BLUE = (0, 0, 255)
YELLOW = (255, 255, 0)
PURPLE = (128, 0, 128)
ORANGE = (255, 165, 0)
GRAY = (128, 128, 128)
LIGHT_GRAY = (200, 200, 200)
DARK_GRAY = (64, 64, 64)

# Game modes
class GameMode(Enum):
    CLASSIC = "Classic"
    SPEED_BOOST = "Speed Boost"
    OBSTACLES = "Obstacles"
    PORTAL = "Portal"

# Difficulty levels
class Difficulty(Enum):
    EASY = {"name": "Easy", "speed": 6, "multiplier": 1}
    MEDIUM = {"name": "Medium", "speed": 10, "multiplier": 1.5}
    HARD = {"name": "Hard", "speed": 15, "multiplier": 2}
    INSANE = {"name": "Insane", "speed": 20, "multiplier": 3}

# Directions
UP = (0, -1)
DOWN = (0, 1)
LEFT = (-1, 0)
RIGHT = (1, 0)

class SoundManager:
    def __init__(self):
        self.sounds = {}
        self.load_sounds()
    
    def load_sounds(self):
        # Create simple sound effects using pygame's built-in capabilities
        try:
            # Create eat sound (short beep)
            eat_sound = pygame.mixer.Sound(buffer=self.create_beep(440, 0.1))
            self.sounds['eat'] = eat_sound
            
            # Create game over sound (lower pitch)
            game_over_sound = pygame.mixer.Sound(buffer=self.create_beep(220, 0.5))
            self.sounds['game_over'] = game_over_sound
            
            # Create level up sound (ascending notes)
            level_up_sound = pygame.mixer.Sound(buffer=self.create_chord([440, 554, 659], 0.3))
            self.sounds['level_up'] = level_up_sound
            
        except:
            # If sound creation fails, create dummy sounds
            self.sounds = {'eat': None, 'game_over': None, 'level_up': None}
    
    def create_beep(self, frequency, duration):
        sample_rate = 22050
        frames = int(duration * sample_rate)
        arr = []
        for i in range(frames):
            wave = 4096 * math.sin(frequency * 2 * math.pi * i / sample_rate)
            arr.append([int(wave), int(wave)])
        return pygame.array.array('h', arr)
    
    def create_chord(self, frequencies, duration):
        sample_rate = 22050
        frames = int(duration * sample_rate)
        arr = []
        for i in range(frames):
            wave = 0
            for freq in frequencies:
                wave += 1024 * math.sin(freq * 2 * math.pi * i / sample_rate)
            arr.append([int(wave), int(wave)])
        return pygame.array.array('h', arr)
    
    def play(self, sound_name):
        if sound_name in self.sounds and self.sounds[sound_name]:
            self.sounds[sound_name].play()

class Particle:
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        self.vx = random.uniform(-3, 3)
        self.vy = random.uniform(-3, 3)
        self.color = color
        self.life = 30
        self.max_life = 30
    
    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.life -= 1
        self.vy += 0.1  # Gravity
    
    def draw(self, screen):
        alpha = int(255 * (self.life / self.max_life))
        color = (*self.color, alpha)
        size = int(3 * (self.life / self.max_life))
        if size > 0:
            pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), size)

class Snake:
    def __init__(self):
        self.positions = [(GRID_WIDTH // 2, GRID_HEIGHT // 2)]
        self.direction = RIGHT
        self.grow = False
        self.speed_boost = False
        self.boost_timer = 0
    
    def move(self, obstacles=None, portals=None):
        head_x, head_y = self.positions[0]
        new_head = (head_x + self.direction[0], head_y + self.direction[1])
        
        # Handle portals
        if portals:
            for portal in portals:
                if new_head == portal['entrance']:
                    new_head = portal['exit']
                    break
                elif new_head == portal['exit']:
                    new_head = portal['entrance']
                    break
        
        # Check wall collision
        if (new_head[0] < 0 or new_head[0] >= GRID_WIDTH or 
            new_head[1] < 0 or new_head[1] >= GRID_HEIGHT):
            return False
        
        # Check obstacle collision
        if obstacles and new_head in obstacles:
            return False
        
        # Check self collision
        if new_head in self.positions:
            return False
        
        self.positions.insert(0, new_head)
        
        if not self.grow:
            self.positions.pop()
        else:
            self.grow = False
        
        # Handle speed boost
        if self.boost_timer > 0:
            self.boost_timer -= 1
            if self.boost_timer == 0:
                self.speed_boost = False
        
        return True
    
    def change_direction(self, new_direction):
        # Prevent moving in opposite direction
        if (self.direction[0] * -1, self.direction[1] * -1) != new_direction:
            self.direction = new_direction
    
    def grow_snake(self):
        self.grow = True
    
    def activate_speed_boost(self):
        self.speed_boost = True
        self.boost_timer = 100  # 10 seconds at 10 FPS
    
    def draw(self, screen):
        for i, position in enumerate(self.positions):
            x, y = position
            rect = pygame.Rect(x * GRID_SIZE, y * GRID_SIZE, GRID_SIZE, GRID_SIZE)
            
            if i == 0:  # Head
                # Draw head with eyes
                head_color = YELLOW if self.speed_boost else GREEN
                pygame.draw.rect(screen, head_color, rect)
                pygame.draw.rect(screen, BLACK, rect, 2)
                
                # Draw eyes
                eye_size = 3
                if self.direction == RIGHT:
                    eye1_pos = (x * GRID_SIZE + 12, y * GRID_SIZE + 6)
                    eye2_pos = (x * GRID_SIZE + 12, y * GRID_SIZE + 14)
                elif self.direction == LEFT:
                    eye1_pos = (x * GRID_SIZE + 8, y * GRID_SIZE + 6)
                    eye2_pos = (x * GRID_SIZE + 8, y * GRID_SIZE + 14)
                elif self.direction == UP:
                    eye1_pos = (x * GRID_SIZE + 6, y * GRID_SIZE + 8)
                    eye2_pos = (x * GRID_SIZE + 14, y * GRID_SIZE + 8)
                else:  # DOWN
                    eye1_pos = (x * GRID_SIZE + 6, y * GRID_SIZE + 12)
                    eye2_pos = (x * GRID_SIZE + 14, y * GRID_SIZE + 12)
                
                pygame.draw.circle(screen, BLACK, eye1_pos, eye_size)
                pygame.draw.circle(screen, BLACK, eye2_pos, eye_size)
            else:  # Body
                # Gradient effect for body
                body_color = [max(0, DARK_GREEN[j] - i * 5) for j in range(3)]
                pygame.draw.rect(screen, body_color, rect)
                pygame.draw.rect(screen, BLACK, rect, 1)

class Food:
    def __init__(self):
        self.position = self.generate_position()
        self.type = "normal"
        self.special_timer = 0
        self.animation_timer = 0
        self.spawn_particles = []
    
    def generate_position(self):
        return (random.randint(0, GRID_WIDTH - 1), random.randint(0, GRID_HEIGHT - 1))
    
    def respawn(self, snake_positions, obstacles=None):
        while True:
            self.position = self.generate_position()
            if (self.position not in snake_positions and 
                (not obstacles or self.position not in obstacles)):
                break
        
        # Chance for special food
        if random.random() < 0.2:  # 20% chance
            self.type = random.choice(["speed", "bonus", "mega"])
            self.special_timer = 300  # 30 seconds at 10 FPS
        else:
            self.type = "normal"
        
        # Create spawn particles
        self.spawn_particles = []
        for _ in range(10):
            x = self.position[0] * GRID_SIZE + GRID_SIZE // 2
            y = self.position[1] * GRID_SIZE + GRID_SIZE // 2
            self.spawn_particles.append(Particle(x, y, YELLOW))
    
    def update(self):
        if self.special_timer > 0:
            self.special_timer -= 1
            if self.special_timer == 0:
                self.type = "normal"
        
        self.animation_timer += 1
        
        # Update particles
        self.spawn_particles = [p for p in self.spawn_particles if p.life > 0]
        for particle in self.spawn_particles:
            particle.update()
    
    def get_color(self):
        if self.type == "speed":
            return BLUE
        elif self.type == "bonus":
            return YELLOW
        elif self.type == "mega":
            return PURPLE
        else:
            return RED
    
    def get_points(self):
        if self.type == "bonus":
            return 50
        elif self.type == "mega":
            return 100
        else:
            return 10
    
    def draw(self, screen):
        x, y = self.position
        rect = pygame.Rect(x * GRID_SIZE, y * GRID_SIZE, GRID_SIZE, GRID_SIZE)
        
        color = self.get_color()
        
        # Pulsing effect for special food
        if self.type != "normal":
            pulse = abs(math.sin(self.animation_timer * 0.2))
            size_offset = int(pulse * 3)
            inner_rect = pygame.Rect(x * GRID_SIZE + size_offset, 
                                   y * GRID_SIZE + size_offset,
                                   GRID_SIZE - size_offset * 2, 
                                   GRID_SIZE - size_offset * 2)
            pygame.draw.rect(screen, color, inner_rect)
        else:
            pygame.draw.rect(screen, color, rect)
        
        pygame.draw.rect(screen, BLACK, rect, 2)
        
        # Draw special food indicators
        if self.type == "speed":
            # Lightning bolt
            points = [(x * GRID_SIZE + 8, y * GRID_SIZE + 4),
                     (x * GRID_SIZE + 12, y * GRID_SIZE + 10),
                     (x * GRID_SIZE + 10, y * GRID_SIZE + 10),
                     (x * GRID_SIZE + 14, y * GRID_SIZE + 16)]
            pygame.draw.lines(screen, WHITE, False, points, 2)
        elif self.type == "bonus":
            # Star
            center_x = x * GRID_SIZE + GRID_SIZE // 2
            center_y = y * GRID_SIZE + GRID_SIZE // 2
            pygame.draw.circle(screen, WHITE, (center_x, center_y), 3)
        elif self.type == "mega":
            # Diamond
            points = [(x * GRID_SIZE + GRID_SIZE // 2, y * GRID_SIZE + 2),
                     (x * GRID_SIZE + GRID_SIZE - 2, y * GRID_SIZE + GRID_SIZE // 2),
                     (x * GRID_SIZE + GRID_SIZE // 2, y * GRID_SIZE + GRID_SIZE - 2),
                     (x * GRID_SIZE + 2, y * GRID_SIZE + GRID_SIZE // 2)]
            pygame.draw.polygon(screen, WHITE, points)
        
        # Draw spawn particles
        for particle in self.spawn_particles:
            particle.draw(screen)

class HighScoreManager:
    def __init__(self):
        self.high_scores_file = "snake_high_scores.json"
        self.high_scores = self.load_high_scores()
    
    def load_high_scores(self):
        try:
            if os.path.exists(self.high_scores_file):
                with open(self.high_scores_file, 'r') as f:
                    return json.load(f)
            else:
                return {mode.value: {diff.value["name"]: 0 for diff in Difficulty} for mode in GameMode}
        except:
            return {mode.value: {diff.value["name"]: 0 for diff in Difficulty} for mode in GameMode}
    
    def save_high_scores(self):
        try:
            with open(self.high_scores_file, 'w') as f:
                json.dump(self.high_scores, f, indent=2)
        except:
            pass
    
    def update_high_score(self, mode, difficulty, score):
        if score > self.high_scores[mode][difficulty]:
            self.high_scores[mode][difficulty] = score
            self.save_high_scores()
            return True
        return False
    
    def get_high_score(self, mode, difficulty):
        return self.high_scores[mode][difficulty]

class GameState:
    def __init__(self):
        self.current_state = "menu"  # menu, playing, game_over, high_scores
        self.selected_mode = GameMode.CLASSIC
        self.selected_difficulty = Difficulty.MEDIUM
        self.menu_selection = 0
        self.mode_selection = 0
        self.difficulty_selection = 1

class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("Enhanced Snake Game")
        self.clock = pygame.time.Clock()
        
        # Game objects
        self.snake = Snake()
        self.food = Food()
        self.sound_manager = SoundManager()
        self.high_score_manager = HighScoreManager()
        self.game_state = GameState()
        
        # Game variables
        self.score = 0
        self.level = 1
        self.obstacles = []
        self.portals = []
        self.particles = []
        
        # Fonts
        self.font_large = pygame.font.Font(None, 48)
        self.font_medium = pygame.font.Font(None, 36)
        self.font_small = pygame.font.Font(None, 24)
        
        # Initialize game mode specific elements
        self.setup_game_mode()
    
    def setup_game_mode(self):
        self.obstacles = []
        self.portals = []
        
        if self.game_state.selected_mode == GameMode.OBSTACLES:
            # Create random obstacles
            for _ in range(10):
                while True:
                    pos = (random.randint(2, GRID_WIDTH - 3), random.randint(2, GRID_HEIGHT - 3))
                    if pos not in self.snake.positions and pos != self.food.position:
                        self.obstacles.append(pos)
                        break
        
        elif self.game_state.selected_mode == GameMode.PORTAL:
            # Create portal pairs
            for _ in range(2):
                entrance = (random.randint(1, GRID_WIDTH - 2), random.randint(1, GRID_HEIGHT - 2))
                exit_pos = (random.randint(1, GRID_WIDTH - 2), random.randint(1, GRID_HEIGHT - 2))
                while exit_pos == entrance or exit_pos in [p['entrance'] for p in self.portals] or exit_pos in [p['exit'] for p in self.portals]:
                    exit_pos = (random.randint(1, GRID_WIDTH - 2), random.randint(1, GRID_HEIGHT - 2))
                
                self.portals.append({'entrance': entrance, 'exit': exit_pos})
    
    def handle_menu_events(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_UP:
                self.game_state.menu_selection = (self.game_state.menu_selection - 1) % 4
            elif event.key == pygame.K_DOWN:
                self.game_state.menu_selection = (self.game_state.menu_selection + 1) % 4
            elif event.key == pygame.K_RETURN:
                if self.game_state.menu_selection == 0:  # Start Game
                    self.start_new_game()
                elif self.game_state.menu_selection == 1:  # Game Mode
                    self.game_state.current_state = "mode_select"
                elif self.game_state.menu_selection == 2:  # High Scores
                    self.game_state.current_state = "high_scores"
                elif self.game_state.menu_selection == 3:  # Quit
                    return False
        return True
    
    def handle_mode_select_events(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_UP:
                self.game_state.mode_selection = (self.game_state.mode_selection - 1) % len(GameMode)
            elif event.key == pygame.K_DOWN:
                self.game_state.mode_selection = (self.game_state.mode_selection + 1) % len(GameMode)
            elif event.key == pygame.K_LEFT:
                self.game_state.difficulty_selection = (self.game_state.difficulty_selection - 1) % len(Difficulty)
            elif event.key == pygame.K_RIGHT:
                self.game_state.difficulty_selection = (self.game_state.difficulty_selection + 1) % len(Difficulty)
            elif event.key == pygame.K_RETURN:
                modes = list(GameMode)
                difficulties = list(Difficulty)
                self.game_state.selected_mode = modes[self.game_state.mode_selection]
                self.game_state.selected_difficulty = difficulties[self.game_state.difficulty_selection]
                self.game_state.current_state = "menu"
            elif event.key == pygame.K_ESCAPE:
                self.game_state.current_state = "menu"
        return True
    
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            
            if self.game_state.current_state == "menu":
                return self.handle_menu_events(event)
            elif self.game_state.current_state == "mode_select":
                return self.handle_mode_select_events(event)
            elif self.game_state.current_state == "high_scores":
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    self.game_state.current_state = "menu"
            elif self.game_state.current_state == "playing":
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_UP:
                        self.snake.change_direction(UP)
                    elif event.key == pygame.K_DOWN:
                        self.snake.change_direction(DOWN)
                    elif event.key == pygame.K_LEFT:
                        self.snake.change_direction(LEFT)
                    elif event.key == pygame.K_RIGHT:
                        self.snake.change_direction(RIGHT)
                    elif event.key == pygame.K_ESCAPE:
                        self.game_state.current_state = "menu"
            elif self.game_state.current_state == "game_over":
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_SPACE:
                        self.start_new_game()
                    elif event.key == pygame.K_ESCAPE:
                        self.game_state.current_state = "menu"
        return True
    
    def start_new_game(self):
        self.snake = Snake()
        self.food = Food()
        self.score = 0
        self.level = 1
        self.particles = []
        self.setup_game_mode()
        self.game_state.current_state = "playing"
    
    def update(self):
        if self.game_state.current_state != "playing":
            return
        
        # Update food
        self.food.update()
        
        # Update particles
        self.particles = [p for p in self.particles if p.life > 0]
        for particle in self.particles:
            particle.update()
        
        # Move snake
        if not self.snake.move(self.obstacles, self.portals):
            self.sound_manager.play('game_over')
            self.game_state.current_state = "game_over"
            
            # Check for high score
            mode_name = self.game_state.selected_mode.value
            difficulty_name = self.game_state.selected_difficulty.value["name"]
            if self.high_score_manager.update_high_score(mode_name, difficulty_name, self.score):
                self.sound_manager.play('level_up')
            return
        
        # Check food collision
        if self.snake.positions[0] == self.food.position:
            self.sound_manager.play('eat')
            
            # Handle different food types
            if self.food.type == "speed":
                self.snake.activate_speed_boost()
            
            points = self.food.get_points()
            multiplier = self.game_state.selected_difficulty.value["multiplier"]
            self.score += int(points * multiplier)
            
            self.snake.grow_snake()
            
            # Create eat particles
            x = self.food.position[0] * GRID_SIZE + GRID_SIZE // 2
            y = self.food.position[1] * GRID_SIZE + GRID_SIZE // 2
            for _ in range(15):
                self.particles.append(Particle(x, y, self.food.get_color()))
            
            self.food.respawn(self.snake.positions, self.obstacles)
            
            # Level up every 100 points
            new_level = (self.score // 100) + 1
            if new_level > self.level:
                self.level = new_level
                self.sound_manager.play('level_up')
    
    def draw_menu(self):
        self.screen.fill(BLACK)
        
        # Title
        title = self.font_large.render("ENHANCED SNAKE", True, GREEN)
        title_rect = title.get_rect(center=(WINDOW_WIDTH // 2, 100))
        self.screen.blit(title, title_rect)
        
        # Menu options
        menu_options = ["Start Game", "Game Mode & Difficulty", "High Scores", "Quit"]
        for i, option in enumerate(menu_options):
            color = YELLOW if i == self.game_state.menu_selection else WHITE
            text = self.font_medium.render(option, True, color)
            text_rect = text.get_rect(center=(WINDOW_WIDTH // 2, 250 + i * 60))
            self.screen.blit(text, text_rect)
        
        # Current settings
        mode_text = f"Mode: {self.game_state.selected_mode.value}"
        diff_text = f"Difficulty: {self.game_state.selected_difficulty.value['name']}"
        
        mode_surface = self.font_small.render(mode_text, True, GRAY)
        diff_surface = self.font_small.render(diff_text, True, GRAY)
        
        self.screen.blit(mode_surface, (50, WINDOW_HEIGHT - 60))
        self.screen.blit(diff_surface, (50, WINDOW_HEIGHT - 40))
    
    def draw_mode_select(self):
        self.screen.fill(BLACK)
        
        title = self.font_large.render("SELECT MODE & DIFFICULTY", True, GREEN)
        title_rect = title.get_rect(center=(WINDOW_WIDTH // 2, 100))
        self.screen.blit(title, title_rect)
        
        # Game modes
        modes = list(GameMode)
        for i, mode in enumerate(modes):
            color = YELLOW if i == self.game_state.mode_selection else WHITE
            text = self.font_medium.render(mode.value, True, color)
            text_rect = text.get_rect(center=(WINDOW_WIDTH // 2, 200 + i * 50))
            self.screen.blit(text, text_rect)
        
        # Difficulties
        difficulties = list(Difficulty)
        diff_y = 200 + len(modes) * 50 + 50
        
        diff_title = self.font_medium.render("Difficulty:", True, WHITE)
        diff_title_rect = diff_title.get_rect(center=(WINDOW_WIDTH // 2, diff_y))
        self.screen.blit(diff_title, diff_title_rect)
        
        for i, diff in enumerate(difficulties):
            color = YELLOW if i == self.game_state.difficulty_selection else WHITE
            text = self.font_small.render(f"{diff.value['name']} (Speed: {diff.value['speed']}, Multiplier: {diff.value['multiplier']}x)", True, color)
            text_rect = text.get_rect(center=(WINDOW_WIDTH // 2, diff_y + 40 + i * 30))
            self.screen.blit(text, text_rect)
        
        # Instructions
        instructions = ["Use Arrow Keys to Navigate", "Enter to Confirm", "Escape to Go Back"]
        for i, instruction in enumerate(instructions):
            text = self.font_small.render(instruction, True, GRAY)
            text_rect = text.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT - 80 + i * 20))
            self.screen.blit(text, text_rect)
    
    def draw_high_scores(self):
        self.screen.fill(BLACK)
        
        title = self.font_large.render("HIGH SCORES", True, GREEN)
        title_rect = title.get_rect(center=(WINDOW_WIDTH // 2, 50))
        self.screen.blit(title, title_rect)
        
        y_offset = 120
        for mode in GameMode:
            mode_text = self.font_medium.render(mode.value, True, YELLOW)
            self.screen.blit(mode_text, (50, y_offset))
            y_offset += 40
            
            for diff in Difficulty:
                score = self.high_score_manager.get_high_score(mode.value, diff.value["name"])
                score_text = f"  {diff.value['name']}: {score}"
                score_surface = self.font_small.render(score_text, True, WHITE)
                self.screen.blit(score_surface, (70, y_offset))
                y_offset += 25
            
            y_offset += 20
        
        # Instructions
        instruction = self.font_small.render("Press Escape to go back", True, GRAY)
        instruction_rect = instruction.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT - 30))
        self.screen.blit(instruction, instruction_rect)
    
    def draw_game(self):
        self.screen.fill(BLACK)
        
        # Draw game area border
        game_area = pygame.Rect(0, 0, GRID_WIDTH * GRID_SIZE, GRID_HEIGHT * GRID_SIZE)
        pygame.draw.rect(self.screen, DARK_GRAY, game_area, 2)
        
        # Draw obstacles
        for obstacle in self.obstacles:
            x, y = obstacle
            rect = pygame.Rect(x * GRID_SIZE, y * GRID_SIZE, GRID_SIZE, GRID_SIZE)
            pygame.draw.rect(self.screen, GRAY, rect)
            pygame.draw.rect(self.screen, WHITE, rect, 2)
        
        # Draw portals
        for i, portal in enumerate(self.portals):
            colors = [(BLUE, LIGHT_GRAY), (PURPLE, LIGHT_GRAY)]
            
            # Entrance
            x, y = portal['entrance']
            rect = pygame.Rect(x * GRID_SIZE, y * GRID_SIZE, GRID_SIZE, GRID_SIZE)
            pygame.draw.rect(self.screen, colors[i][0], rect)
            pygame.draw.rect(self.screen, colors[i][1], rect, 3)
            
            # Exit
            x, y = portal['exit']
            rect = pygame.Rect(x * GRID_SIZE, y * GRID_SIZE, GRID_SIZE, GRID_SIZE)
            pygame.draw.rect(self.screen, colors[i][0], rect)
            pygame.draw.rect(self.screen, colors[i][1], rect, 3)
        
        # Draw game objects
        self.snake.draw(self.screen)
        self.food.draw(self.screen)
        
        # Draw particles
        for particle in self.particles:
            particle.draw(self.screen)
        
        # Draw UI
        self.draw_ui()
    
    def draw_ui(self):
        # Score
        score_text = self.font_medium.render(f"Score: {self.score}", True, WHITE)
        self.screen.blit(score_text, (GRID_WIDTH * GRID_SIZE + 10, 20))
        
        # Level
        level_text = self.font_medium.render(f"Level: {self.level}", True, WHITE)
        self.screen.blit(level_text, (GRID_WIDTH * GRID_SIZE + 10, 60))
        
        # High Score
        mode_name = self.game_state.selected_mode.value
        difficulty_name = self.game_state.selected_difficulty.value["name"]
        high_score = self.high_score_manager.get_high_score(mode_name, difficulty_name)
        high_score_text = self.font_small.render(f"High Score: {high_score}", True, GRAY)
        self.screen.blit(high_score_text, (GRID_WIDTH * GRID_SIZE + 10, 100))
        
        # Mode and Difficulty
        mode_text = self.font_small.render(f"Mode: {mode_name}", True, GRAY)
        diff_text = self.font_small.render(f"Difficulty: {difficulty_name}", True, GRAY)
        self.screen.blit(mode_text, (GRID_WIDTH * GRID_SIZE + 10, 140))
        self.screen.blit(diff_text, (GRID_WIDTH * GRID_SIZE + 10, 160))
        
        # Speed boost indicator
        if self.snake.speed_boost:
            boost_text = self.font_small.render("SPEED BOOST!", True, YELLOW)
            self.screen.blit(boost_text, (GRID_WIDTH * GRID_SIZE + 10, 200))
        
        # Food timer for special food
        if self.food.type != "normal" and self.food.special_timer > 0:
            timer_text = self.font_small.render(f"Special Food: {self.food.special_timer // 10}s", True, self.food.get_color())
            self.screen.blit(timer_text, (GRID_WIDTH * GRID_SIZE + 10, 240))
        
        # Controls
        controls = [
            "Controls:",
            "Arrow Keys - Move",
            "ESC - Menu"
        ]
        
        for i, control in enumerate(controls):
            color = WHITE if i == 0 else GRAY
            control_text = self.font_small.render(control, True, color)
            self.screen.blit(control_text, (GRID_WIDTH * GRID_SIZE + 10, 300 + i * 20))
    
    def draw_game_over(self):
        self.screen.fill(BLACK)
        
        # Game Over text
        game_over_text = self.font_large.render("GAME OVER", True, RED)
        game_over_rect = game_over_text.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 - 100))
        self.screen.blit(game_over_text, game_over_rect)
        
        # Final score
        score_text = self.font_medium.render(f"Final Score: {self.score}", True, WHITE)
        score_rect = score_text.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 - 50))
        self.screen.blit(score_text, score_rect)
        
        # Level reached
        level_text = self.font_medium.render(f"Level Reached: {self.level}", True, WHITE)
        level_rect = level_text.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 - 10))
        self.screen.blit(level_text, level_rect)
        
        # High score check
        mode_name = self.game_state.selected_mode.value
        difficulty_name = self.game_state.selected_difficulty.value["name"]
        high_score = self.high_score_manager.get_high_score(mode_name, difficulty_name)
        
        if self.score == high_score and self.score > 0:
            new_high_text = self.font_medium.render("NEW HIGH SCORE!", True, YELLOW)
            new_high_rect = new_high_text.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 + 30))
            self.screen.blit(new_high_text, new_high_rect)
        
        # Instructions
        restart_text = self.font_small.render("Press SPACE to play again", True, GRAY)
        menu_text = self.font_small.render("Press ESC for main menu", True, GRAY)
        
        restart_rect = restart_text.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 + 80))
        menu_rect = menu_text.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 + 100))
        
        self.screen.blit(restart_text, restart_rect)
        self.screen.blit(menu_text, menu_rect)
    
    def draw(self):
        if self.game_state.current_state == "menu":
            self.draw_menu()
        elif self.game_state.current_state == "mode_select":
            self.draw_mode_select()
        elif self.game_state.current_state == "high_scores":
            self.draw_high_scores()
        elif self.game_state.current_state == "playing":
            self.draw_game()
        elif self.game_state.current_state == "game_over":
            self.draw_game_over()
        
        pygame.display.flip()
    
    def get_game_speed(self):
        base_speed = self.game_state.selected_difficulty.value["speed"]
        if self.snake.speed_boost:
            return base_speed * 2
        return base_speed
    
    def run(self):
        running = True
        while running:
            running = self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(self.get_game_speed())
        
        pygame.quit()
        sys.exit()

if __name__ == "__main__":
    game = Game()
    game.run()
