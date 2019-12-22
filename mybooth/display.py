import os
import time
import pygame
from pygame.locals import*
from mybooth.utils import net_ctl


def load_image(filename, w, h): 
    '''Load images with scaling and converting alpha
    '''       
    image = pygame.image.load(os.getcwd() + "/images/" + filename).convert_alpha()
    image = pygame.transform.scale(image, (w,h))
    return image


class draw_hud(object):
    def __init__(self,screen, fpsClock, State_Machine, net):
        self.screen = screen
        self.s = None
        self.fpsClock = fpsClock
        self.w = pygame.display.Info().current_w
        self.s = pygame.Surface((self.w,50)).convert_alpha()
        self.State_Machine = State_Machine
        self.net = net
        self.pic_camera = load_image("camera.png", 40, 40)
        self.pic_camera_search = load_image("camera_search.png", 40, 40)
        self.pic_wlan_connected = load_image("wlan_connected.png", 40, 40)
        self.pic_wlan_disconnected = load_image("wlan_disconnected.png", 40, 40)
        self.pic_usb_connected = load_image("usb_connected.png", 40, 40)
        self.pic_usb_disconnected = load_image("usb_disconnected.png", 40, 40)
        
        
    def update(self):
        self.s.fill((254,245,223,125))
        font = pygame.font.Font(None, 40)
        fps = font.render(str(int(self.fpsClock.get_fps())) + " fps", True, pygame.Color('black'))
        self.s.blit(fps, (10, 10))    
        what_state = font.render("State: " + str(self.State_Machine.active_state), True, pygame.Color('black'))
        self.s.blit(what_state, (200, 10)) 
        if self.net.check_connection:
            net_state = self.pic_wlan_connected
        else:
            net_state = self.pic_wlan_disconnected
        #net_state = font.render("Internet: " + str(self.net.check_connection()), True, pygame.Color('white'))
        self.s.blit(net_state, (self.w-55, 5)) 
        camera_state = self.pic_camera_search 
        self.s.blit(camera_state, (self.w-110, 5))
        usb_state = self.pic_usb_connected  
        self.s.blit(usb_state, (self.w-165, 5))    
        self.screen.blit(self.s, (0,0))    # (0,0) are the top-left coordinates

             
