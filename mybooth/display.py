import os
import time
from pathlib import Path

import pygame
from pygame.locals import*
from PIL import Image
from mybooth.utils import net_ctl, path_to_usb_drive, get_wifi_ssid, get_usb_drive_info
from mybooth.settings import SettingsView, format_bytes


BASE_DIR = Path(__file__).resolve().parent.parent
FONT_DIR = BASE_DIR / "fonts"
IMAGE_DIR = BASE_DIR / "images"


def load_image(filename, w=0, h=0): 
    '''Load images with scaling and converting alpha
    '''       
    image = pygame.image.load(str(IMAGE_DIR / filename)).convert_alpha()
    if w > 0 and h > 0:     #scale image if value set
        image = pygame.transform.scale(image, (w,h))
    return image
 

def blit_image(filename, surface, pos_x, pos_y, w=0, h=0): 
    '''Load images with scaling and converting alpha
    '''       
    image = pygame.image.load(str(IMAGE_DIR / filename)).convert_alpha()
    if w > 0 and h > 0:     #scale image if value set
        image = pygame.transform.scale(image, (w,h))
    surface.blit(image, (pos_x,pos_y))
    return pygame.Rect(pos_x, pos_y,image.get_width(),image.get_height())
    
    
def _surface_size(surface):
    try:
        return surface.get_size()
    except AttributeError:
        info = pygame.display.Info()
        w = surface.get_width() if hasattr(surface, 'get_width') else info.current_w
        h = surface.get_height() if hasattr(surface, 'get_height') else info.current_h
        return w, h


def layout_scale(w, h):
    return min(max(1, w) / 1440.0, max(1, h) / 900.0)


