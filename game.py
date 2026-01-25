import time
import pygame
import random
import math

class InputController:
    def get_pressed_keys(self):
        pygame.event.pump()
        keys = pygame.key.get_pressed()
        pressed = set()
        if keys[pygame.K_a]:
            pressed.add("a")
        if keys[pygame.K_d]:
            pressed.add("d")
        if keys[pygame.K_w]:
            pressed.add("w")
        if keys[pygame.K_s]:
            pressed.add("s")
        if keys[pygame.K_q]:
            pressed.add("q")
        if keys[pygame.K_LEFT]:
            pressed.add("left")
        if keys[pygame.K_RIGHT]:
            pressed.add("right")
        if keys[pygame.K_SPACE]:
            pressed.add("space")
        return pressed
    
    def get_mouse_click(self):
        for event in pygame.event.get():
            if event.type == pygame.MOUSEBUTTONDOWN:
                return pygame.mouse.get_pos()
        return None

class GameField:
    def __init__(self, x_min, y_min, x_max, y_max):
        self.x_min = x_min
        self.y_min = y_min
        self.x_max = x_max
        self.y_max = y_max

    def clamp(self, x, y):
        return (max(self.x_min, min(self.x_max, x)),
                max(self.y_min, min(self.y_max, y)),
                self.x_min > x or self.x_max < x,
                self.y_min > y or self.y_max < y)
    
    def is_outside(self, x, y):
        return x < self.x_min or x > self.x_max or y < self.y_min or y > self.y_max

class Player:
    def __init__(self, x, y, speed_x=5, speed_y=5):
        self.x = x
        self.y = y
        self.speed_x = speed_x
        self.speed_y = speed_y
        self.radius = 20
        self.angle = 0

    def move(self, left, right, up, down, game_field):
        self.x += self.speed_x * right - self.speed_x * left
        self.y += self.speed_y * down - self.speed_y * up
        self.x, self.y, _, _ = game_field.clamp(self.x, self.y)
    
    def rotate(self, left, right):
        rotation_speed = 5
        self.angle += rotation_speed * right - rotation_speed * left
        if self.angle >= 360:
            self.angle -= 360
        if self.angle < 0:
            self.angle += 360

class NPC:
    def __init__(self, x, y, speed_x=2, speed_y=1):
        self.x = x
        self.y = y
        self.speed_x = speed_x
        self.speed_y = speed_y
        self.radius = 15

    def move(self, game_field):
        self.y += self.speed_y
        self.x += self.speed_x
        self.x, self.y, x_edge, y_edge = game_field.clamp(self.x, self.y)
        if x_edge:
            self.speed_x = -self.speed_x
        if y_edge:
            self.speed_y = -self.speed_y

class Bullet:
    def __init__(self, x, y, angle):
        self.x = x
        self.y = y
        self.radius = 5
        self.speed = 10
        angle_rad = math.radians(angle)
        self.speed_x = self.speed * math.cos(angle_rad)
        self.speed_y = self.speed * math.sin(angle_rad)
    
    def move(self):
        self.x += self.speed_x
        self.y += self.speed_y

def check_collision(obj1, obj2):
    dx = obj1.x - obj2.x
    dy = obj1.y - obj2.y
    distance = math.sqrt(dx * dx + dy * dy)
    return distance < (obj1.radius + obj2.radius)

def handle_npc_collision(npc1, npc2):
    temp_x = npc1.speed_x
    temp_y = npc1.speed_y
    
    npc1.speed_x = -npc2.speed_x + random.uniform(-0.5, 0.5)
    npc1.speed_y = -npc2.speed_y + random.uniform(-0.5, 0.5)
    
    npc2.speed_x = -temp_x + random.uniform(-0.5, 0.5)
    npc2.speed_y = -temp_y + random.uniform(-0.5, 0.5)

def handle_player_npc_collision(player, npc):
    dx = npc.x - player.x
    dy = npc.y - player.y
    
    npc.speed_x = -npc.speed_x + random.uniform(-1, 1)
    npc.speed_y = -npc.speed_y + random.uniform(-1, 1)
    
    if dx != 0 or dy != 0:
        npc.x += dx * 0.1
        npc.y += dy * 0.1

