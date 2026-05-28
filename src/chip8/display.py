import pygame

from .contracts import COLOR_PALETTE_OFF, COLOR_PALETTE_ON, DISPLAY_HEIGHT, DISPLAY_WIDTH

pygame.font.init()
_FONT = pygame.font.SysFont("consolas", 16)


def render(screen: pygame.Surface, buf: list[list[bool]], error_msg: str) -> None:
    for x in range(DISPLAY_WIDTH):
        for y in range(DISPLAY_HEIGHT):
            color = COLOR_PALETTE_ON if buf[x][y] else COLOR_PALETTE_OFF
            pygame.draw.rect(screen, color, (x * 10, y * 10, 10, 10))

    if error_msg:
        text = _FONT.render(f"ERROR: {error_msg}", True, (255, 0, 0), (0, 0, 0))
        screen.blit(text, (10, 10))

    pygame.display.flip()
