import arcade
import random
import math
import os
import time
from datetime import datetime

# Константы
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
SCREEN_TITLE = "Lonerism"
LEVEL_SIZES = {"маленькая": (1200, 900), "большая": (2400, 1800)}
MOVEMENT_SPEED = 5
SQUARE_SIZE = 50
TARGET_ENEMIES = 25
COLLISION_PENALTY = 5

class Particle:
    def __init__(self, x, y, color):
        self.x, self.y = x, y
        self.color = color
        self.size = random.randint(3, 8)
        self.lifetime = random.randint(20, 40)
        self.alpha = 255
        self.dx = random.uniform(-3, 3)
        self.dy = random.uniform(-3, 3)
        self.gravity = 0.1

    def update(self):
        self.x += self.dx
        self.y += self.dy
        self.dy -= self.gravity
        self.lifetime -= 1
        self.alpha = max(0, int(255 * (self.lifetime / 40)))

    def is_alive(self):
        return self.lifetime > 0 and self.alpha > 0

    def draw(self, camera_x, camera_y):
        if not self.is_alive():
            return
        screen_x = self.x - camera_x + SCREEN_WIDTH / 2
        screen_y = self.y - camera_y + SCREEN_HEIGHT / 2
        color_with_alpha = (*self.color, self.alpha)
        arcade.draw_circle_filled(screen_x, screen_y, self.size, color_with_alpha)

class Enemy:
    def __init__(self, x, y, color, size=30, textures=None):
        self.x, self.y = x, y
        self.color = color
        self.size = size
        self.textures = textures
        self.current_frame = 0
        self.animation_timer = 0
        self.animation_speed = 0.1
        self.frame_count = len(textures) if textures else 0
        
        self.dx = random.uniform(2, 4) * random.choice([-1, 1])
        self.dy = random.uniform(2, 4) * random.choice([-1, 1])
        self.collided = False

    def update(self):
        self.x += self.dx
        self.y += self.dy
        
        if self.textures:
            self.animation_timer += self.animation_speed
            if self.animation_timer >= 1.0:
                self.animation_timer = 0
                self.current_frame = (self.current_frame + 1) % self.frame_count
        
        if self.x <= self.size // 2 or self.x >= ARENA_WIDTH - self.size // 2:
            self.dx *= -1
        if self.y <= self.size // 2 or self.y >= ARENA_HEIGHT - self.size // 2:
            self.dy *= -1

    def draw(self, camera_x, camera_y):
        screen_x = self.x - camera_x + SCREEN_WIDTH / 2
        screen_y = self.y - camera_y + SCREEN_HEIGHT / 2
        
        if (screen_x < -self.size or screen_x > SCREEN_WIDTH + self.size or
            screen_y < -self.size or screen_y > SCREEN_HEIGHT + self.size):
            return
        
        if self.textures and self.current_frame < len(self.textures):
            current_texture = self.textures[self.current_frame]
            left = screen_x - self.size
            right = screen_x + self.size
            bottom = screen_y - self.size
            top = screen_y + self.size
            arcade.draw_texture_rect(current_texture, 
                                   arcade.LRBT(left, right, bottom, top))
        else:
            arcade.draw_circle_filled(screen_x, screen_y, self.size, self.color)
            arcade.draw_circle_outline(screen_x, screen_y, self.size, (255, 255, 255, 100), 2)

    def get_rect(self):
        return {
            'left': self.x - self.size // 2,
            'right': self.x + self.size // 2,
            'bottom': self.y - self.size // 2,
            'top': self.y + self.size // 2
        }