class show(object):
    def __init__(self, net):
        self.picture = None     # actual picture to show on screen 
        self.net = net
        self.w = pygame.display.Info().current_w
        self.h = pygame.display.Info().current_h
        # load images
        self.pic_arrow_down_left = pygame.image.load("/home/pi/mybooth/images/arrow_white.png")
        self.pic_arrow_down_left = pygame.transform.scale(self.pic_arrow_down_left, (130,130))
        self.pic_arrow_down = pygame.image.load("/home/pi/mybooth/images/arrow_down_white.png")
        self.pic_arrow_down = pygame.transform.scale(self.pic_arrow_down, (130,130))
        self.pic_process = pygame.image.load("/home/pi/mybooth/images/processing.png")
        #self.pic_process = pygame.transform.scale(self.pic_process, (self.w,self.pic_process.get_height()))
        self.picture = None
        self.pic_size = (0,0)
        self.pic_format = 0
        
        
    def screen(self, screen, screentype, picture=None, *args):
        w = pygame.display.Info().current_w
        h = pygame.display.Info().current_h
        if screentype == "init":
            print("initscreen:" + str(screen))
            font2 = pygame.font.Font("./fonts/Amatic-Bold.ttf", 120)
            pygame.draw.rect(screen,(0,0,0),Rect(0,0,w,h))
            screen.blit(self.pic_arrow_down, ((w-200)/2,h-250))
            text_main = font2.render("Erstes  Testbild  aufnehmen",1,(255,255,255))
            screen.blit(text_main, ((w-text_main.get_width())//2, (h-text_main.get_height())//2))
            text_main = font2.render("und  Fotobox  +  Beleuchtung  einrichten",1,(255,255,255))
            screen.blit(text_main, ((w-text_main.get_width())//2, (h+text_main.get_height())//2))
            
        elif screentype == "main":
            self.picture = None
            font2 = pygame.font.Font("./fonts/Amatic-Bold.ttf", 200, bold=True)
            pygame.draw.rect(screen,(0,0,0),Rect(0,0,w,h))
            arrow = pygame.image.load("/home/pi/mybooth/images/arrow_down_white.png")
            arrow = pygame.transform.scale(arrow, (130,130))
            screen.blit(arrow, ((w//2)-(130/2),h-150))
            text_main = font2.render("Foto  aufnehmen",1,(255,255,255))
            screen.blit(text_main, ((w-text_main.get_width())//2, (h-text_main.get_height())//2))
        elif screentype == "countdown":
            pass
            
        elif screentype == "processing":
            font = pygame.font.Font("/home/pi/pibooth/pibooth/pibooth/fonts/Amatic-Bold.ttf", 200)
            screen.fill((0,0,0))
            screen.blit(self.pic_process, (0, 0))
            txt_working = font.render("Bearbeite  Bild",1,(255,255,255))
            screen.blit(txt_working, ((w-txt_working.get_width())//2, (int((h/100)*45)+txt_working.get_height())))
            pygame.display.update() #needed, cause the main loop is interrupted
            
        elif screentype == "show":
            # load picture
            if self.picture == None:
                print("SHOW: load pic " + str(picture))
                self.picture = pygame.image.load(picture)
                self.pic_size = self.picture.get_rect().size
                self.pic_format = self.pic_size[0]/self.pic_size[1]
                print(f"pic size: {self.pic_size}")
                self.picture = pygame.transform.scale(self.picture, (int(h/100*70*self.pic_format),int(h/100*70)))
                self.pic_size = self.picture.get_rect().size
            font2 = pygame.font.Font("/home/pi/pibooth/pibooth/pibooth/fonts/Amatic-Bold.ttf", 100)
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


        elif screentype == "upload":
            font = pygame.font.Font("/home/pi/pibooth/pibooth/pibooth/fonts/Amatic-Bold.ttf", 150)
            screen.fill((0,0,0))
            screen.blit(self.pic_process, (0, 0))
            txt_working = font.render("Bereite  QR-Code  für  download  vor",1,(255,255,255))
            screen.blit(txt_working, ((w-txt_working.get_width())//2, (int((h/100)*60)+txt_working.get_height())))
            pygame.display.update() #needed, cause the main loop is interrupted
                        
        elif screentype == "qr_download":
            print("SHOW: qr download")
            font2 = pygame.font.Font("/home/pi/pibooth/pibooth/pibooth/fonts/Amatic-Bold.ttf",90)
            pygame.draw.rect(screen,(0,0,0),Rect(0,0,w,h))
            # qr code
            qr_code = pygame.image.load(os.getcwd() + "/link.png")
            qr_code = pygame.transform.scale(qr_code, (300, 300))
            screen.blit(qr_code, ((w/2)-150, 120))
            # arrows
            arrow = pygame.image.load("/home/pi/mybooth/images/arrow_white.png")
            arrow = pygame.transform.scale(arrow, (130,130))
            screen.blit(arrow, (200,h-150))
            # text
            text_main = font2.render("Neues Foto aufnehmen",1,(255,255,255))
            screen.blit(text_main, ((20, int(h-260))))
            text_main = font2.render("Den QR Code mit einer Handy App einscannen",1,(255,255,255))
            screen.blit(text_main, ((w/2)-(text_main.get_width()/2), 10))
            text_main = font2.render("Nutzen Sie dazu eine QR Code App aus dem App Store",1,(255,255,255))
            screen.blit(text_main, ((w/2)-(text_main.get_width()/2), h/100*45))
            text_main = font2.render("ihres Handys",1,(255,255,255))
            screen.blit(text_main, ((w/2)-(text_main.get_width()/2), h/100*55))

        elif screentype == "error":
            font2 = pygame.font.Font("./fonts/Amatic-Bold.ttf", 120, bold=True)
            pygame.draw.rect(screen,(0,0,0),Rect(0,0,w,h))
            text_main = font2.render("OOPS, etwas lief schief",1,(255,255,255))
            screen.blit(text_main, ((w-text_main.get_width())//2, (h-text_main.get_height())//2))


        elif screentype == "quit":
            font2 = pygame.font.Font("./fonts/Amatic-Bold.ttf", 120, bold=True)
            pygame.draw.rect(screen,(0,0,0),Rect(0,0,w,h))
            text_main = font2.render("Beende Programm, bitte warten...",1,(255,255,255))
            screen.blit(text_main, ((w-text_main.get_width())//2, (h-text_main.get_height())//2))
            pygame.display.update() #needed, cause the main loop is quit
            
            
        else:
            print("undefinded screen")
                  
