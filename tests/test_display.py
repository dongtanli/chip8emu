import sys
from unittest.mock import MagicMock

mock_pygame = MagicMock()
sys.modules["pygame"] = mock_pygame
sys.modules["pygame.font"] = mock_pygame.font
sys.modules["pygame.display"] = mock_pygame.display
sys.modules["pygame.draw"] = mock_pygame.draw

from chip8.contracts import (  # noqa: E402
    COLOR_PALETTE_OFF,
    COLOR_PALETTE_ON,
    DISPLAY_HEIGHT,
    DISPLAY_WIDTH,
)
from chip8.display import render  # noqa: E402


class TestDisplayRender:
    def test_all_pixels_off(self):
        mock_pygame.draw.rect.reset_mock()
        screen = MagicMock()
        buf = [[False] * DISPLAY_HEIGHT for _ in range(DISPLAY_WIDTH)]

        render(screen, buf, "")

        on_calls = [
            c
            for c in mock_pygame.draw.rect.call_args_list
            if c[0][1] == COLOR_PALETTE_ON
        ]
        off_calls = [
            c
            for c in mock_pygame.draw.rect.call_args_list
            if c[0][1] == COLOR_PALETTE_OFF
        ]
        assert len(on_calls) == 0
        assert len(off_calls) == 2048
        mock_pygame.display.flip.assert_called_once()

    def test_one_pixel_on(self):
        mock_pygame.draw.rect.reset_mock()
        screen = MagicMock()
        buf = [[False] * DISPLAY_HEIGHT for _ in range(DISPLAY_WIDTH)]
        buf[10][5] = True

        render(screen, buf, "")

        on_calls = [
            c
            for c in mock_pygame.draw.rect.call_args_list
            if c[0][1] == COLOR_PALETTE_ON
        ]
        off_calls = [
            c
            for c in mock_pygame.draw.rect.call_args_list
            if c[0][1] == COLOR_PALETTE_OFF
        ]
        assert len(on_calls) == 1
        assert len(off_calls) == 2047
        expected_rect = (10 * 10, 5 * 10, 10, 10)
        assert on_calls[0][0][2] == expected_rect

    def test_error_overlay(self):
        mock_pygame.draw.rect.reset_mock()
        screen = MagicMock()
        buf = [[False] * DISPLAY_HEIGHT for _ in range(DISPLAY_WIDTH)]

        mock_pygame.font.SysFont.reset_mock()
        font_obj = mock_pygame.font.SysFont.return_value
        font_obj.render.reset_mock()

        error_msg = "test error"
        render(screen, buf, error_msg)

        font_obj = mock_pygame.font.SysFont.return_value
        font_obj.render.assert_called_with(
            "ERROR: test error", True, (255, 0, 0), (0, 0, 0)
        )
        screen.blit.assert_called_once()
        mock_pygame.draw.rect.call_count == 2048

    def test_no_flicker_on_render(self):
        screen1 = MagicMock()
        screen2 = MagicMock()
        buf = [[False] * DISPLAY_HEIGHT for _ in range(DISPLAY_WIDTH)]
        buf[10][5] = True

        mock_pygame.draw.rect.reset_mock()
        render(screen1, buf, "")
        calls1 = [
            (c[0][2], c[0][1]) for c in mock_pygame.draw.rect.call_args_list
        ]

        mock_pygame.draw.rect.reset_mock()
        render(screen2, buf, "")
        calls2 = [
            (c[0][2], c[0][1]) for c in mock_pygame.draw.rect.call_args_list
        ]

        assert len(calls1) == 2048
        assert calls1 == calls2
