import pygame
from pygame.locals import*
import time

def action(screen, action, *args):
    if action == "countdown":
        downtime = args[0]
        w = pygame.display.Info().current_w
        h = pygame.display.Info().current_h
        for x in range(downtime,-1,-1):
            font = pygame.font.Font("/home/pi/pibooth/pibooth/pibooth/fonts/Amatic-Bold.ttf", 500, bold=True)
            pygame.draw.rect(screen,(0,0,0),Rect(0,0,w,h))
            background = pygame.image.load("/home/pi/mybooth/images/capture.png")
            background = pygame.transform.scale(background, (w,h))
            screen.blit(background, (0, 0))
            if x == 0:
                  countdown_number = font.render("Lächeln",1,(255,255,255))
                  screen.blit(countdown_number, ((w-countdown_number.get_width())//2, (h-countdown_number.get_height()-100)//2))
                  pygame.display.flip()
            else:
                  countdown_number = font.render(str(x),1,(255,255,255))
                  screen.blit(countdown_number, ((w-countdown_number.get_width())//2, (h-countdown_number.get_height()-100)//2))
                  pygame.display.flip()
                  time.sleep(1)
                  
                  
class animations(object):
    def __init__(self):
        self.animation_types = [countdown]
        self.actual_animations = []
       
    def start(self, animation_type, *args):
        pass
       
    def update():
        for ani in self.actual_animations:
            print (f"Updating animation {ani}")
            
            

class countdown(object):
    def __init__(self, countdown_time, screen):
        self.secreen = screen
        self.start_time = time.time()
        
    def update(self):
        countdown_number = font.render(str(x),1,(255,255,255))
            screen.blit(countdown_number, ((w-countdown_number.get_width())//2, (h-countdown_number.get_height()-100)//2))
            
            downtime = args[0]
            # if the counter is not set, a new countdown starts
            if self.counter == -1:
                self.counter = downtime
                self.countdown_start_time = time.time()
                
            # only every second 
            if countdown_start_time + 1 <= time.time():
                self.counter -= 1
 
            if (time.time()+downtime) <= time.time():
                self.counter = 0
                
            font = pygame.font.Font("/home/pi/pibooth/pibooth/pibooth/fonts/Amatic-Bold.ttf", 500, bold=True)
            screen.fill((0,0,0))
            screen.blit(self.pic_capture_background, (0, 0))
            if self.counter == 0:
                  countdown_number = font.render("Lächeln",1,(255,255,255))
                  screen.blit(countdown_number, ((w-countdown_number.get_width())//2, (h-countdown_number.get_height()-100)//2))
                  pygame.display.flip()
                  self.countdown_start_time = 0
                  self.counter = -1
                  return True
            else:
                  countdown_number = font.render(str(x),1,(255,255,255))
                  screen.blit(countdown_number, ((w-countdown_number.get_width())//2, (h-countdown_number.get_height()-100)//2))
                  pygame.display.flip()
                  time.sleep(1)
                  return False

        return status
        

