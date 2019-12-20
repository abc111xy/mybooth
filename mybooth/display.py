import os
import time
import pygame
from pygame.locals import*

     
class draw_hud(object):
    def __init__(self,screen, fpsClock):
        self.screen = screen
        self.s = None
        self.fpsClock = fpsClock
        w = pygame.display.Info().current_w
        self.s = pygame.Surface((w,20)).convert_alpha()
        #s = pygame.Surface((w, 20), SRCALPHA)  # the size of your rect
        #s.set_alpha(150)                # alpha level
        #s.fill((100,100,100))           # this fills the entire surface
        #pygame.draw.rect(s,(0,0,0,100),Rect(0,0,w,20))
    def update(self):
        self.s.fill((50,50,50,100))
        font = pygame.font.Font(None, 20)
        fps = font.render(str(int(self.fpsClock.get_fps())), True, pygame.Color('white'))
        self.s.blit(fps, (10, 0))    
        self.screen.blit(self.s, (0,0))    # (0,0) are the top-left coordinates

             
def show_screen(screen, screentype, picture=None, *args):
      w = pygame.display.Info().current_w
      h = pygame.display.Info().current_h
      if screentype == "init":
            print("initscreen:" + str(screen))
            font2 = pygame.font.Font("./fonts/Amatic-Bold.ttf", 120)
            pygame.draw.rect(screen,(0,0,0),Rect(0,0,w,h))
            arrow = pygame.image.load("/home/pi/mybooth/images/arrow_down_white.png")
            arrow = pygame.transform.scale(arrow, (200,200))
            screen.blit(arrow, ((w-200)/2,h-250))
            text_main = font2.render("Erstes  Testbild  aufnehmen",1,(255,255,255))
            screen.blit(text_main, ((w-text_main.get_width())//2, (h-text_main.get_height())//2))
            text_main = font2.render("und  Fotobox  +  Beleuchtung  einrichten",1,(255,255,255))
            screen.blit(text_main, ((w-text_main.get_width())//2, (h+text_main.get_height())//2))
            pygame.display.flip()
      elif screentype == "main":
            font2 = pygame.font.Font("./fonts/Amatic-Bold.ttf", 200, bold=True)
            pygame.draw.rect(screen,(0,0,0),Rect(0,0,w,h))
            arrow = pygame.image.load("/home/pi/mybooth/images/arrow_down_white.png")
            arrow = pygame.transform.scale(arrow, (130,130))
            screen.blit(arrow, ((w//2)-(130/2),h-150))
            text_main = font2.render("Foto  aufnehmen",1,(255,255,255))
            screen.blit(text_main, ((w-text_main.get_width())//2, (h-text_main.get_height())//2))
            pygame.display.flip()
      elif screentype == "countdown":
            pass
      elif screentype == "processing":
            font = pygame.font.Font("/home/pi/pibooth/pibooth/pibooth/fonts/Amatic-Bold.ttf", 200)
            pygame.draw.rect(screen,(0,0,0),Rect(0,0,w,h))
            background = pygame.image.load("/home/pi/mybooth/images/processing.png")
            background = pygame.transform.scale(background, (w,h))
            screen.blit(background, (0, 0))
            txt_working = font.render("Bearbeite  Bild",1,(255,255,255))
            screen.blit(txt_working, ((w-txt_working.get_width())//2, (int((h/100)*45)+txt_working.get_height())))
            pygame.display.flip()
      elif screentype == "show":
            print("SHOW: load pic " + str(picture))
            font2 = pygame.font.Font("/home/pi/pibooth/pibooth/pibooth/fonts/Amatic-Bold.ttf", 100)
            #pygame.draw.rect(screen,(0,0,0),Rect(0,0,w,h))
            screen.fill((0,0,0))
            # picture
            pic = pygame.image.load(picture)
            pic_size = pic.get_rect().size
            pic_format = pic_size[0]/pic_size[1]
            print(f"pic size: {pic_size}")
            pic = pygame.transform.scale(pic, (int(h/100*70*pic_format),int(h/100*70)))
            pic_size = pic.get_rect().size
            screen.blit(pic, (int((w - pic_size[0]) / 2), 10))
            # arrows
            arrow = pygame.image.load("/home/pi/mybooth/images/arrow_white.png")
            arrow = pygame.transform.scale(arrow, (130,130))
            screen.blit(arrow, (200,h-150))
            arrow = pygame.image.load("/home/pi/mybooth/images/arrow_down_white.png")
            arrow = pygame.transform.scale(arrow, (130,130))
            screen.blit(arrow, ((w//2)-(130/2),h-150))
            # text
            text_main = font2.render("Neues Foto aufnehmen",1,(255,255,255))
            screen.blit(text_main, ((20, int(h-260))))
            text_main = font2.render("Foto  runterladen",1,(255,255,255))
            screen.blit(text_main, ((w//2, int(h-260))))
            pygame.display.flip()

      elif screentype == "upload":
            font = pygame.font.Font("/home/pi/pibooth/pibooth/pibooth/fonts/Amatic-Bold.ttf", 150)
            pygame.draw.rect(screen,(0,0,0),Rect(0,0,w,h))
            background = pygame.image.load("/home/pi/mybooth/images/processing.png")
            background = pygame.transform.scale(background, (w,h))
            screen.blit(background, (0, 0))
            txt_working = font.render("Bereite  QR-Code  für  download  vor",1,(255,255,255))
            screen.blit(txt_working, ((w-txt_working.get_width())//2, (int((h/100)*60)+txt_working.get_height())))
            pygame.display.flip()
                        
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
            pygame.display.flip()
      elif screentype == "error":
            font2 = pygame.font.Font("./fonts/Amatic-Bold.ttf", 120, bold=True)
            pygame.draw.rect(screen,(0,0,0),Rect(0,0,w,h))
            text_main = font2.render("OOPS, etwas lief schief",1,(255,255,255))
            screen.blit(text_main, ((w-text_main.get_width())//2, (h-text_main.get_height())//2))
            pygame.display.flip()
      else:
            print("undefinded screen")
                  