class Mace:
    def __init__(self):
        self.attack_active = False
        self.attack_duration = 0
        self.attack_max_duration = 15
        self.current_angle = 0

    def get_direction_from_keys(self, up, down, left, right):
        dx = dy = 0
        if up: dy = 1
        if down: dy = -1
        if right: dx = 1
        if left: dx = -1
        if dx == 0 and dy == 0:
            return self.current_angle
        return math.degrees(math.atan2(dy, dx))

    def start_attack(self, angle):
        self.attack_active = True
        self.attack_duration = self.attack_max_duration
        self.current_angle = angle

    def update(self):
        if self.attack_active:
            self.attack_duration -= 1
            if self.attack_duration <= 0:
                self.attack_active = False

    def get_attack_hitbox(self, player_x, player_y):
        if not self.attack_active:
            return None
        angle_rad = math.radians(self.current_angle)
        head_radius = 25
        handle_length = 50
        center_x = player_x + math.cos(angle_rad) * (handle_length + head_radius)
        center_y = player_y + math.sin(angle_rad) * (handle_length + head_radius)
        return {
            'left': center_x - head_radius,
            'right': center_x + head_radius,
            'bottom': center_y - head_radius,
            'top': center_y + head_radius
        }

    def draw(self, player_x, player_y, camera_x, camera_y):
        if not self.attack_active:
            return
        screen_x = player_x - camera_x + SCREEN_WIDTH / 2
        screen_y = player_y - camera_y + SCREEN_HEIGHT / 2
        angle_rad = math.radians(self.current_angle)
        head_radius = 25
        handle_length = 50
        handle_end_x = screen_x + math.cos(angle_rad) * handle_length
        handle_end_y = screen_y + math.sin(angle_rad) * handle_length
        arcade.draw_line(screen_x, screen_y, handle_end_x, handle_end_y, (100, 70, 40), 10)
        arcade.draw_circle_filled(handle_end_x, handle_end_y, head_radius, (160, 120, 80))

class Camera:
    def __init__(self, arena_width, arena_height):
        self.x = arena_width // 2
        self.y = arena_height // 2
        self.arena_width = arena_width
        self.arena_height = arena_height

    def update(self, target_x, target_y):
        self.x += (target_x - self.x) * 0.1
        self.y += (target_y - self.y) * 0.1
        self.x = max(SCREEN_WIDTH / 2, min(self.arena_width - SCREEN_WIDTH / 2, self.x))
        self.y = max(SCREEN_HEIGHT / 2, min(self.arena_height - SCREEN_HEIGHT / 2, self.y))

class PhysicsEngine:
    def __init__(self):
        self.gravity_enabled = False
        self.velocity_y = 0
        self.gravity = 0.5
        self.ground_level = SQUARE_SIZE // 2
        
    def enable_gravity(self):
        self.gravity_enabled = True
        self.velocity_y = 0
        
    def disable_gravity(self):
        self.gravity_enabled = False
        self.velocity_y = 0
        
    def update(self, player_y, arena_height):
        if not self.gravity_enabled:
            return player_y
            
        self.velocity_y -= self.gravity
        new_y = player_y + self.velocity_y
        
        if new_y <= self.ground_level:
            new_y = self.ground_level
            self.velocity_y = 0
            self.velocity_y = abs(self.velocity_y) * 0.3
            
        if new_y >= arena_height - SQUARE_SIZE // 2:
            new_y = arena_height - SQUARE_SIZE // 2
            self.velocity_y = 0
            
        return new_y

