"""
PARTICLE SATURN — 3D-style particle animation
Run:
    pip install -r requirements.txt
    python saturn.py

Controls:
    SPACE  pause/resume
    UP/DOWN change animation speed
    S      save screenshot
    ESC    quit
"""

import math
import random
import sys
import pygame
import numpy as np

WIDTH, HEIGHT = 1100, 720
FPS = 60
BACKGROUND = (2, 3, 12)
CENTER = np.array([WIDTH * 0.49, HEIGHT * 0.50], dtype=float)

# Planet and ring configuration
PLANET_RADIUS = 145
PLANET_PARTICLES = 5200
RING_PARTICLES = 6500
STAR_COUNT = 420

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Particle Saturn — Python 3D Animation")
clock = pygame.time.Clock()

def make_sphere(count, radius):
    """Uniformly distribute particles over a sphere."""
    u = np.random.uniform(-1, 1, count)
    theta = np.random.uniform(0, 2 * np.pi, count)
    r = np.sqrt(1 - u * u)
    xyz = np.column_stack((radius * r * np.cos(theta),
                           radius * r * np.sin(theta),
                           radius * u))
    return xyz

def make_ring(count, inner, outer):
    """Create particles in a flat annular disk around the planet."""
    angle = np.random.uniform(0, 2 * np.pi, count)
    # Slightly favor the inner ring while retaining a broad outer band.
    radius = np.sqrt(np.random.uniform(inner**2, outer**2, count))
    y = np.random.normal(0, 2.2, count)
    return np.column_stack((radius * np.cos(angle), y,
                            radius * np.sin(angle))), angle, radius

sphere = make_sphere(PLANET_PARTICLES, PLANET_RADIUS)
ring, ring_angles, ring_radii = make_ring(
    RING_PARTICLES, PLANET_RADIUS * 1.18, PLANET_RADIUS * 2.02
)

# Small distant stars, with different brightness and twinkle rates.
stars = []
for _ in range(STAR_COUNT):
    stars.append([
        random.randrange(WIDTH), random.randrange(HEIGHT),
        random.choice([1, 1, 1, 2]), random.uniform(0.35, 1.0),
        random.uniform(0, 6.28)
    ])

# Pre-rendered soft glow surface.
def make_glow(radius, color):
    size = radius * 2
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    for r in range(radius, 0, -3):
        alpha = int(2 + 13 * (1 - r / radius) ** 2)
        pygame.draw.circle(surf, (*color, alpha), (radius, radius), r)
    return surf

planet_glow = make_glow(PLANET_RADIUS + 75, (30, 75, 255))
ring_glow = make_glow(int(PLANET_RADIUS * 2.25), (60, 30, 180))

def rotate_y(points, angle):
    c, s = math.cos(angle), math.sin(angle)
    out = points.copy()
    out[:, 0] = points[:, 0] * c + points[:, 2] * s
    out[:, 2] = -points[:, 0] * s + points[:, 2] * c
    return out

def rotate_x(points, angle):
    c, s = math.cos(angle), math.sin(angle)
    out = points.copy()
    out[:, 1] = points[:, 1] * c - points[:, 2] * s
    out[:, 2] = points[:, 1] * s + points[:, 2] * c
    return out

def project(points, focal=900):
    """Simple perspective projection."""
    z = points[:, 2] + 620
    scale = focal / np.maximum(z, 1)
    x = CENTER[0] + points[:, 0] * scale
    y = CENTER[1] + points[:, 1] * scale
    return np.column_stack((x, y)), z

def particle_color(depth, base, variation=35):
    light = np.clip(1.15 - depth / 1500, 0.35, 1.0)
    return tuple(int(np.clip(c * light + random.uniform(-variation, variation),
                             0, 255)) for c in base)

def draw_particles(points, base, size=2, variation=25, glow=False):
    projected, depth = project(points)
    order = np.argsort(depth)[::-1]  # distant particles first
    for idx in order:
        x, y = projected[idx]
        if not (-5 < x < WIDTH + 5 and -5 < y < HEIGHT + 5):
            continue
        color = particle_color(depth[idx], base, variation)
        radius = size if depth[idx] < 650 else max(1, size - 1)
        pygame.draw.circle(screen, color, (int(x), int(y)), radius)

