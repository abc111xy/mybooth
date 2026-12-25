import os
import time
from pathlib import Path

import pygame
from pygame.locals import*
from mybooth.utils import net_ctl, path_to_usb_drive, get_wifi_ssid
from mybooth.camera import cam_ctl
from mybooth.settings import SettingsView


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
        self.wlan_rect = pygame.Rect(self.w - 55, 5, 40, 40)
        self.wifi_text = ''
        self.wifi_until = 0

    def show_wifi(self):
        ssid = get_wifi_ssid()
        self.wifi_text = 'WLAN: ' + ssid if ssid else 'Kein WLAN verbunden'
        self.wifi_until = time.monotonic() + 5

    def update(self):
        self.s.fill((254,245,223)) #,125))
        draw_text(str(int(self.fpsClock.get_fps())) + " fps","", 30, (0,0,0), 270, 5, self.s)
        draw_text("STATE: " + str(self.State_Machine.active_state),"", 30, (0,0,0), 270, 30, self.s)
        draw_text(f"Pictures taken: {self.State_Machine.pic_nr}","", 30, (0,0,0), 600, 10, self.s)
        draw_text("Cam Mem Free/Capacity:", "", 30, (0, 0, 0), 900, 5, self.s)
        storage = self.camera.storage_info
        if storage is None:
            storage_text = "--/-- MB"
        else:
            storage_text = f"{int(storage[0])}/{int(storage[1])} MB"
        draw_text(storage_text, "", 30, (0, 0, 0), 1000, 30, self.s)
        draw_text(f"Mouse x: {pygame.mouse.get_pos()[0]}","", 30, (0,0,0), 430, 5, self.s)
        draw_text(f"Mouse y: {pygame.mouse.get_pos()[1]}","", 30, (0,0,0), 430, 30, self.s)
        # network state
        if self.net.check_connection():
            self.object_areas.append(blit_image("wlan_connected.png", self.s, self.w-55, 5, 40, 40)) 
        else:
            self.object_areas.append(blit_image("wlan_disconnected.png", self.s, self.w-55, 5, 40, 40))    
        camera_state = self.pic_camera 
        self.s.blit(camera_state, (self.w-110, 5))
        if path_to_usb_drive() == "":
            usb_state = self.pic_usb_disconnected  
        else:
            usb_state = self.pic_usb_connected  
        self.s.blit(usb_state, (self.w-165, 5))
        self.s.blit(self.pic_shutdown, (10, 5))
        pygame.draw.rect(self.s, (220, 210, 190), self.settings_rect)
        self.s.blit(self.pic_settings, (60, 5))
        draw_text("Einstellungen", "", 22, (0, 0, 0), 108, 12, self.s)
        #self.s.convert_alpha()
        self.screen.blit(self.s, (0,0))    # (0,0) are the top-left coordinates
        if time.monotonic() < self.wifi_until:
            notice_width = min(700, self.w - 40)
            notice = pygame.Rect((self.w - notice_width) // 2, 60, notice_width, 70)
            pygame.draw.rect(self.screen, (30, 30, 30), notice)
            pygame.draw.rect(self.screen, (254, 245, 223), notice, 2)
            draw_text(self.wifi_text[:70], "", 28, (255, 255, 255),
                      notice.x + 20, notice.y + 20, self.screen)

             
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
            font2 = pygame.font.Font(str(FONT_DIR / "Amatic-Bold.ttf"), 200, bold=True)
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
                self.picture = pygame.image.load(picture)
                self.picture_path = picture
                self.pic_size = self.picture.get_rect().size
                self.pic_format = self.pic_size[0]/self.pic_size[1]
                self.logger.debug(f"pic size: {self.pic_size}")
                self.picture = pygame.transform.scale(self.picture, (int(h/100*70*self.pic_format),int(h/100*70)))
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
            font2 = pygame.font.Font(str(FONT_DIR / "Amatic-Bold.ttf"), 120, bold=True)
            pygame.draw.rect(screen,(0,0,0),Rect(0,0,w,h))
            text_main = font2.render("OOPS,  etwas  lief  schief",1,(255,255,255))
            screen.blit(text_main, ((w-text_main.get_width())//2, (h-text_main.get_height())//2))

        elif screentype == "quit":
            font2 = pygame.font.Font(str(FONT_DIR / "Amatic-Bold.ttf"), 120, bold=True)
            pygame.draw.rect(screen,(0,0,0),Rect(0,0,w,h))
            text_main = font2.render("Beende  Programm,  bitte  warten...",1,(255,255,255))
            screen.blit(text_main, ((w-text_main.get_width())//2, (h-text_main.get_height())//2))
            pygame.display.update() #needed, cause the main loop is quit

        elif screentype == "shutdown":
            font2 = pygame.font.Font(str(FONT_DIR / "Amatic-Bold.ttf"), 120, bold=True)
            pygame.draw.rect(screen,(0,0,0),Rect(0,0,w,h))
            text_main = font2.render("Fahre  Fotobox  herunter,  bitte  warten  und  erst",1,(255,255,255))
            screen.blit(text_main, ((w-text_main.get_width())//2, ((h-text_main.get_height())/2)-100))
            text_main = font2.render("ausschalten  wenn  Monitor  im  Standby!",1,(255,255,255))
            screen.blit(text_main, ((w-text_main.get_width())//2, ((h-text_main.get_height())/2)+100))
            pygame.display.update() #needed, cause the main loop is quit            
            
        else:
            self.logger.warning("SHOW: an undefinded screen has been called!")
                  