class MyGame(arcade.Window):
    def __init__(self):
        super().__init__(SCREEN_WIDTH, SCREEN_HEIGHT, SCREEN_TITLE)
        self.game_state = "menu"
        self.selected_level = None
        global ARENA_WIDTH, ARENA_HEIGHT
        ARENA_WIDTH, ARENA_HEIGHT = LEVEL_SIZES["большая"]
        self.background_texture = None
        self.try_load_background("otagbg.jpg")
        
        self.kill_sound = None
        self.try_load_sound("pop.mp3")
        
        self.enemy_textures = []
        self.load_enemy_textures(["enemy1.png", "enemy2.png", "enemy3.png"])
        
        self.physics_engine = PhysicsEngine()
        
        self.initialize_game_variables()
        self.menu_selection = 0

    def try_load_background(self, filename):
        possible_paths = [
            filename,
            os.path.join(os.path.expanduser("~"), "Desktop", filename),
            os.path.join(os.path.expanduser("~"), "Documents", filename),
            os.path.join(os.path.dirname(os.path.abspath(__file__)), filename),
        ]
        for path in possible_paths:
            if os.path.exists(path):
                try:
                    self.background_texture = arcade.load_texture(path)
                    return
                except:
                    pass

    def try_load_sound(self, filename):
        possible_paths = [
            filename,
            os.path.join(os.path.expanduser("~"), "Desktop", filename),
            os.path.join(os.path.expanduser("~"), "Documents", filename),
            os.path.join(os.path.dirname(os.path.abspath(__file__)), filename),
        ]
        for path in possible_paths:
            if os.path.exists(path):
                try:
                    self.kill_sound = arcade.load_sound(path)
                    return
                except:
                    pass

    def load_enemy_textures(self, filenames):
        for filename in filenames:
            possible_paths = [
                filename,
                os.path.join(os.path.expanduser("~"), "Desktop", filename),
                os.path.join(os.path.expanduser("~"), "Documents", filename),
                os.path.join(os.path.dirname(os.path.abspath(__file__)), filename),
            ]
            
            for path in possible_paths:
                if os.path.exists(path):
                    try:
                        texture = arcade.load_texture(path)
                        self.enemy_textures.append(texture)
                        break
                    except:
                        pass

    def initialize_game_variables(self):
        self.camera = None
        self.square_x = self.square_y = 0
        self.left_pressed = self.right_pressed = self.up_pressed = self.down_pressed = False
        self.mace = None
        self.score = self.total_enemies_killed = 0
        self.particles = []
        self.enemies = []
        self.attack_cooldown = 0
        self.start_time = None
        self.elapsed_time = 0
        self.penalty_time = 0
        self.physics_engine.disable_gravity()

    def start_game(self, level_name):
        global ARENA_WIDTH, ARENA_HEIGHT
        ARENA_WIDTH, ARENA_HEIGHT = LEVEL_SIZES[level_name]
        self.selected_level = level_name
        self.game_state = "game"
        self.initialize_game_variables()
        self.camera = Camera(ARENA_WIDTH, ARENA_HEIGHT)
        self.square_x, self.square_y = ARENA_WIDTH // 2, ARENA_HEIGHT // 2
        self.mace = Mace()
        self.start_time = time.time()
        self.spawn_enemies(8)

    def spawn_enemies(self, count):
        colors = [
            (100, 149, 237), (60, 179, 113), (238, 130, 238), (255, 99, 71),
            (255, 165, 0), (255, 215, 0), (70, 130, 180), (186, 85, 211)
        ]
        for _ in range(count):
            while True:
                x = random.randint(50, ARENA_WIDTH - 50)
                y = random.randint(50, ARENA_HEIGHT - 50)
                if math.sqrt((x - self.square_x)**2 + (y - self.square_y)**2) > 300:
                    break
            
            if self.enemy_textures:
                enemy = Enemy(x, y, random.choice(colors), 
                            random.randint(25, 45), 
                            self.enemy_textures.copy())
            else:
                enemy = Enemy(x, y, random.choice(colors), random.randint(25, 45))
            
            self.enemies.append(enemy)

    def check_collision(self, rect1, rect2):
        return (rect1['left'] < rect2['right'] and
                rect1['right'] > rect2['left'] and
                rect1['bottom'] < rect2['top'] and
                rect1['top'] > rect2['bottom'])

    def create_particles(self, x, y, color, count=12):
        for _ in range(count):
            self.particles.append(Particle(x, y, color))

    def save_game_stats(self):
        try:
            with open("game_stats.txt", "a", encoding="utf-8") as file:
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                file.write(f"[{timestamp}] Уровень: {self.selected_level}, "
                          f"Время: {self.elapsed_time:.1f} сек, "
                          f"Убито врагов: {self.total_enemies_killed}\n")
        except:
            pass

    def draw_menu(self):
        arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT, (30, 30, 50))
        
        arcade.draw_text("LONERISM", SCREEN_WIDTH//2, SCREEN_HEIGHT*0.85,
                        arcade.color.GOLD, 48, anchor_x="center", bold=True)
        arcade.draw_text("Выберите размер арены:", SCREEN_WIDTH//2, SCREEN_HEIGHT*0.70,
                        arcade.color.WHITE, 28, anchor_x="center")
        
        levels = ["маленькая", "большая"]
        level_descriptions = ["1200x900 - Легко", "2400x1800 - Сложно"]
        
        base_y = SCREEN_HEIGHT * 0.55
        
        for i, (level, desc) in enumerate(zip(levels, level_descriptions)):
            y_pos = base_y - i * 95
            color = arcade.color.WHITE if i == self.menu_selection else arcade.color.LIGHT_GRAY
            
            if i == self.menu_selection:
                left = SCREEN_WIDTH // 2 - 225
                right = SCREEN_WIDTH // 2 + 225
                bottom = y_pos - 30
                top = y_pos + 60
                
                arcade.draw_lrbt_rectangle_filled(left, right, bottom, top, (50, 100, 200, 150))
                arcade.draw_lrbt_rectangle_outline(left, right, bottom, top, arcade.color.WHITE, 2)
            
            arcade.draw_text(level.upper(), SCREEN_WIDTH//2, y_pos + 20,
                        color, 32, anchor_x="center", bold=True)
            
            arcade.draw_text(desc, SCREEN_WIDTH//2, y_pos - 15,
                        (200, 200, 200), 16, anchor_x="center")
        
        arcade.draw_text("↑↓ - выбор | ENTER - начать | ESC - выход",
                        SCREEN_WIDTH//2, 110,
                        arcade.color.LIGHT_GRAY, 14, anchor_x="center")
        
        goal_text = f"Цель: {TARGET_ENEMIES} врагов | Штраф: +{COLLISION_PENALTY} сек"
        arcade.draw_text(goal_text, SCREEN_WIDTH//2, 60,
                        arcade.color.LIGHT_CORAL, 16, anchor_x="center")

    def draw_end_screen(self):
        arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT, (0, 0, 0, 200))
        arcade.draw_text("ПОБЕДА!", SCREEN_WIDTH//2, SCREEN_HEIGHT*0.7,
                         arcade.color.GOLD, 64, anchor_x="center", bold=True)
        arcade.draw_text(f"Уровень: {self.selected_level}", SCREEN_WIDTH//2, SCREEN_HEIGHT*0.55,
                         arcade.color.WHITE, 32, anchor_x="center")
        arcade.draw_text(f"Время: {self.elapsed_time:.1f} секунд", SCREEN_WIDTH//2, SCREEN_HEIGHT*0.45,
                         arcade.color.LIGHT_BLUE, 36, anchor_x="center")
        arcade.draw_text(f"Убито врагов: {self.total_enemies_killed}", SCREEN_WIDTH//2, SCREEN_HEIGHT*0.35,
                         arcade.color.LIGHT_GREEN, 28, anchor_x="center")
        arcade.draw_text("R - заново | ESC - меню", SCREEN_WIDTH//2, SCREEN_HEIGHT*0.2,
                         arcade.color.LIGHT_GRAY, 24, anchor_x="center")

    def on_draw(self):
        self.clear()
        
        if self.game_state == "menu":
            self.draw_menu()
        
        elif self.game_state == "game":
            camera_x = self.camera.x if self.camera else 0
            camera_y = self.camera.y if self.camera else 0

            if self.background_texture:
                bg_center_x = ARENA_WIDTH / 2 - camera_x + SCREEN_WIDTH / 2
                bg_center_y = ARENA_HEIGHT / 2 - camera_y + SCREEN_HEIGHT / 2
                arcade.draw_texture_rect(self.background_texture, 
                                       arcade.LRBT(bg_center_x - ARENA_WIDTH/2, 
                                                 bg_center_x + ARENA_WIDTH/2,
                                                 bg_center_y - ARENA_HEIGHT/2,
                                                 bg_center_y + ARENA_HEIGHT/2))
            else:
                arena_left = -camera_x + SCREEN_WIDTH / 2
                arena_bottom = -camera_y + SCREEN_HEIGHT / 2
                arcade.draw_lrbt_rectangle_filled(arena_left, arena_left + ARENA_WIDTH,
                                                arena_bottom, arena_bottom + ARENA_HEIGHT,
                                                (50, 50, 70))

            for enemy in self.enemies:
                enemy.draw(camera_x, camera_y)

            screen_x = self.square_x - camera_x + SCREEN_WIDTH / 2
            screen_y = self.square_y - camera_y + SCREEN_HEIGHT / 2
            left = screen_x - SQUARE_SIZE / 2
            right = screen_x + SQUARE_SIZE / 2
            bottom = screen_y - SQUARE_SIZE / 2
            top = screen_y + SQUARE_SIZE / 2
            arcade.draw_lrbt_rectangle_filled(left, right, bottom, top, (70, 130, 180))
            arcade.draw_lrbt_rectangle_outline(left, right, bottom, top, (40, 80, 120), 3)

            if self.mace:
                self.mace.draw(self.square_x, self.square_y, camera_x, camera_y)

            for particle in self.particles:
                particle.draw(camera_x, camera_y)

            arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, SCREEN_HEIGHT - 80, SCREEN_HEIGHT,
                                            (0, 0, 0, 180))
            
            arcade.draw_text(f"Время: {self.elapsed_time:.1f} сек", 20, SCREEN_HEIGHT - 40,
                           arcade.color.WHITE, 24)
            arcade.draw_text(f"Враги: {self.total_enemies_killed}/{TARGET_ENEMIES}", 
                           SCREEN_WIDTH - 220, SCREEN_HEIGHT - 40, arcade.color.WHITE, 22)
            arcade.draw_text(f"Уровень: {self.selected_level}", 
                           SCREEN_WIDTH - 220, SCREEN_HEIGHT - 70, arcade.color.WHITE, 18)
        
        elif self.game_state == "end":
            camera_x = self.camera.x if self.camera else 0
            camera_y = self.camera.y if self.camera else 0

            if self.background_texture:
                bg_center_x = ARENA_WIDTH / 2 - camera_x + SCREEN_WIDTH / 2
                bg_center_y = ARENA_HEIGHT / 2 - camera_y + SCREEN_HEIGHT / 2
                arcade.draw_texture_rect(self.background_texture, 
                                       arcade.LRBT(bg_center_x - ARENA_WIDTH/2, 
                                                 bg_center_x + ARENA_WIDTH/2,
                                                 bg_center_y - ARENA_HEIGHT/2,
                                                 bg_center_y + ARENA_HEIGHT/2))
            else:
                arena_left = -camera_x + SCREEN_WIDTH / 2
                arena_bottom = -camera_y + SCREEN_HEIGHT / 2
                arcade.draw_lrbt_rectangle_filled(arena_left, arena_left + ARENA_WIDTH,
                                                arena_bottom, arena_bottom + ARENA_HEIGHT,
                                                (50, 50, 70))

            screen_x = self.square_x - camera_x + SCREEN_WIDTH / 2
            screen_y = self.square_y - camera_y + SCREEN_HEIGHT / 2
            left = screen_x - SQUARE_SIZE / 2
            right = screen_x + SQUARE_SIZE / 2
            bottom = screen_y - SQUARE_SIZE / 2
            top = screen_y + SQUARE_SIZE / 2
            arcade.draw_lrbt_rectangle_filled(left, right, bottom, top, (70, 130, 180))
            arcade.draw_lrbt_rectangle_outline(left, right, bottom, top, (40, 80, 120), 3)

            for particle in self.particles:
                particle.draw(camera_x, camera_y)
            
            self.draw_end_screen()

    def on_update(self, delta_time):
        if self.game_state == "game":
            if self.start_time:
                self.elapsed_time = time.time() - self.start_time + self.penalty_time

            if self.up_pressed: self.square_y += MOVEMENT_SPEED
            if self.down_pressed: self.square_y -= MOVEMENT_SPEED
            if self.left_pressed: self.square_x -= MOVEMENT_SPEED
            if self.right_pressed: self.square_x += MOVEMENT_SPEED
            
            half = SQUARE_SIZE // 2
            self.square_x = max(half, min(ARENA_WIDTH - half, self.square_x))
            self.square_y = max(half, min(ARENA_HEIGHT - half, self.square_y))

            if self.camera:
                self.camera.update(self.square_x, self.square_y)

            player_rect = {
                'left': self.square_x - SQUARE_SIZE//2,
                'right': self.square_x + SQUARE_SIZE//2,
                'bottom': self.square_y - SQUARE_SIZE//2,
                'top': self.square_y + SQUARE_SIZE//2
            }
            
            enemies_to_remove = []
            for enemy in self.enemies:
                enemy.update()
                
                if not enemy.collided and self.check_collision(player_rect, enemy.get_rect()):
                    enemy.collided = True
                    self.penalty_time += COLLISION_PENALTY
                    self.create_particles(enemy.x, enemy.y, (255, 100, 100), 8)
                    enemies_to_remove.append(enemy)
            
            for enemy in enemies_to_remove:
                if enemy in self.enemies:
                    self.enemies.remove(enemy)

            self.mace.update()
            if self.attack_cooldown > 0:
                self.attack_cooldown -= 1
            
            if self.mace.attack_active:
                attack_hitbox = self.mace.get_attack_hitbox(self.square_x, self.square_y)
                if attack_hitbox:
                    killed = []
                    for enemy in self.enemies:
                        if self.check_collision(attack_hitbox, enemy.get_rect()):
                            killed.append(enemy)
                    
                    for enemy in killed:
                        if enemy in self.enemies:
                            self.enemies.remove(enemy)
                            self.create_particles(enemy.x, enemy.y, enemy.color, 15)
                            self.total_enemies_killed += 1
                            
                            if self.kill_sound:
                                arcade.play_sound(self.kill_sound)
                    
                    if len(self.enemies) < 6 and self.total_enemies_killed < TARGET_ENEMIES:
                        self.spawn_enemies(2)

            for particle in self.particles:
                particle.update()
            self.particles = [p for p in self.particles if p.is_alive()]

            if self.total_enemies_killed >= TARGET_ENEMIES:
                self.game_state = "end"
                self.save_game_stats()
                self.physics_engine.enable_gravity()
        
        elif self.game_state == "end":
            self.square_y = self.physics_engine.update(self.square_y, ARENA_HEIGHT)
            
            for particle in self.particles:
                particle.update()
            self.particles = [p for p in self.particles if p.is_alive()]
            
            if self.camera:
                self.camera.update(self.square_x, self.square_y)

    def on_key_press(self, key, modifiers):
        if self.game_state == "menu":
            if key == arcade.key.UP:
                self.menu_selection = (self.menu_selection - 1) % 2
            elif key == arcade.key.DOWN:
                self.menu_selection = (self.menu_selection + 1) % 2
            elif key == arcade.key.ENTER:
                levels = ["маленькая", "большая"]
                self.start_game(levels[self.menu_selection])
            elif key == arcade.key.ESCAPE:
                arcade.close_window()
        
        elif self.game_state == "game":
            if key == arcade.key.UP: self.up_pressed = True
            elif key == arcade.key.DOWN: self.down_pressed = True
            elif key == arcade.key.LEFT: self.left_pressed = True
            elif key == arcade.key.RIGHT: self.right_pressed = True
            elif key == arcade.key.Z and self.attack_cooldown <= 0:
                angle = self.mace.get_direction_from_keys(self.up_pressed, self.down_pressed,
                                                         self.left_pressed, self.right_pressed)
                self.mace.start_attack(angle)
                self.attack_cooldown = 25
            elif key == arcade.key.ESCAPE:
                self.game_state = "menu"
        
        elif self.game_state == "end":
            if key == arcade.key.R:
                self.start_game(self.selected_level)
            elif key == arcade.key.ESCAPE:
                self.game_state = "menu"

    def on_key_release(self, key, modifiers):
        if self.game_state == "game":
            if key == arcade.key.UP: self.up_pressed = False
            elif key == arcade.key.DOWN: self.down_pressed = False
            elif key == arcade.key.LEFT: self.left_pressed = False
            elif key == arcade.key.RIGHT: self.right_pressed = False

def main():
    window = MyGame()
    arcade.run()

if __name__ == "__main__":
    main()