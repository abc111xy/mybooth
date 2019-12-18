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
  

