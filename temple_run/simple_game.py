import pygame
import random
import sys

# ----------------------------
# Temple Run–like Endless Runner (2D)
# ----------------------------

WIDTH, HEIGHT = 900, 500
GROUND_Y = 400
FPS = 60

PLAYER_W, PLAYER_H = 50, 70
GRAVITY = 0.9
JUMP_VEL = -18

OB_W, OB_H = 40, 60
BASE_SPEED = 7  # obstacle speed (increases over time)

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Temple Run (Python) - Endless Runner")
clock = pygame.time.Clock()
font = pygame.font.SysFont("arial", 24)
big_font = pygame.font.SysFont("arial", 48)

def draw_text(txt, x, y, color=(255, 255, 255), fnt=None):
    if fnt is None:
        fnt = font
    screen.blit(fnt.render(txt, True, color), (x, y))

class Player:
    def __init__(self):
        self.rect = pygame.Rect(120, GROUND_Y - PLAYER_H, PLAYER_W, PLAYER_H)
        self.vy = 0
        self.on_ground = True

    def jump(self):
        if self.on_ground:
            self.vy = JUMP_VEL
            self.on_ground = False

    def update(self):
        self.vy += GRAVITY
        self.rect.y += int(self.vy)

        if self.rect.bottom >= GROUND_Y:
            self.rect.bottom = GROUND_Y
            self.vy = 0
            self.on_ground = True

    def draw(self):
        pygame.draw.rect(screen, (255, 200, 0), self.rect, border_radius=10)

class Obstacle:
    def __init__(self, x, speed):
        self.rect = pygame.Rect(x, GROUND_Y - OB_H, OB_W, OB_H)
        self.speed = speed

    def update(self):
        self.rect.x -= int(self.speed)

    def draw(self):
        pygame.draw.rect(screen, (255, 80, 80), self.rect, border_radius=8)

def reset_game():
    player = Player()
    obstacles = []
    spawn_timer = 0
    score = 0
    speed = BASE_SPEED
    game_over = False
    return player, obstacles, spawn_timer, score, speed, game_over

player, obstacles, spawn_timer, score, speed, game_over = reset_game()

# Simple background scrolling
bg_x = 0
BG_SPEED = 2

while True:
    dt = clock.tick(FPS) / 1000.0

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_SPACE, pygame.K_UP):
                if not game_over:
                    player.jump()
                else:
                    player, obstacles, spawn_timer, score, speed, game_over = reset_game()

    # ----- Update -----
    if not game_over:
        player.update()

        # Increase difficulty over time
        score += 1
        speed = BASE_SPEED + (score / 600)  # gradually increases

        # Spawn obstacles
        spawn_timer -= 1
        if spawn_timer <= 0:
            gap = random.randint(240, 380)
            x = WIDTH + random.randint(0, 200)
            obstacles.append(Obstacle(x, speed))
            # next spawn in frames
            spawn_timer = gap

        # Move obstacles + remove offscreen
        for ob in obstacles:
            ob.speed = speed
            ob.update()
        obstacles = [ob for ob in obstacles if ob.rect.right > 0]

        # Collision
        for ob in obstacles:
            if player.rect.colliderect(ob.rect):
                game_over = True
                break

    # ----- Draw -----
    screen.fill((10, 10, 25))

    # Background stripes
    bg_x -= BG_SPEED
    if bg_x <= -40:
        bg_x = 0
    for i in range(0, WIDTH + 40, 40):
        pygame.draw.rect(screen, (18, 18, 40), (i + bg_x, 0, 20, HEIGHT))

    # Ground
    pygame.draw.rect(screen, (30, 120, 60), (0, GROUND_Y, WIDTH, HEIGHT - GROUND_Y))
    pygame.draw.rect(screen, (20, 90, 45), (0, GROUND_Y - 8, WIDTH, 8))

    # Draw entities
    player.draw()
    for ob in obstacles:
        ob.draw()

    # HUD
    draw_text(f"Score: {score}", 20, 20)
    draw_text("Jump: SPACE / ↑", 20, 50, (180, 180, 180))

    if game_over:
        draw_text("GAME OVER", WIDTH // 2 - 140, HEIGHT // 2 - 60, (255, 220, 220), big_font)
        draw_text("Press SPACE to Restart", WIDTH // 2 - 150, HEIGHT // 2, (220, 220, 220))

    pygame.display.flip()