def draw_background(t):
    screen.fill(BACKGROUND)
    # Subtle blue nebula haze.
    haze = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    pygame.draw.ellipse(haze, (12, 15, 65, 18),
                        (WIDTH * .17, HEIGHT * .12, WIDTH * .7, HEIGHT * .75))
    screen.blit(haze, (0, 0))
    for x, y, size, brightness, phase in stars:
        twinkle = 0.65 + 0.35 * math.sin(t * 1.7 + phase)
        b = int(125 * brightness * twinkle)
        pygame.draw.circle(screen, (b, b, min(255, b + 35)),
                           (x, y), size)

def main():
    running = True
    paused = False
    speed = 1.0
    angle = 0.0
    font = pygame.font.SysFont("consolas", 16)
    start = pygame.time.get_ticks() / 1000

    while running:
        dt = clock.tick(FPS) / 1000
        t = pygame.time.get_ticks() / 1000 - start

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_SPACE:
                    paused = not paused
                elif event.key == pygame.K_UP:
                    speed = min(3.0, speed + 0.2)
                elif event.key == pygame.K_DOWN:
                    speed = max(0.1, speed - 0.2)
                elif event.key == pygame.K_s:
                    pygame.image.save(screen, "saturn_screenshot.png")
                    print("Saved saturn_screenshot.png")

        if not paused:
            angle += dt * 0.42 * speed

        draw_background(t)

        # Ring is drawn first so its rear half sits behind the planet.
        ring_rot = rotate_y(ring, angle * 0.45)
        ring_rot = rotate_x(ring_rot, math.radians(67))
        ring_2d, ring_depth = project(ring_rot)
        rear = ring_rot[:, 2] < -8
        front = ~rear

        # Broad atmospheric halo behind the sphere.
        screen.blit(planet_glow, (int(CENTER[0] - planet_glow.get_width()/2),
                                  int(CENTER[1] - planet_glow.get_height()/2)))

        # Rear ring particles.
        for idx in np.where(rear)[0]:
            x, y = ring_2d[idx]
            if 0 <= x < WIDTH and 0 <= y < HEIGHT:
                hue = (90, 65, 220) if ring_angles[idx] % 1.0 < .5 else (35, 170, 190)
                pygame.draw.circle(screen, hue, (int(x), int(y)),
                                   random.choice([1, 1, 2]))

        # Planet particles rotate independently for a lively surface.
        planet = rotate_y(sphere, angle)
        planet = rotate_x(planet, math.radians(12))
        # Slightly irregular color bands like a gaseous planet.
        band = np.sin(np.arctan2(planet[:, 1], planet[:, 0]) * 8)
        colors = np.where((band > 0)[:, None],
                          np.array([75, 85, 245]),
                          np.array([35, 185, 205]))
        projected, depth = project(planet)
        order = np.argsort(depth)[::-1]
        for idx in order:
            x, y = projected[idx]
            if 0 <= x < WIDTH and 0 <= y < HEIGHT:
                brightness = np.clip(1.25 - depth[idx] / 1450, .38, 1)
                noise = random.randint(-18, 18)
                base = colors[idx]
                color = tuple(int(np.clip(c * brightness + noise, 0, 255))
                              for c in base)
                pygame.draw.circle(screen, color, (int(x), int(y)),
                                   2 if depth[idx] < 650 else 1)

        # Front half of the rings, overlaid on the planet.
        for idx in np.where(front)[0]:
            x, y = ring_2d[idx]
            if 0 <= x < WIDTH and 0 <= y < HEIGHT:
                hue = (130, 65, 235) if ring_angles[idx] % 1.0 < .5 else (35, 190, 195)
                pygame.draw.circle(screen, hue, (int(x), int(y)),
                                   random.choice([1, 1, 2]))

        # Small highlight and title.
        title = font.render("SATURN / PARTICLE FIELD", True, (125, 145, 220))
        screen.blit(title, (28, 24))
        sub = font.render("3D-STYLE PYTHON VISUALIZATION", True, (70, 85, 135))
        screen.blit(sub, (28, 47))
        state = "PAUSED" if paused else "LIVE"
        info = font.render(f"{state}  |  SPEED {speed:.1f}x  |  SPACE pause  UP/DOWN speed  S screenshot",
                           True, (115, 125, 165))
        screen.blit(info, (28, HEIGHT - 34))

        pygame.display.flip()

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
