"""Mouse-driven settings and FTP server panel for the settings screen."""

import json
import math
from pathlib import Path

import pygame

from mybooth.utils import write_config


BASE_DIR = Path(__file__).resolve().parent.parent
FONT_DIR = BASE_DIR / 'fonts'
WHITE = (255, 255, 255)
GREY = (190, 190, 190)
DARK = (24, 24, 24)
RED = (220, 90, 90)


def format_bytes(value):
    if value is None:
        return 'unbekannt'
    amount = float(value)
    for unit in ('B', 'KB', 'MB', 'GB', 'TB'):
        if amount < 1024 or unit == 'TB':
            if unit == 'B':
                return f'{int(amount)} {unit}'
            return f'{amount:.1f} {unit}'
        amount /= 1024
    return f'{amount:.1f} TB'


class SettingsView:
    """Draw and handle the settings screen without blocking network I/O."""

    def __init__(self, config, config_path='config.json'):
        self.config = config
        self.config_path = config_path
        self.rows = []
        self.editing_key = None
        self.edit_text = ''
        self.last_changed_key = ''
        self.error = ''
        self.confirm_delete = False
        self.scroll = 0
        self._max_scroll = 0
        self._fonts = {}
        self._back_rect = None
        self._refresh_rect = None
        self._delete_rect = None
        self._confirm_yes_rect = None
        self._confirm_no_rect = None

    def reset(self):
        self.editing_key = None
        self.edit_text = ''
        self.error = ''
        self.confirm_delete = False
        self.scroll = 0

    def _font(self, size):
        if size not in self._fonts:
            try:
                self._fonts[size] = pygame.font.Font(
                    str(FONT_DIR / 'Amatic-Bold.ttf'), size)
            except Exception:
                self._fonts[size] = pygame.font.SysFont('', size)
        return self._fonts[size]

    @staticmethod
    def _screen_size(screen):
        try:
            return screen.get_size()
        except AttributeError:
            width = screen.get_width()
            try:
                height = screen.get_height()
            except AttributeError:
                height = pygame.display.Info().current_h
            return width, height

    def _text(self, screen, text, x, y, size=24, color=WHITE, max_width=None):
        font = self._font(size)
        value = str(text)
        if max_width is not None:
            probe = font.render(value, True, color)
            if probe.get_width() > max_width and probe.get_width() > 0:
                keep = max(1, int(len(value) * max_width / probe.get_width()) - 3)
                value = value[:keep] + '...'
        rendered = font.render(value, True, color)
        screen.blit(rendered, (int(x), int(y)))
        return rendered

    def _button(self, screen, rect, label, color, font_size=24):
        pygame.draw.rect(screen, color, rect)
        font = self._font(font_size)
        rendered = font.render(label, True, WHITE)
        if rendered.get_width() > rect.width - 12:
            rendered = font.render(label[:12] + '...', True, WHITE)
        screen.blit(rendered, (rect.x + max(6, (rect.width - rendered.get_width()) // 2),
                               rect.y + max(2, (rect.height - rendered.get_height()) // 2)))

    def _draw_ftp_panel(self, screen, x, y, width, height, info, status, busy):
        panel = pygame.Rect(x, y, width, height)
        pygame.draw.rect(screen, DARK, panel)
        pygame.draw.rect(screen, (80, 80, 80), panel, 2)
        self._text(screen, 'FTP-Server', x + 18, y + 18, 38)
        self._text(screen, 'Server: ' + str(self.config.get('ftp_server', '')),
                   x + 18, y + 70, 22, max_width=width - 36)
        upload_path = self.config.get('ftp_upload_path', '') or '/'
        self._text(screen, 'Verzeichnis: ' + str(upload_path),
                   x + 18, y + 102, 20, GREY, max_width=width - 36)

        info_y = y + 155
        if info is None:
            lines = ['Lade Serverdaten ...'] if busy else ['Keine Serverdaten']
        elif info.get('error'):
            lines = ['FTP-Fehler:', str(info['error'])]
        else:
            lines = [
                f"Dateien: {info.get('file_count', 0)}",
                f"Bilder: {info.get('image_count', 0)}",
            ]
            used = format_bytes(info.get('used_bytes'))
            if not info.get('size_complete', True) and info.get('used_bytes') is not None:
                used = 'mind. ' + used
            lines.append('Belegt: ' + used)
            lines.append('Summe der Dateigrößen')

        for index, line in enumerate(lines):
            self._text(screen, line, x + 18, info_y + index * 34, 25,
                       RED if info and info.get('error') else WHITE,
                       max_width=width - 36)

        message = self.error or status
        message_color = RED if self.error else GREY
        self._text(screen, message, x + 18, y + height - 245, 20,
                   message_color, max_width=width - 36)
        self._refresh_rect = pygame.Rect(x + 18, y + height - 190,
                                         width - 36, 42)
        self._delete_rect = pygame.Rect(x + 18, y + height - 135,
                                        width - 36, 80)
        self._button(screen, self._refresh_rect, 'Aktualisieren', (75, 75, 75), 22)
        delete_label = 'Bitte warten ...' if busy else 'Alle Server-Bilder löschen'
        self._button(screen, self._delete_rect, delete_label, (145, 40, 40), 23)

    def _draw_settings_rows(self, screen, x, y, width, height):
        keys = list(self.config.keys())
        self.rows = []
        if not keys:
            self._text(screen, 'Keine Einstellungen vorhanden', x, y, 28)
            return
        columns = 2 if width >= 1000 else 1
        rows_per_column = max(1, math.ceil(len(keys) / columns))
        available = max(1, height)
        row_height = min(54, max(26, available // rows_per_column))
        self._max_scroll = max(0, row_height * rows_per_column - available)
        self.scroll = max(0, min(self.scroll, self._max_scroll))
        column_width = width // columns
        font_size = max(16, min(24, int(row_height * 0.43)))

        for index, key in enumerate(keys):
            column = index // rows_per_column
            row = index % rows_per_column
            row_x = x + column * column_width
            row_y = y + row * row_height - self.scroll
            if row_y + row_height < y or row_y > y + height:
                continue
            row_rect = pygame.Rect(row_x + 4, row_y + 2,
                                   column_width - 8, row_height - 4)
            value = self.config[key]
            is_number = isinstance(value, (int, float)) and not isinstance(value, bool)
            key_width = int(column_width * 0.42)
            value_x = row_x + key_width + 8
            right = row_x + column_width - 12
            minus_rect = None
            plus_rect = None
            if is_number:
                plus_rect = pygame.Rect(right - 38, row_y + 5, 38, row_height - 10)
                minus_rect = pygame.Rect(right - 82, row_y + 5, 38, row_height - 10)
                value_right = right - 92
            else:
                value_right = right
            value_rect = pygame.Rect(value_x, row_y + 5,
                                     max(20, value_right - value_x), row_height - 10)
            background = (55, 55, 40) if self.editing_key == key else (
                (38, 38, 38) if index % 2 else (31, 31, 31))
            pygame.draw.rect(screen, background, row_rect)
            self._text(screen, key, row_x + 12,
                       row_y + max(2, (row_height - font_size) // 2), font_size,
                       max_width=key_width - 18)

            if self.editing_key == key:
                shown = self.edit_text + '_'
            elif key == 'ftp_pwd':
                shown = '********'
            elif isinstance(value, bool):
                shown = 'Ein' if value else 'Aus'
            elif isinstance(value, (dict, list)):
                shown = json.dumps(value, ensure_ascii=False)
            else:
                shown = str(value)
            value_color = (120, 220, 120) if isinstance(value, bool) and value else WHITE
            self._text(screen, shown, value_x + 6,
                       row_y + max(2, (row_height - font_size) // 2), font_size,
                       value_color, max_width=value_rect.width - 12)
            if minus_rect is not None:
                self._button(screen, minus_rect, '-', (75, 75, 75), font_size)
                self._button(screen, plus_rect, '+', (75, 75, 75), font_size)
            self.rows.append({
                'key': key,
                'rect': row_rect,
                'value_rect': value_rect,
                'minus_rect': minus_rect,
                'plus_rect': plus_rect,
            })

    def _draw_confirmation(self, screen, width, height):
        overlay = pygame.Rect(width // 2 - 330, height // 2 - 135, 660, 270)
        pygame.draw.rect(screen, (75, 20, 20), overlay)
        pygame.draw.rect(screen, RED, overlay, 3)
        self._text(screen, 'Wirklich alle Server-Bilder löschen?',
                   overlay.x + 25, overlay.y + 28, 36, max_width=overlay.width - 50)
        self._text(screen, 'Dies kann nicht rückgängig gemacht werden.',
                   overlay.x + 25, overlay.y + 88, 25, max_width=overlay.width - 50)
        self._confirm_yes_rect = pygame.Rect(overlay.x + 35, overlay.y + 175,
                                              270, 65)
        self._confirm_no_rect = pygame.Rect(overlay.x + 355, overlay.y + 175,
                                             270, 65)
        self._button(screen, self._confirm_yes_rect, 'Wirklich löschen', (145, 40, 40), 25)
        self._button(screen, self._confirm_no_rect, 'Abbrechen', (75, 75, 75), 25)

    def draw(self, screen, ftp_info=None, status='', busy=False):
        width, height = self._screen_size(screen)
        screen.fill((12, 12, 12))
        self._text(screen, 'Einstellungen', 30, 25, 58)
        self._back_rect = pygame.Rect(width - 180, 25, 150, 55)
        self._button(screen, self._back_rect, 'Zurück', (75, 75, 75), 25)

        left_width = min(410, max(300, width // 4))
        left_x = 30
        panel_y = 115
        panel_height = height - 145
        self._draw_ftp_panel(screen, left_x, panel_y, left_width, panel_height,
                             ftp_info, status, busy)
        right_x = left_x + left_width + 30
        right_width = width - right_x - 30
        self._text(screen, 'Ein/Aus: klicken | Zahlen: -/+ | Text: klicken und tippen', right_x, 92, 20, GREY)
        self._draw_settings_rows(screen, right_x, 125, right_width, height - 155)
        if self.confirm_delete:
            self._draw_confirmation(screen, width, height)

    def _save(self, key, value):
        previous = self.config.get(key)
        self.config[key] = value
        if not write_config(self.config_path, self.config):
            self.config[key] = previous
            self.error = 'Konfiguration konnte nicht gespeichert werden.'
            return False
        self.error = ''
        self.last_changed_key = key
        return True

    def _start_edit(self, key):
        self.editing_key = key
        value = self.config[key]
        if isinstance(value, (dict, list)):
            self.edit_text = json.dumps(value, ensure_ascii=False)
        else:
            self.edit_text = str(value)
        self.error = ''

    def _finish_edit(self, save):
        key = self.editing_key
        if key is None:
            return True
        if not save:
            self.editing_key = None
            self.edit_text = ''
            return True
        original = self.config[key]
        try:
            if isinstance(original, bool):
                raise ValueError('boolean')
            if isinstance(original, int):
                value = int(self.edit_text)
            elif isinstance(original, float):
                value = float(self.edit_text)
            elif isinstance(original, str):
                value = self.edit_text
            else:
                value = json.loads(self.edit_text)
        except (TypeError, ValueError, json.JSONDecodeError):
            self.error = 'Ungültiger Wert für ' + key
            return False
        if not self._save(key, value):
            return False
        self.editing_key = None
        self.edit_text = ''
        return True

    def _change_value(self, key, delta=0):
        value = self.config[key]
        if isinstance(value, bool):
            new_value = not value
        elif isinstance(value, int):
            new_value = value + delta
        elif isinstance(value, float):
            new_value = round(value + delta, 6)
        else:
            return True
        return 'changed' if self._save(key, new_value) else True

    def _handle_click(self, position):
        if self._back_rect is not None and self._back_rect.collidepoint(position):
            self.confirm_delete = False
            return 'back'
        if self.confirm_delete:
            if (self._confirm_yes_rect is not None and
                    self._confirm_yes_rect.collidepoint(position)):
                self.confirm_delete = False
                return 'delete_all'
            self.confirm_delete = False
            return True
        if self._refresh_rect is not None and self._refresh_rect.collidepoint(position):
            return 'refresh'
        if self._delete_rect is not None and self._delete_rect.collidepoint(position):
            self.confirm_delete = True
            self.error = ''
            return True

        for row in self.rows:
            key = row['key']
            if row['minus_rect'] is not None and row['minus_rect'].collidepoint(position):
                return self._change_value(key, -1 if isinstance(self.config[key], int) else -0.1)
            if row['plus_rect'] is not None and row['plus_rect'].collidepoint(position):
                return self._change_value(key, 1 if isinstance(self.config[key], int) else 0.1)
            if row['rect'].collidepoint(position):
                if isinstance(self.config[key], bool):
                    return self._change_value(key)
                self._start_edit(key)
                return True
        return None

    def _handle_edit_event(self, event):
        if event.type == pygame.MOUSEBUTTONUP and getattr(event, 'button', 1) == 1:
            position = getattr(event, 'pos', None)
            if position is None:
                position = pygame.mouse.get_pos()
            if (self._back_rect is not None and
                    self._back_rect.collidepoint(position)):
                self.editing_key = None
                self.edit_text = ''
                self.confirm_delete = False
                return 'back'
            self.editing_key = None
            self.edit_text = ''
            return True
        if event.type == getattr(pygame, 'TEXTINPUT', -1):
            self.edit_text += getattr(event, 'text', '')
            return True
        if event.type != pygame.KEYDOWN:
            return True
        if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            if self._finish_edit(True):
                return 'changed'
            return True
        if event.key == pygame.K_ESCAPE:
            self._finish_edit(False)
            return True
        if event.key == pygame.K_BACKSPACE:
            self.edit_text = self.edit_text[:-1]
            return True
        character = getattr(event, 'unicode', '')
        if character and character.isprintable():
            self.edit_text += character
        return True

    def handle_event(self, event):
        if event.type == getattr(pygame, 'QUIT', -1):
            return None
        if self.editing_key is not None:
            return self._handle_edit_event(event)
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            position = getattr(event, 'pos', None)
            if position is None:
                position = pygame.mouse.get_pos()
            return self._handle_click(position)
        if event.type == getattr(pygame, 'MOUSEWHEEL', -1):
            self.scroll = max(0, min(self._max_scroll, self.scroll - event.y * 40))
            return True
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.confirm_delete = False
            return 'back'
        return None