def countdown_layout(w, h):
    """Return resolution-dependent preview rect and countdown circle geometry."""
    scale = layout_scale(w, h)
    margin_x = max(20, int(w * 0.03))
    top_y = max(12, int(h * 0.02))
    bottom_margin = max(12, int(h * 0.02))
    preview_h = max(120, int(h * 0.60))
    preview_w = min(max(200, w - 2 * margin_x), int(preview_h * 1.5))
    preview_rect = pygame.Rect((w - preview_w) // 2, top_y, preview_w, preview_h)

    gap = max(10, int(h * 0.02))
    bottom_top = preview_rect.y + preview_rect.height + gap
    avail_h = max(80, h - bottom_top - bottom_margin)
    outer_radius = max(44, min(int(126 * scale), int((avail_h - 8) / 2), int(w * 0.14)))
    inner_radius = max(36, int(outer_radius * (120.0 / 126.0)))
    center_y = bottom_top + avail_h // 2
    font_size = max(44, int(outer_radius * (220.0 / 126.0)))
    return {
        'scale': scale,
        'preview_rect': preview_rect,
        'center_x': w // 2,
        'center_y': center_y,
        'outer_radius': outer_radius,
        'inner_radius': inner_radius,
        'font_size': font_size,
        'bottom_top': bottom_top,
        'avail_h': avail_h,
    }


def draw_text(text, fontfile, size, color, position_x, position_y, on_surface):
    '''Draw text on surface
    '''
    w = on_surface.get_width() if hasattr(on_surface, 'get_width') else pygame.display.Info().current_w
    if fontfile == "":
        font_art = pygame.font.SysFont("", size)
    else:
        font_art = pygame.font.Font(str(FONT_DIR / fontfile), size)
    text = font_art.render(text,1,color)
    if isinstance(position_x, str):
        if position_x == "center":
            position_x = int((w-text.get_width()) / 2)
        elif position_x == "right": 
            position_x = int(w-(text.get_width()))
        else:
            position_x = 0
    on_surface.blit(text, ((position_x, position_y)))
    return text


class draw_hud(object):
    BAR_HEIGHT = 56

    def __init__(self,screen, fpsClock, State_Machine, net, camera, object_areas):
        self.screen = screen
        self.s = None
        self.fpsClock = fpsClock
        self.w, _ = _surface_size(screen)
        self.s = pygame.Surface((self.w, self.BAR_HEIGHT)).convert_alpha()
        self.State_Machine = State_Machine
        self.net = net
        self.camera = camera
        self.object_areas = object_areas
        self._sys_fonts = {}
        self.pic_camera = load_image("camera.png", 30, 30)
        self.pic_camera_search = load_image("camera_search.png", 30, 30)
        self.pic_usb_connected = load_image("usb_connected.png", 30, 30)
        self.pic_usb_disconnected = load_image("usb_disconnected.png", 30, 30)
        self.pic_shutdown = load_image("shutdown.png", 30, 30)
        self.pic_settings = load_image("camera2.png", 28, 28)
        self.shutdown_rect = pygame.Rect(10, 8, 40, 40)
        self.settings_rect = pygame.Rect(58, 8, 178, 40)
        self.help_rect = pygame.Rect(244, 8, 40, 40)
        self.usb_rect = pygame.Rect(self.w - 146, 8, 40, 40)
        self.cam_rect = pygame.Rect(self.w - 98, 8, 40, 40)
        self.wlan_rect = pygame.Rect(self.w - 50, 8, 40, 40)
        self.help_open = False
        self.help_panel_rect = None
        self.help_close_rect = None
        self.usb_open = False
        self.usb_info = None
        self.usb_panel_rect = None
        self.usb_close_rect = None
        self.wifi_text = ''
        self.wifi_until = 0
        self.help_entries = (
            ('Enter', 'Foto aufnehmen (Start / Hauptbildschirm)'),
            ('D', 'Debugleiste und Mauszeiger umschalten'),
            ('F', 'Vollbildmodus umschalten'),
            ('Esc', 'Beenden (Einstellungen / Hilfe: schließen)'),
            ('Beliebige Taste', 'USB-Hinweis beim Start überspringen'),
            ('Button 16 (GPIO)', 'Foto aufnehmen / QR-Download starten'),
            ('Button 22 (GPIO)', "Zurück zu 'Foto aufnehmen'"),
            ('Mausrad', 'In Einstellungen scrollen'),
        )

    def show_wifi(self):
        ssid = get_wifi_ssid()
        self.wifi_text = 'WLAN: ' + ssid if ssid else 'Kein WLAN verbunden'
        self.wifi_until = time.monotonic() + 5

    def toggle_help(self):
        self.help_open = not self.help_open
        if self.help_open:
            self.usb_open = False

    def close_help(self):
        self.help_open = False

    def toggle_usb(self):
        if self.usb_open:
            self.usb_open = False
        else:
            self.usb_info = get_usb_drive_info()
            self.usb_open = True
            self.help_open = False

    def close_usb(self):
        self.usb_open = False

    def _sys_font(self, size):
        if size not in self._sys_fonts:
            self._sys_fonts[size] = pygame.font.SysFont("", size)
        return self._sys_fonts[size]

    def _sync_width(self):
        current_w, _ = _surface_size(self.screen)
        if current_w > 0 and current_w != self.w:
            self.w = current_w
            self.s = pygame.Surface((self.w, self.BAR_HEIGHT)).convert_alpha()
            self.usb_rect = pygame.Rect(self.w - 146, 8, 40, 40)
            self.cam_rect = pygame.Rect(self.w - 98, 8, 40, 40)
            self.wlan_rect = pygame.Rect(self.w - 50, 8, 40, 40)

    def _draw_popup_frame(self, title, panel_w, panel_h, mouse_pos):
        _, h = _surface_size(self.screen)
        panel_x = (self.w - panel_w) // 2
        panel_y = min(self.BAR_HEIGHT + 12, max(self.BAR_HEIGHT + 6, (h - panel_h) // 2))
        panel_rect = pygame.Rect(panel_x, panel_y, panel_w, panel_h)
        pygame.draw.rect(self.screen, (28, 28, 32), panel_rect)
        pygame.draw.rect(self.screen, (254, 245, 223), panel_rect, 2)

        draw_text(title, '', 32, (254, 245, 223),
                  panel_x + 22, panel_y + 16, self.screen)

        close_rect = pygame.Rect(panel_x + panel_w - 48, panel_y + 12, 34, 34)
        close_hovered = close_rect.collidepoint(mouse_pos)
        self._draw_button_bg(
            self.screen, close_rect, close_hovered,
            base_color=(65, 65, 72), base_border=(140, 140, 150),
            hover_color=(220, 85, 70), hover_border=(255, 190, 175))
        close_font = pygame.font.SysFont('', 28)
        close_surf = close_font.render('X', 1, (255, 255, 255))
        self.screen.blit(close_surf, (
            close_rect.x + (close_rect.width - close_surf.get_width()) // 2,
            close_rect.y + (close_rect.height - close_surf.get_height()) // 2))

        pygame.draw.line(self.screen, (110, 110, 118),
                         (panel_x + 20, panel_y + 56),
                         (panel_x + panel_w - 20, panel_y + 56), 1)
        return panel_rect, close_rect

    def _draw_button_bg(self, surface, rect, hovered, base_color=None,
                        base_border=None, hover_color=(255, 240, 145),
                        hover_border=(255, 175, 0)):
        if hovered:
            glow_rect = rect.inflate(4, 4)
            pygame.draw.rect(surface, hover_border, glow_rect)
            pygame.draw.rect(surface, hover_color, rect)
            pygame.draw.rect(surface, hover_border, rect, 2)
        elif base_color is not None:
            pygame.draw.rect(surface, base_color, rect)
            if base_border is not None:
                pygame.draw.rect(surface, base_border, rect, 1)

    def _draw_help_window(self, mouse_pos):
        panel_w = min(700, self.w - 40)
        row_h = 34
        panel_h = 98 + len(self.help_entries) * row_h
        self.help_panel_rect, self.help_close_rect = self._draw_popup_frame(
            'Tastenbelegung & Steuerung', panel_w, panel_h, mouse_pos)
        panel_x = self.help_panel_rect.x
        panel_y = self.help_panel_rect.y

        y = panel_y + 68
        key_col_w = 210
        for key_label, description in self.help_entries:
            draw_text(key_label, '', 25, (255, 215, 110),
                      panel_x + 24, y, self.screen)
            draw_text(description, '', 25, (245, 245, 245),
                      panel_x + 24 + key_col_w, y, self.screen)
            y += row_h

        draw_text('Klick auf ? oder X schließt dieses Fenster.', '', 20,
                  (180, 180, 185), panel_x + 24, panel_y + panel_h - 28, self.screen)

    def _draw_usb_window(self, mouse_pos):
        info = self.usb_info or get_usb_drive_info()
        panel_w = min(560, self.w - 40)
        panel_h = 260 if info.get('connected') else 175
        self.usb_panel_rect, self.usb_close_rect = self._draw_popup_frame(
            'USB-Stick Informationen', panel_w, panel_h, mouse_pos)
        panel_x = self.usb_panel_rect.x
        panel_y = self.usb_panel_rect.y

        if not info.get('connected'):
            draw_text('Kein beschreibbarer USB-Stick verbunden.', '', 26,
                      (255, 215, 110), panel_x + 24, panel_y + 74, self.screen)
            draw_text('Bilder werden im internen Speicher abgelegt.', '', 22,
                      (215, 215, 220), panel_x + 24, panel_y + 112, self.screen)
            return

        total = info.get('total_bytes')
        used = info.get('used_bytes')
        free = info.get('free_bytes')
        used_text = format_bytes(used)
        if total and used is not None and total > 0:
            pct = int(round(used * 100 / total))
            used_text = f'{used_text} ({pct} %)'

        rows = (
            ('Stick:', info.get('name', '-')),
            ('Dateien:', str(info.get('file_count', 0))),
            ('Speichergröße:', format_bytes(total)),
            ('Verbrauch:', used_text),
            ('Frei:', format_bytes(free)),
        )
        y = panel_y + 70
        for label, value in rows:
            draw_text(label, '', 25, (255, 215, 110), panel_x + 24, y, self.screen)
            draw_text(value, '', 25, (245, 245, 245), panel_x + 200, y, self.screen)
            y += 32

        if total and used is not None and total > 0:
            bar_rect = pygame.Rect(panel_x + 24, panel_y + panel_h - 28, panel_w - 48, 12)
            pygame.draw.rect(self.screen, (60, 60, 66), bar_rect)
            fill_w = max(0, min(bar_rect.width, int(bar_rect.width * (used / total))))
            if fill_w > 0:
                fill_color = (220, 95, 80) if used / total >= 0.9 else (110, 200, 125)
                pygame.draw.rect(self.screen, fill_color,
                                 pygame.Rect(bar_rect.x, bar_rect.y, fill_w, bar_rect.height))
            pygame.draw.rect(self.screen, (160, 160, 170), bar_rect, 1)

    def _draw_info_card(self, rect, label, value, value_color=(242, 245, 250)):
        pygame.draw.rect(self.s, (38, 42, 52), rect)
        pygame.draw.rect(self.s, (62, 68, 82), rect, 1)
        label_surf = self._sys_font(17).render(label, 1, (152, 164, 184))
        value_surf = self._sys_font(23).render(value, 1, value_color)
        self.s.blit(label_surf, (rect.x + 10, rect.y + 5))
        self.s.blit(value_surf, (rect.x + 10, rect.y + 21))

    def _blit_centered_icon(self, icon, rect):
        self.s.blit(icon, (
            rect.x + (rect.width - icon.get_width()) // 2,
            rect.y + (rect.height - icon.get_height()) // 2))

    def update(self):
        self._sync_width()
        mouse_pos = pygame.mouse.get_pos()

        # Header bar background and bottom accent line
        self.s.fill((26, 29, 36))
        pygame.draw.line(self.s, (72, 78, 92), (0, self.BAR_HEIGHT - 2),
                         (self.w, self.BAR_HEIGHT - 2), 2)

        # Left action buttons
        self._draw_button_bg(
            self.s, self.shutdown_rect, self.shutdown_rect.collidepoint(mouse_pos),
            base_color=(48, 52, 64), base_border=(78, 84, 100),
            hover_color=(255, 215, 200), hover_border=(255, 80, 50))
        self._blit_centered_icon(self.pic_shutdown, self.shutdown_rect)

        settings_hovered = self.settings_rect.collidepoint(mouse_pos)
        self._draw_button_bg(
            self.s, self.settings_rect, settings_hovered,
            base_color=(48, 52, 64), base_border=(78, 84, 100))
        self.s.blit(self.pic_settings, (self.settings_rect.x + 10,
                                        self.settings_rect.y + (self.settings_rect.height - self.pic_settings.get_height()) // 2))
        settings_color = (20, 22, 26) if settings_hovered else (240, 244, 250)
        settings_surf = self._sys_font(22).render("Einstellungen", 1, settings_color)
        self.s.blit(settings_surf, (
            self.settings_rect.x + 46,
            self.settings_rect.y + (self.settings_rect.height - settings_surf.get_height()) // 2))

        help_active = self.help_open or self.help_rect.collidepoint(mouse_pos)
        self._draw_button_bg(
            self.s, self.help_rect, help_active,
            base_color=(48, 52, 64), base_border=(78, 84, 100))
        help_color = (20, 22, 26) if help_active else (255, 220, 120)
        help_surf = self._sys_font(30).render("?", 1, help_color)
        self.s.blit(help_surf, (
            self.help_rect.x + (self.help_rect.width - help_surf.get_width()) // 2,
            self.help_rect.y + (self.help_rect.height - help_surf.get_height()) // 2))

        # Separators around middle info area
        left_end = self.help_rect.x + self.help_rect.width + 12
        right_start = self.usb_rect.x - 12
        pygame.draw.line(self.s, (65, 70, 84), (left_end, 10), (left_end, self.BAR_HEIGHT - 10), 1)
        pygame.draw.line(self.s, (65, 70, 84), (right_start, 10), (right_start, self.BAR_HEIGHT - 10), 1)

        # Middle info cards (centered and responsive to width)
        storage = self.camera.storage_info
        storage_text = "--/-- MB" if storage is None else f"{int(storage[0])}/{int(storage[1])} MB"
        state_name = str(self.State_Machine.active_state or "-")
        fps_text = f"{int(self.fpsClock.get_fps())} fps"
        cards = [
            ("STATUS", f"{state_name} ({fps_text})", (140, 220, 165), 195),
            ("FOTOS", str(self.State_Machine.pic_nr), (242, 245, 250), 92),
            ("MAUS", f"{mouse_pos[0]}, {mouse_pos[1]}", (215, 222, 235), 130),
            ("KAMERA-MEM", storage_text, (242, 245, 250), 175),
        ]
        avail_mid = max(0, (right_start - 10) - (left_end + 10))
        gap = 10
        while len(cards) > 1:
            needed = sum(c[3] for c in cards) + gap * (len(cards) - 1)
            if needed <= avail_mid:
                break
            # Drop optional MAUS card first on narrow windows
            if len(cards) == 4:
                cards.pop(2)
            else:
                cards.pop()
        total_cards_w = sum(c[3] for c in cards) + gap * max(0, len(cards) - 1)
        if total_cards_w <= avail_mid and cards:
            cx = (left_end + 10) + (avail_mid - total_cards_w) // 2
            for label, val, color, card_w in cards:
                self._draw_info_card(pygame.Rect(cx, 7, card_w, self.BAR_HEIGHT - 15),
                                     label, val, color)
                cx += card_w + gap

        # Right device & network status icons
        usb_active = self.usb_open or self.usb_rect.collidepoint(mouse_pos)
        self._draw_button_bg(
            self.s, self.usb_rect, usb_active,
            base_color=(48, 52, 64), base_border=(78, 84, 100))
        usb_state = self.pic_usb_disconnected if path_to_usb_drive() == "" else self.pic_usb_connected
        self._blit_centered_icon(usb_state, self.usb_rect)

        self._draw_button_bg(
            self.s, self.cam_rect, False,
            base_color=(48, 52, 64), base_border=(78, 84, 100))
        self._blit_centered_icon(self.pic_camera, self.cam_rect)

        self._draw_button_bg(
            self.s, self.wlan_rect, self.wlan_rect.collidepoint(mouse_pos),
            base_color=(48, 52, 64), base_border=(78, 84, 100))
        wlan_icon = "wlan_connected.png" if self.net.check_connection() else "wlan_disconnected.png"
        self.object_areas.append(blit_image(
            wlan_icon, self.s, self.wlan_rect.x + 5, self.wlan_rect.y + 5, 30, 30))

        self.screen.blit(self.s, (0, 0))
        if time.monotonic() < self.wifi_until:
            notice_width = min(700, self.w - 40)
            notice = pygame.Rect((self.w - notice_width) // 2, self.BAR_HEIGHT + 10, notice_width, 70)
            pygame.draw.rect(self.screen, (30, 30, 30), notice)
            pygame.draw.rect(self.screen, (254, 245, 223), notice, 2)
            draw_text(self.wifi_text[:70], "", 28, (255, 255, 255),
                      notice.x + 20, notice.y + 20, self.screen)
        if self.help_open:
            self._draw_help_window(mouse_pos)
        else:
            self.help_panel_rect = None
            self.help_close_rect = None
        if self.usb_open:
            self._draw_usb_window(mouse_pos)
        else:
            self.usb_panel_rect = None
            self.usb_close_rect = None

             
class show(object):
    def __init__(self, net, cam, object_areas, logger, config):
        self.picture = None     # actual picture to show on screen 
        self.net = net
        self.cam = cam
        self.object_areas = object_areas
        self.logger= logger
        self.config = config
        self.settings_view = SettingsView(config)
        self.countdown_start_time = 0
        self.w, self.h = _surface_size(pygame.display.get_surface()) if pygame.display.get_surface() else (
            pygame.display.Info().current_w, pygame.display.Info().current_h)
        # load raw assets and cache resolution-scaled variants on demand
        self._raw_arrow_down_left = load_image("arrow_down_left.png")
        self._raw_arrow_down = load_image("arrow_down.png")
        self._raw_arrow_up = load_image("arrow_up.png")
        self.pic_process = load_image("paint.png")
        self.pic_capture_background = load_image("capture.png")
        self._scaled_cache = {}
        self._fonts_cache = {}
        # picture values
        self.picture = None
        self.picture_path = None
        self._picture_target_size = None
        self.pic_size = (0,0)
        self.pic_format = 0

    @staticmethod
    def _smoothscale(surface, size):
        size = (max(1, int(size[0])), max(1, int(size[1])))
        if hasattr(pygame.transform, 'smoothscale'):
            return pygame.transform.smoothscale(surface, size)
        return pygame.transform.scale(surface, size)

    def _get_scaled(self, key, surface, size):
        target = (max(1, int(size[0])), max(1, int(size[1])))
        cached = self._scaled_cache.get((key, target))
        if cached is None:
            cached = self._smoothscale(surface, target)
            self._scaled_cache[(key, target)] = cached
        return cached

    def _font(self, fontfile, size):
        size = max(12, int(size))
        key = (fontfile, size)
        if key not in self._fonts_cache:
            if fontfile == "":
                self._fonts_cache[key] = pygame.font.SysFont("", size)
            else:
                self._fonts_cache[key] = pygame.font.Font(str(FONT_DIR / fontfile), size)
        return self._fonts_cache[key]

    def _render_fitted(self, text, fontfile, base_size, color, max_width=None, min_size=18):
        size = max(min_size, int(base_size))
        rendered = self._font(fontfile, size).render(text, 1, color)
        if max_width is not None and max_width > 0:
            while rendered.get_width() > max_width and size > min_size:
                size = max(min_size, int(size * 0.9))
                rendered = self._font(fontfile, size).render(text, 1, color)
                if size == min_size:
                    break
        return rendered

    def screen(self, screen, screentype, picture=None, *args):
        w, h = _surface_size(screen)
        self.w, self.h = w, h
        scale = layout_scale(w, h)
        if screentype == "usb_check":
            screen.fill((0, 0, 0))
            title = self._render_fitted('Kein USB-Stick erkannt', 'Amatic-Bold.ttf', 90 * scale, (255, 255, 255), w - 60)
            line1 = self._render_fitted('Zum Überspringen eine beliebige Taste drücken.', 'Amatic-Bold.ttf', 45 * scale, (255, 255, 255), w - 60)
            line2 = self._render_fitted('Beim Einstecken eines Sticks startet die Anwendung automatisch.', 'Amatic-Bold.ttf', 45 * scale, (255, 255, 255), w - 60)
            screen.blit(title, ((w - title.get_width()) // 2, int(h * 0.25)))
            screen.blit(line1, ((w - line1.get_width()) // 2, int(h * 0.44)))
            screen.blit(line2, ((w - line2.get_width()) // 2, int(h * 0.56)))
            pygame.display.update()

        elif screentype == "startup":
            screen.fill((0, 0, 0))
            days = self.config.get('ftp_retention_days', 30)
            title = self._render_fitted('Server-Speicher wird geprüft', 'Amatic-Bold.ttf', 80 * scale, (255, 255, 255), w - 60)
            line1 = self._render_fitted(f'Bilder älter als {days} Tage werden vom Server gelöscht.', 'Amatic-Bold.ttf', 45 * scale, (255, 255, 255), w - 60)
            line2 = self._render_fitted('Bitte warten ...', 'Amatic-Bold.ttf', 45 * scale, (255, 255, 255), w - 60)
            screen.blit(title, ((w - title.get_width()) // 2, int(h * 0.28)))
            screen.blit(line1, ((w - line1.get_width()) // 2, int(h * 0.44)))
            screen.blit(line2, ((w - line2.get_width()) // 2, int(h * 0.56)))
            pygame.display.update()

        elif screentype == "init":
            screen.fill((0, 0, 0))
            arrow_s = max(48, int(130 * scale))
            arrow = self._get_scaled('arrow_down', self._raw_arrow_down, (arrow_s, arrow_s))
            screen.blit(arrow, ((w - arrow_s) // 2, h - arrow_s - max(12, int(h * 0.04))))
            line1 = self._render_fitted("Erstes  Testbild  aufnehmen", "Amatic-Bold.ttf", 120 * scale, (255, 255, 255), w - 60)
            line2 = self._render_fitted("und  Fotobox  +  Beleuchtung  einrichten", "Amatic-Bold.ttf", 120 * scale, (255, 255, 255), w - 60)
            block_h = line1.get_height() + line2.get_height() + max(8, int(12 * scale))
            top_y = max(int(h * 0.14), (h - arrow_s - block_h) // 2)
            screen.blit(line1, ((w - line1.get_width()) // 2, top_y))
            screen.blit(line2, ((w - line2.get_width()) // 2, top_y + line1.get_height() + max(8, int(12 * scale))))

        elif screentype == "main":
            self.picture = None
            screen.fill((0, 0, 0))
            arrow_s = max(48, int(130 * scale))
            arrow = self._get_scaled('arrow_down', self._raw_arrow_down, (arrow_s, arrow_s))
            screen.blit(arrow, ((w - arrow_s) // 2, h - arrow_s - max(12, int(h * 0.02))))
            text_main = self._render_fitted("Foto  aufnehmen", "Amatic-Bold.ttf", 200 * scale, (255, 255, 255), w - 80)
            screen.blit(text_main, ((w - text_main.get_width()) // 2, (h - text_main.get_height()) // 2))
            if len(args) > 0 and args[0] == "onlyqr":
                qr_hint = self._render_fitted(
                    "Sie  benötigen  eine  QR-Code  Scanner  App  auf  ihrem  Handy  um  die  Bilder  herunter  zu  laden!",
                    "Amatic-Bold.ttf", 50 * scale, (255, 165, 9), w - 60)
                screen.blit(qr_hint, ((w - qr_hint.get_width()) // 2, int(h * 0.11)))

        elif screentype == "take_photo":
            screen.fill((0, 0, 0))
            bg = self._get_scaled('capture_bg', self.pic_capture_background, (w, h))
            screen.blit(bg, (0, 0))
            arrow_s = max(64, int(200 * scale))
            arrow_up = self._get_scaled('arrow_up', self._raw_arrow_up, (arrow_s, arrow_s))
            arrow_y = max(8, int(h * 0.015))
            screen.blit(arrow_up, ((w - arrow_s) // 2, arrow_y))
            smile = self._render_fitted("Lächeln", "Amatic-Bold.ttf", 440 * scale, (255, 255, 255), w - 80)
            smile_y = max(arrow_y + arrow_s + max(4, int(h * 0.01)), int(h * 0.22))
            screen.blit(smile, ((w - smile.get_width()) // 2, smile_y))
            pygame.display.update() #needed, cause the main loop is interrupted

        elif screentype == "countdown":
            screen.fill((0, 0, 0))
            bg = self._get_scaled('capture_bg', self.pic_capture_background, (w, h))
            screen.blit(bg, (0, 0))
            layout = countdown_layout(w, h)
            pygame.draw.rect(screen, (255, 255, 255), layout['preview_rect'])

        elif screentype == "processing":
            screen.fill((0, 0, 0))
            proc_s = max(80, int(256 * scale))
            proc_icon = self._get_scaled('paint', self.pic_process, (proc_s, proc_s))
            icon_y = int(h * 0.16)
            screen.blit(proc_icon, ((w - proc_s) // 2, icon_y))
            title = self._render_fitted("Bearbeite Foto", "Amatic-Bold.ttf", 150 * scale, (255, 255, 255), w - 60)
            title_y = max(icon_y + proc_s + max(16, int(h * 0.03)), int(h * 0.54))
            screen.blit(title, ((w - title.get_width()) // 2, title_y))
            nr_text = self._render_fitted(f"Foto {picture}", "Amatic-Bold.ttf", 60 * scale, (110, 110, 110), w - 60)
            screen.blit(nr_text, ((w - nr_text.get_width()) // 2, int(h * 0.88)))
            pygame.display.update() #needed, cause the main loop is interrupted

        elif screentype == "settings":
            ftp_info = picture if isinstance(picture, dict) else None
            status = args[0] if len(args) > 0 else ''
            busy = args[1] if len(args) > 1 else False
            self.settings_view.draw(screen, ftp_info, status, busy)

        elif screentype == "show":
            if h <= 0 or w <= 0:
                raise ValueError(f"Invalid screen size: {(w, h)}")
            # load and scale picture to current resolution
            if (self.picture is None or self.picture_path != picture or
                    self._picture_target_size != (w, h)):
                self.logger.info("SHOW: load pic " + str(picture))
                try:
                    raw_pic = pygame.image.load(picture)
                except Exception as exc:
                    self.logger.warning(f"SHOW: pygame.image.load failed ({exc}); using Pillow fallback")
                    with Image.open(picture) as pil_img:
                        rgb_img = pil_img.convert("RGB")
                        raw_pic = pygame.image.fromstring(
                            rgb_img.tobytes(), rgb_img.size, rgb_img.mode)
                self.picture_path = picture
                raw_size = raw_pic.get_rect().size
                if raw_size[1] <= 0:
                    raise ValueError(f"Invalid picture size: {raw_size}")
                self.pic_format = raw_size[0] / raw_size[1]
                self.logger.debug(f"pic size: {raw_size}")
                target_h = max(1, int(h * 0.68))
                target_w = max(1, int(target_h * self.pic_format))
                max_pic_w = max(100, w - int(w * 0.04))
                if target_w > max_pic_w:
                    target_w = max_pic_w
                    target_h = max(1, int(target_w / self.pic_format))
                self.picture = pygame.transform.scale(raw_pic, (target_w, target_h))
                self._picture_target_size = (w, h)
                self.pic_size = self.picture.get_rect().size

            screen.fill((0, 0, 0))
            screen.blit(self.picture, ((w - self.pic_size[0]) // 2, max(8, int(h * 0.015))))

            arrow_s = max(48, int(130 * scale))
            arrow_y = h - arrow_s - max(8, int(h * 0.02))
            left_x = max(20, int(w * 0.025))
            new_pic_surf = self._render_fitted("Neues Foto aufnehmen", "Amatic-Bold.ttf", 100 * scale, (255, 255, 255), int(w * 0.45))
            text_y = arrow_y - new_pic_surf.get_height() - max(4, int(h * 0.01))
            screen.blit(new_pic_surf, (left_x, text_y))
            arrow_left = self._get_scaled('arrow_down_left', self._raw_arrow_down_left, (arrow_s, arrow_s))
            screen.blit(arrow_left, (left_x + max(0, (new_pic_surf.get_width() - arrow_s) // 2), arrow_y))

            if self.net.check_connection():
                dl_surf = self._render_fitted("Foto  runterladen", "Amatic-Bold.ttf", 100 * scale, (255, 255, 255), int(w * 0.42))
                dl_x = max(w // 2 + max(20, int(w * 0.02)), left_x + new_pic_surf.get_width() + 30)
                if dl_x + dl_surf.get_width() > w - 20:
                    dl_x = max(w // 2, w - dl_surf.get_width() - 20)
                screen.blit(dl_surf, (dl_x, text_y))
                arrow_down = self._get_scaled('arrow_down', self._raw_arrow_down, (arrow_s, arrow_s))
                screen.blit(arrow_down, (dl_x + max(0, (dl_surf.get_width() - arrow_s) // 2), arrow_y))

            if len(args) > 0 and self.config.get("show_picture_index", False):
                idx_surf = self._render_fitted(f"Foto  {args[0]}", "Amatic-Bold.ttf", 56 * scale, (255, 255, 255), int(w * 0.25))
                screen.blit(idx_surf, (w - idx_surf.get_width() - max(16, int(w * 0.02)), int(h * 0.90)))

        elif screentype == "upload":
            screen.fill((0, 0, 0))
            proc_s = max(80, int(256 * scale))
            proc_icon = self._get_scaled('paint', self.pic_process, (proc_s, proc_s))
            icon_y = int(h * 0.16)
            screen.blit(proc_icon, ((w - proc_s) // 2, icon_y))
            txt_working = self._render_fitted("Bereite  QR-Code  für  download  vor", "Amatic-Bold.ttf", 140 * scale, (255, 255, 255), w - 60)
            txt_y = max(icon_y + proc_s + max(16, int(h * 0.03)), int(h * 0.54))
            screen.blit(txt_working, ((w - txt_working.get_width()) // 2, txt_y))
            pygame.display.update() #needed, cause the main loop is interrupted

        elif screentype == "qr_download":
            self.logger.info("SHOW: qr download")
            screen.fill((0, 0, 0))
            title = self._render_fitted("Den QR Code jetzt mit einer Handy App einscannen", "Amatic-Bold.ttf", 86 * scale, (255, 255, 255), w - 60)
            title_y = max(8, int(h * 0.015))
            screen.blit(title, ((w - title.get_width()) // 2, title_y))

            qr_s = max(140, int(280 * scale))
            qr_code = pygame.image.load(os.getcwd() + "/link.png")
            qr_code = pygame.transform.scale(qr_code, (qr_s, qr_s))
            qr_y = title_y + title.get_height() + max(8, int(h * 0.015))
            screen.blit(qr_code, ((w - qr_s) // 2, qr_y))

            info_y = qr_y + qr_s + max(10, int(h * 0.02))
            line_step = max(24, int(44 * scale))
            for idx, info_text in enumerate((
                "Falls  Sie  keinen  QR-Code  Scanner  haben,  laden  Sie  einen  aus  dem  App  Store  ihres  Handys  herunter",
                "Der  QR-Code  muss  jetzt  eingescannt  werden  und  ist  später  nicht  mehr  verfügbar!",
                "Die  Bilder  sind  nur  einige  Tage  als  download  verfügbar  und  werden  dann  automatisch  gelöscht.",
            )):
                info_surf = self._render_fitted(info_text, "Amatic-Bold.ttf", 46 * scale, (255, 255, 255), w - 60)
                screen.blit(info_surf, ((w - info_surf.get_width()) // 2, info_y + idx * line_step))

            arrow_s = max(48, int(130 * scale))
            arrow_y = h - arrow_s - max(8, int(h * 0.02))
            left_x = max(20, int(w * 0.025))
            new_pic_surf = self._render_fitted("Neues Foto aufnehmen", "Amatic-Bold.ttf", 90 * scale, (255, 255, 255), int(w * 0.45))
            screen.blit(new_pic_surf, (left_x, arrow_y - new_pic_surf.get_height() - max(4, int(h * 0.01))))
            arrow_left = self._get_scaled('arrow_down_left', self._raw_arrow_down_left, (arrow_s, arrow_s))
            screen.blit(arrow_left, (left_x + max(0, (new_pic_surf.get_width() - arrow_s) // 2), arrow_y))

        elif screentype == "error":
            screen.fill((0, 0, 0))
            text_main = self._render_fitted("OOPS,  etwas  lief  schief", "Amatic-Bold.ttf", 120 * scale, (255, 255, 255), w - 80)
            screen.blit(text_main, ((w - text_main.get_width()) // 2, (h - text_main.get_height()) // 2))

        elif screentype == "quit":
            screen.fill((0, 0, 0))
            text_main = self._render_fitted("Beende  Programm,  bitte  warten...", "Amatic-Bold.ttf", 120 * scale, (255, 255, 255), w - 80)
            screen.blit(text_main, ((w - text_main.get_width()) // 2, (h - text_main.get_height()) // 2))
            pygame.display.update() #needed, cause the main loop is quit

        elif screentype == "shutdown":
            screen.fill((0, 0, 0))
            line1 = self._render_fitted("Fahre  Fotobox  herunter,  bitte  warten  und  erst", "Amatic-Bold.ttf", 120 * scale, (255, 255, 255), w - 80)
            line2 = self._render_fitted("ausschalten  wenn  Monitor  im  Standby!", "Amatic-Bold.ttf", 120 * scale, (255, 255, 255), w - 80)
            gap = max(12, int(24 * scale))
            total_h = line1.get_height() + line2.get_height() + gap
            top_y = (h - total_h) // 2
            screen.blit(line1, ((w - line1.get_width()) // 2, top_y))
            screen.blit(line2, ((w - line2.get_width()) // 2, top_y + line1.get_height() + gap))
            pygame.display.update() #needed, cause the main loop is quit

        else:
            self.logger.warning("SHOW: an undefinded screen has been called!")
                  
