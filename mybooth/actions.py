import pygame
import pygame.gfxdraw
from pygame.locals import*
import time
import os, random, math
from mybooth.display import draw_text


def load_sliced_sprites(w, h, filename):
    images = []
    master_image = pygame.image.load(os.path.join('./images',
    filename)).convert_alpha()
    master_image.set_colorkey((255,0,255))
    master_width, master_height = master_image.get_size()
    for i in range(int(master_width/w)):
        images.append(master_image.subsurface((i*w,0,w,h)))
    return images


class smoke(pygame.Rect):
    def __init__(self, location, imagefile, max_radius = 100, speed = 10, gravity = 10, nbr_of_particles = 10):
        self.width = 1
        self.height = 1
        self.image = imagefile
        self.rect = self.image.get_rect()
        self.rect.topleft = location
        self.max_radius = max_radius
        self.speed = speed
        self.gravity = gravity
        self.particles = []
        self.image = pygame.image.load(os.path.join('', imagefile)).convert_alpha()
        self.nbr_of_particles = nbr_of_particles
        for x in range(0,nbr_of_particles,1):
            pass

    def update(self, time_passed, screen):
        self.centery-=3    #You might want to increase or decrease this
        self.centerx += random.randint(-2, 2)#You might want to raise or lower this as well
        screen.blit(self.image, self.rect)

class particle(object):
    def __init__(self):
        self.speed
        self.direction
        self.imagefile
        self.gravity

    def update(self):
        pass

class SpriteAnimation(pygame.sprite.Sprite):
    def __init__(self, imagefile, img_w, img_h, initial_position, fps, loop=False):
        pygame.sprite.Sprite.__init__(self)
        self.act_frame = 0
        # create the images for the animation
        self.frames = load_sliced_sprites(img_w, img_h, imagefile)
        self.image = self.frames[0]
        self.rect = self.image.get_rect()
        self.rect.topleft = initial_position
        self.fps = fps
        self.change_time = 1.0/self.fps
        self.time = 0
        self.loop = loop
        
    def update(self, time_passed, screen):
        self.time += time_passed
        if self.time >= self.change_time:
            self.act_frame = (self.act_frame + 1) % len(self.frames)
            self.image = self.frames[self.act_frame]
            self.time = 0
        # on end of frames set status false
        if self.act_frame + 1 == len(self.frames) and not self.loop:
            screen.blit(self.image, self.rect)
            return False
        else:
            return True


class Countdown(object):
    def __init__(self, countdown_time, text_size, pos_w, pos_h, fps, screen):
        pygame.sprite.Sprite.__init__(self)
        self.act_frame = 0
        self.frames = []
        self.screen = screen
        # create the images for the animation
        for x in range(countdown_time,0,-1):
            self.frames.append(str(x))
        self.frames.append(" ")
        self.image = draw_text(self.frames[self.act_frame], "Amatic-Bold.ttf", 400, (255,255,255), pos_w, pos_h, self.screen)
        self.rect = self.image.get_rect()
        self.rect.topleft = (pos_w, pos_h)
        self.fps = fps
        self.change_time = 1.0/self.fps
        self.pos_h = pos_h
        self.pos_w = pos_w
        self.time = 0
        self.finished = False

            
    def update(self, time_passed, screen):
        self.time += time_passed            
        if self.time >= self.change_time:
            self.act_frame = (self.act_frame + 1) % len(self.frames)
            self.image = draw_text(self.frames[self.act_frame], "Amatic-Bold.ttf", 400, (255,255,255), self.pos_h, self.pos_w, self.screen)
            self.time = 0
            stop_angle = int(360 / ((len(self.frames)-1)/self.act_frame))
            pygame.gfxdraw.filled_circle(screen, int(screen.get_width()/2), 650, 100, (100,100,100))
            #pygame.gfxdraw.pie(screen, int(screen.get_width()/2), 650, 100, 0, stop_angle, (200,200,200))
            # Calculate the angle in degrees
            #angle = val*360/total

            # Start list of polygon points
            p = [(int(screen.get_width()/2), 650)]

            # Get points on arc
            for n in range(0,stop_angle):
                x = int(screen.get_width()/2) + int(100*math.cos(n*math.pi/180))
                y = 650+int(100*math.sin(n*math.pi/180))
                p.append((x, y))
            p.append((int(screen.get_width()/2), 650))

            # Draw pie segment
            if len(p) > 2:
                pygame.draw.polygon(screen, (200, 200, 200), p)
        # on end of frames set status false
        if self.act_frame + 1 == len(self.frames):
            screen.blit(self.image, self.rect)
            return False
        else:
            self.finished= True
            return True
 
        

