import os
import time
from pathlib import Path

import pygame
from pygame.locals import*
from PIL import Image
from mybooth.utils import net_ctl, path_to_usb_drive, get_wifi_ssid, get_usb_drive_info
from mybooth.camera import cam_ctl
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
    
    
def draw_text(text, fontfile, size, color, position_x, position_y, on_surface):
    '''Draw text on surface
    '''
    w = pygame.display.Info().current_w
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
    def __init__(self,screen, fpsClock, State_Machine, net, camera, object_areas):
        self.screen = screen
        self.s = None
        self.fpsClock = fpsClock
        self.w = pygame.display.Info().current_w
        self.s = pygame.Surface((self.w,50)).convert_alpha()
        self.State_Machine = State_Machine
        self.net = net
        self.camera = camera
        self.object_areas = object_areas
        self.pic_camera = load_image("camera.png", 40, 40)
        self.pic_camera_search = load_image("camera_search.png", 40, 40)
        self.pic_usb_connected = load_image("usb_connected.png", 40, 40)
        self.pic_usb_disconnected = load_image("usb_disconnected.png", 40, 40)
        self.pic_shutdown = load_image("shutdown.png", 40, 40)
        self.pic_settings = load_image("camera2.png", 40, 40)
        self.shutdown_rect = pygame.Rect(10, 5, 40, 40)
        self.settings_rect = pygame.Rect(60, 5, 190, 40)
        self.help_rect = pygame.Rect(258, 5, 40, 40)
        self.usb_rect = pygame.Rect(self.w - 165, 5, 40, 40)
        self.wlan_rect = pygame.Rect(self.w - 55, 5, 40, 40)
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

    def _draw_popup_frame(self, title, panel_w, panel_h, mouse_pos):
        h = pygame.display.Info().current_h
        panel_x = (self.w - panel_w) // 2
        panel_y = min(65, max(55, (h - panel_h) // 2))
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

    def update(self):
        mouse_pos = pygame.mouse.get_pos()
        self.s.fill((254,245,223)) #,125))
        draw_text(str(int(self.fpsClock.get_fps())) + " fps","", 28, (0,0,0), 312, 5, self.s)
        draw_text("STATE: " + str(self.State_Machine.active_state),"", 24, (0,0,0), 312, 30, self.s)
        draw_text(f"Mouse x: {mouse_pos[0]}","", 26, (0,0,0), 472, 5, self.s)
        draw_text(f"Mouse y: {mouse_pos[1]}","", 26, (0,0,0), 472, 30, self.s)
        draw_text(f"Pictures taken: {self.State_Machine.pic_nr}","", 26, (0,0,0), 625, 12, self.s)
        draw_text("Cam Mem Free/Capacity:", "", 24, (0, 0, 0), 815, 5, self.s)
        storage = self.camera.storage_info
        if storage is None:
            storage_text = "--/-- MB"
        else:
            storage_text = f"{int(storage[0])}/{int(storage[1])} MB"
        draw_text(storage_text, "", 24, (0, 0, 0), 915, 30, self.s)
        # network state
        self._draw_button_bg(self.s, self.wlan_rect, self.wlan_rect.collidepoint(mouse_pos))
        if self.net.check_connection():
            self.object_areas.append(blit_image("wlan_connected.png", self.s, self.w-55, 5, 40, 40)) 
        else:
            self.object_areas.append(blit_image("wlan_disconnected.png", self.s, self.w-55, 5, 40, 40))    
        camera_state = self.pic_camera 
        self.s.blit(camera_state, (self.w-110, 5))
        usb_active = self.usb_open or self.usb_rect.collidepoint(mouse_pos)
        self._draw_button_bg(self.s, self.usb_rect, usb_active)
        if path_to_usb_drive() == "":
            usb_state = self.pic_usb_disconnected  
        else:
            usb_state = self.pic_usb_connected  
        self.s.blit(usb_state, (self.w-165, 5))
        self._draw_button_bg(
            self.s, self.shutdown_rect, self.shutdown_rect.collidepoint(mouse_pos),
            hover_color=(255, 215, 200), hover_border=(255, 80, 50))
        self.s.blit(self.pic_shutdown, (10, 5))
        self._draw_button_bg(
            self.s, self.settings_rect, self.settings_rect.collidepoint(mouse_pos),
            base_color=(220, 210, 190), base_border=(170, 160, 140))
        self.s.blit(self.pic_settings, (60, 5))
        draw_text("Einstellungen", "", 22, (0, 0, 0), 108, 12, self.s)
        help_active = self.help_open or self.help_rect.collidepoint(mouse_pos)
        self._draw_button_bg(
            self.s, self.help_rect, help_active,
            base_color=(220, 210, 190), base_border=(170, 160, 140))
        help_font = pygame.font.SysFont("", 32)
        help_surf = help_font.render("?", 1, (0, 0, 0))
        self.s.blit(help_surf, (
            self.help_rect.x + (self.help_rect.width - help_surf.get_width()) // 2,
            self.help_rect.y + (self.help_rect.height - help_surf.get_height()) // 2))
        #self.s.convert_alpha()
        self.screen.blit(self.s, (0,0))    # (0,0) are the top-left coordinates
        if time.monotonic() < self.wifi_until:
            notice_width = min(700, self.w - 40)
            notice = pygame.Rect((self.w - notice_width) // 2, 60, notice_width, 70)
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
        self.w = pygame.display.Info().current_w
        self.h = pygame.display.Info().current_h
        # load images
        self.pic_arrow_down_left = load_image("arrow_down_left.png", 130, 130)
        self.pic_arrow_down = load_image("arrow_down.png", 130, 130)
        self.pic_arrow_up = load_image("arrow_up.png", 200, 200)
        self.pic_process = load_image("paint.png")
        self.pic_capture_background = load_image("capture.png")
        # picture values
        self.picture = None
        self.picture_path = None
        self.pic_size = (0,0)
        self.pic_format = 0
        
        
    def screen(self, screen, screentype, picture=None, *args):
        w = pygame.display.Info().current_w
        h = pygame.display.Info().current_h
        if screentype == "usb_check":
            screen.fill((0, 0, 0))
            draw_text('Kein USB-Stick erkannt', 'Amatic-Bold.ttf', 90,
                      (255, 255, 255), 'center', 230, screen)
            draw_text('Zum Überspringen eine beliebige Taste drücken.',
                      'Amatic-Bold.ttf', 45, (255, 255, 255), 'center', 400, screen)
            draw_text('Beim Einstecken eines Sticks startet die Anwendung automatisch.',
                      'Amatic-Bold.ttf', 45, (255, 255, 255), 'center', 500, screen)
            pygame.display.update()

        elif screentype == "startup":
            screen.fill((0, 0, 0))
            days = self.config.get('ftp_retention_days', 30)
            draw_text('Server-Speicher wird geprüft', 'Amatic-Bold.ttf', 80,
                      (255, 255, 255), 'center', 250, screen)
            draw_text(f'Bilder älter als {days} Tage werden vom Server gelöscht.',
                      'Amatic-Bold.ttf', 45, (255, 255, 255), 'center', 400, screen)
            draw_text('Bitte warten ...', 'Amatic-Bold.ttf', 45,
                      (255, 255, 255), 'center', 500, screen)
            pygame.display.update()

        elif screentype == "init":
            font2 = pygame.font.Font(str(FONT_DIR / "Amatic-Bold.ttf"), 120)
            pygame.draw.rect(screen,(0,0,0),Rect(0,0,w,h))
            screen.blit(self.pic_arrow_down, ((w-200)/2,h-250))
            text_main = font2.render("Erstes  Testbild  aufnehmen",1,(255,255,255))
            screen.blit(text_main, ((w-text_main.get_width())//2, (h-text_main.get_height())//2))
            text_main = font2.render("und  Fotobox  +  Beleuchtung  einrichten",1,(255,255,255))
            screen.blit(text_main, ((w-text_main.get_width())//2, (h+text_main.get_height())//2))
            
        elif screentype == "main":
            self.picture = None
            font2 = pygame.font.Font(str(FONT_DIR / "Amatic-Bold.ttf"), 200)
            pygame.draw.rect(screen,(0,0,0),Rect(0,0,w,h))
            screen.blit(self.pic_arrow_down, ((w//2)-(130/2),h-150))
            text_main = font2.render("Foto  aufnehmen",1,(255,255,255))
            screen.blit(text_main, ((w-text_main.get_width())//2, (h-text_main.get_height())//2))
            if len(args) > 0: 
                if args[0] == "onlyqr":
                    draw_text("Sie  benötigen  eine  QR-Code  Scanner  App  auf  ihrem  Handy  um  die  Bilder  herunter  zu  laden!","Amatic-Bold.ttf", 50, (255,165,9), "center", 100, screen)
                
        elif screentype == "take_photo":
            screen.fill((0,0,0))
            screen.blit(self.pic_capture_background, (0, 0))
            draw_text("Lächeln", "Amatic-Bold.ttf", 500, (255,255,255), "center", 90, screen)
            # arrow look up to camera
            screen.blit(self.pic_arrow_up, (w/2-100,0))
            pygame.display.update() #needed, cause the main loop is interrupted
                        
        elif screentype == "countdown":
            screen.fill((0,0,0))
            screen.blit(self.pic_capture_background, (0,0))
            pygame.draw.rect(screen, (255,255,255) ,(300,10,840,560))
            
        elif screentype == "processing":
            screen.fill((0,0,0))
            screen.blit(self.pic_process, ((w-self.pic_process.get_width())/2, 200))
            draw_text(f"Foto {picture}", "Amatic-Bold.ttf", 60, (30,30,30), "center", (int((h/100)*90)), screen)
            draw_text("Bearbeite Foto", "Amatic-Bold.ttf", 150, (255,255,255), "center", (int((h/100)*55)), screen)
            pygame.display.update() #needed, cause the main loop is interrupted
 
        elif screentype == "settings":
            ftp_info = picture if isinstance(picture, dict) else None
            status = args[0] if len(args) > 0 else ''
            busy = args[1] if len(args) > 1 else False
            self.settings_view.draw(screen, ftp_info, status, busy)
                       
        elif screentype == "show":
            # load picture
            if self.picture is None or self.picture_path != picture:
                self.logger.info("SHOW: load pic " + str(picture))
                try:
                    self.picture = pygame.image.load(picture)
                except Exception as exc:
                    self.logger.warning(f"SHOW: pygame.image.load failed ({exc}); using Pillow fallback")
                    with Image.open(picture) as pil_img:
                        rgb_img = pil_img.convert("RGB")
                        self.picture = pygame.image.fromstring(
                            rgb_img.tobytes(), rgb_img.size, rgb_img.mode)
                self.picture_path = picture
                self.pic_size = self.picture.get_rect().size
                if self.pic_size[1] <= 0 or h <= 0:
                    raise ValueError(f"Invalid picture or screen size: {self.pic_size}, h={h}")
                self.pic_format = self.pic_size[0]/self.pic_size[1]
                self.logger.debug(f"pic size: {self.pic_size}")
                target_h = max(1, int(h/100*70))
                target_w = max(1, int(target_h*self.pic_format))
                self.picture = pygame.transform.scale(self.picture, (target_w, target_h))
                self.pic_size = self.picture.get_rect().size
            font2 = pygame.font.Font(str(FONT_DIR / "Amatic-Bold.ttf"), 100)
            screen.fill((0,0,0))
            # picture
            screen.blit(self.picture, (int((self.w - self.pic_size[0]) / 2), 10))
            # arrow next pic
            screen.blit(self.pic_arrow_down_left, (200,h-150))
            # if network is connected
            if self.net.check_connection():
                screen.blit(self.pic_arrow_down, ((self.w//2)-(130/2),self.h-150))
                text_main = font2.render("Foto  runterladen",1,(255,255,255))
                screen.blit(text_main, ((self.w//2, int(self.h-260))))
            # text
            text_main = font2.render("Neues Foto aufnehmen",1,(255,255,255))
            screen.blit(text_main, ((20, int(h-260))))
            #show picture index
            if len(args) > 0 and self.config.get("show_picture_index", False):
                draw_text(f"Foto  {args[0]}  ", "Amatic-Bold.ttf", 60, (255,255,255), 1250, (int((h/100)*90)), screen)

        elif screentype == "upload":
            font = pygame.font.Font(str(FONT_DIR / "Amatic-Bold.ttf"), 150)
            screen.fill((0,0,0))
            screen.blit(self.pic_process, ((w-self.pic_process.get_width())/2, 200))
            txt_working = font.render("Bereite  QR-Code  für  download  vor",1,(255,255,255))
            screen.blit(txt_working, ((w-txt_working.get_width())//2, (int((h/100)*40)+txt_working.get_height())))
            pygame.display.update() #needed, cause the main loop is interrupted
                         
        elif screentype == "qr_download":
            self.logger.info("SHOW: qr download")
            font2 = pygame.font.Font(str(FONT_DIR / "Amatic-Bold.ttf"),90)
            pygame.draw.rect(screen,(0,0,0),Rect(0,0,w,h))
            # qr code
            qr_code = pygame.image.load(os.getcwd() + "/link.png")
            qr_code = pygame.transform.scale(qr_code, (300, 300))
            screen.blit(qr_code, ((w/2)-150, 120))
            # arrows
            screen.blit(self.pic_arrow_down_left, (200,h-150))
            # text
            text_main = font2.render("Neues Foto aufnehmen",1,(255,255,255))
            screen.blit(text_main, ((20, int(h-260))))
            text_main = font2.render("Den QR Code jetzt mit einer Handy App einscannen",1,(255,255,255))
            screen.blit(text_main, ((w/2)-(text_main.get_width()/2), 10))
            draw_text("Falls  Sie  keinen  QR-Code  Scanner  haben,  laden  Sie  einen  aus  dem  App  Store  ihres  Handys  herunter","Amatic-Bold.ttf",50,(255,255,255),"center", h/100*47,screen)
            draw_text("Der  QR-Code  muss  jetzt  eingescannt  werden  und  ist  später  nicht  mehr  verfügbar!","Amatic-Bold.ttf",50,(255,255,255),"center", h/100*52,screen)
            draw_text("Die  Bilder  sind  nur  einige  Tage  als  download  verfügbar  und  werden  dann  automatisch  gelöscht.","Amatic-Bold.ttf",50,(255,255,255),"center", h/100*57,screen)

        elif screentype == "error":
            font2 = pygame.font.Font(str(FONT_DIR / "Amatic-Bold.ttf"), 120)
            pygame.draw.rect(screen,(0,0,0),Rect(0,0,w,h))
            text_main = font2.render("OOPS,  etwas  lief  schief",1,(255,255,255))
            screen.blit(text_main, ((w-text_main.get_width())//2, (h-text_main.get_height())//2))

        elif screentype == "quit":
            font2 = pygame.font.Font(str(FONT_DIR / "Amatic-Bold.ttf"), 120)
            pygame.draw.rect(screen,(0,0,0),Rect(0,0,w,h))
            text_main = font2.render("Beende  Programm,  bitte  warten...",1,(255,255,255))
            screen.blit(text_main, ((w-text_main.get_width())//2, (h-text_main.get_height())//2))
            pygame.display.update() #needed, cause the main loop is quit

        elif screentype == "shutdown":
            font2 = pygame.font.Font(str(FONT_DIR / "Amatic-Bold.ttf"), 120)
            pygame.draw.rect(screen,(0,0,0),Rect(0,0,w,h))
            text_main = font2.render("Fahre  Fotobox  herunter,  bitte  warten  und  erst",1,(255,255,255))
            screen.blit(text_main, ((w-text_main.get_width())//2, ((h-text_main.get_height())/2)-100))
            text_main = font2.render("ausschalten  wenn  Monitor  im  Standby!",1,(255,255,255))
            screen.blit(text_main, ((w-text_main.get_width())//2, ((h-text_main.get_height())/2)+100))
            pygame.display.update() #needed, cause the main loop is quit            
            
        else:
            self.logger.warning("SHOW: an undefinded screen has been called!")
                  
