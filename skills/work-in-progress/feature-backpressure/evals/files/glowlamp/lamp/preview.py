WIDTH = 40
FPS = 10
SECONDS = 3


def run(scene):
    for n in range(FPS * SECONDS):
        level, kelvin = scene.frame(n / FPS)
        bar = "#" * round(level * WIDTH)
        print(f"{n / FPS:4.1f}s {bar:<{WIDTH}} {kelvin} K")
    return 0