class GameEngine:
    def __init__(self, graph_engine, input_controller, game_field, player, npcs, *, fps=60):
        self.graph_engine = graph_engine
        self.game_field = game_field
        self.player = player
        self.npcs = npcs
        self.bullets = []
        self.fps = fps
        self.input_controller = input_controller
        self.fire_cooldown = 0
        self.spawn_timer = 0

    def update_state(self, pressed_keys, mouse_click):
        for npc in self.npcs:
            npc.move(self.game_field)
        
        self.player.move("a" in pressed_keys, "d" in pressed_keys, 
                        "w" in pressed_keys, "s" in pressed_keys, 
                        self.game_field)
        
        self.player.rotate("left" in pressed_keys, "right" in pressed_keys)
        
        if self.fire_cooldown > 0:
            self.fire_cooldown -= 1
        
        if "space" in pressed_keys and self.fire_cooldown == 0:
            angle_rad = math.radians(self.player.angle)
            bullet_x = self.player.x + 25 * math.cos(angle_rad)
            bullet_y = self.player.y + 25 * math.sin(angle_rad)
            self.bullets.append(Bullet(bullet_x, bullet_y, self.player.angle))
            self.fire_cooldown = 15
        
        if mouse_click:
            x, y = mouse_click
            speed_x = random.uniform(-3, 3)
            speed_y = random.uniform(-3, 3)
            self.npcs.append(NPC(x, y, speed_x, speed_y))
        
        self.spawn_timer += 1
        if self.spawn_timer >= 120:
            x = random.randint(100, 900)
            y = random.randint(100, 900)
            speed_x = random.uniform(-3, 3)
            speed_y = random.uniform(-3, 3)
            self.npcs.append(NPC(x, y, speed_x, speed_y))
            self.spawn_timer = 0
        
        for bullet in self.bullets:
            bullet.move()
        
        bullets_to_remove = []
        for bullet in self.bullets:
            if self.game_field.is_outside(bullet.x, bullet.y):
                bullets_to_remove.append(bullet)
        
        for bullet in bullets_to_remove:
            self.bullets.remove(bullet)
        
        npcs_to_remove = []
        bullets_to_remove = []
        
        for bullet in self.bullets:
            for npc in self.npcs:
                if check_collision(bullet, npc):
                    if bullet not in bullets_to_remove:
                        bullets_to_remove.append(bullet)
                    if npc not in npcs_to_remove:
                        npcs_to_remove.append(npc)
        
        for bullet in bullets_to_remove:
            if bullet in self.bullets:
                self.bullets.remove(bullet)
        
        for npc in npcs_to_remove:
            if npc in self.npcs:
                self.npcs.remove(npc)
        
        for i in range(len(self.npcs)):
            for j in range(i + 1, len(self.npcs)):
                if check_collision(self.npcs[i], self.npcs[j]):
                    handle_npc_collision(self.npcs[i], self.npcs[j])
        
        for npc in self.npcs:
            if check_collision(self.player, npc):
                handle_player_npc_collision(self.player, npc)
        
        if "q" in pressed_keys:
            self.running = False

    def render_state(self):
        self.graph_engine.start_frame()
        
        self.graph_engine.render_player(self.player.x, self.player.y, 
                                       self.player.radius, self.player.angle)
        
        for npc in self.npcs:
            self.graph_engine.render_circle(npc.x, npc.y, npc.radius, "black")
        
        for bullet in self.bullets:
            self.graph_engine.render_circle(bullet.x, bullet.y, bullet.radius, "yellow")
        
        self.graph_engine.show_frame()

    def run_game(self):
        self.running = True
        while self.running:
            self.render_state()
            pressed_keys = self.input_controller.get_pressed_keys()
            mouse_click = self.input_controller.get_mouse_click()
            self.update_state(pressed_keys, mouse_click)
            time.sleep(1 / self.fps)

class GraphicsEngine:
    def __init__(self, width=1000, height=1000):
        pygame.init()
        self.screen = pygame.display.set_mode((width, height))
        pygame.display.set_caption("Pygame Shooter")
        self.bg_color = (50, 50, 100)

    def start_frame(self):
        self.screen.fill(self.bg_color)

    def show_frame(self):
        pygame.display.flip()

    def render_circle(self, x, y, radius, color):
        colors = {
            "white": (255, 255, 255),
            "black": (50, 50, 50),
            "yellow": (255, 255, 0)
        }
        pygame.draw.circle(self.screen, colors[color], (int(x), int(y)), radius)
    
    def render_player(self, x, y, radius, angle):
        pygame.draw.circle(self.screen, (255, 255, 255), (int(x), int(y)), radius)
        
        angle_rad = math.radians(angle)
        end_x = x + radius * math.cos(angle_rad)
        end_y = y + radius * math.sin(angle_rad)
        pygame.draw.line(self.screen, (255, 0, 0), (int(x), int(y)), 
                        (int(end_x), int(end_y)), 3)

if __name__ == "__main__":
    game_field = GameField(0, 0, 1000, 1000)
    player = Player(500, 500)
    
    npcs = []
    for i in range(3):
        x = random.randint(100, 900)
        y = random.randint(100, 900)
        speed_x = random.uniform(-3, 3)
        speed_y = random.uniform(-3, 3)
        npcs.append(NPC(x, y, speed_x, speed_y))
    
    game_engine = GameEngine(GraphicsEngine(), InputController(), 
                            game_field, player, npcs, fps=60)
    game_engine.run_game()
