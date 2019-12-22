#! /etc/python

import pygame
import sys
import time
from pygame.locals import*
import datetime
import os
import json
import logging
from pathlib import Path
from mybooth.control import init_gpio
from mybooth.qr_upload import gen_hash_filename, generate_qr_code, ftp_upload 
from mybooth.pic_utils import write_exif, process_pic
from mybooth.states import StateMachine
from mybooth.camera import cam_ctl
from mybooth.display import show, draw_hud
from mybooth.actions import action
from mybooth.utils import net_ctl, log_setup
      
# init values
set_debug = False

# set logging
logger = log_setup()
logger.info('Starting mybooth ----------------------------------------------')

# start network check
netctl = net_ctl()

# init pygame
pygame.init()
pygame.font.init()

#loadconfig()
path_to_pics = str(Path.home()) + "/Pictures/fotobox/"

#init GPIO handling
init_gpio()

#init camera
camera = cam_ctl()

# set framerate setting
FPS = 40                        #frames per second setting
fpsClock = pygame.time.Clock()
      
# set pygame screen mode
w = pygame.display.Info().current_w
h = pygame.display.Info().current_h
size = w, h
screen = pygame.display.set_mode((size))# ,pygame.FULLSCREEN)
pygame.display.set_caption('mybooth - a simple python photobooth app')
pygame.mouse.set_visible(False)

# start state machine and show first screen
sm=StateMachine(screen,path_to_pics, camera, netctl, logger)
sm.activate("init")

# init overlay info bar
hud = draw_hud(screen,fpsClock, sm, netctl) 

if set_debug:      
    logger.debug(f"Display info: {pygame.display.Info()}")
    logger.debug(f"Display modes: {pygame.display.list_modes()}")

# main loop
run = True
while run:
    for event in pygame.event.get():
        if set_debug:               # in debug log every new event
            print("EVENTS:" + str(event))
 
        if (event.type == pygame.QUIT) or (event.type == KEYDOWN and event.key == K_ESCAPE) or (event.type==USEREVENT and event.button==18):
            run = False   
            
        if event.type == KEYDOWN and event.key == K_f:
            pygame.display.toggle_fullscreen()
            w = pygame.display.Info().current_w
            h = pygame.display.Info().current_h
            w_w, h_w = pygame.display.get_surface().get_size()
            # compare screen and surface sizes to get fullscreen or window mode
            #logger.debug(f"Display info: {pygame.display.get_window_size()}") <- work @ pygame 2.0
            if w == w_w:            # does not work, better check window size
                pygame.mouse.set_visible(False)
            else:
                pygame.mouse.set_visible(True)
 
        if ((sm.active_state == "show_pic" or sm.active_state == "qr_download") and event.type==USEREVENT and event.button==22):
            sm.activate("main")    
                          
        if (sm.active_state == "show_pic" and netctl.check_connection() and event.type==USEREVENT and event.button==16):
            sm.activate("upload")  
                           
        if (sm.active_state == "main" or sm.active_state == "init") and ((event.type == KEYDOWN and event.key == K_RETURN) or (event.type==USEREVENT and event.button==16)):
            sm.activate("countdown")
     
    #update screen depending on state
    sm.update()
    
    # show hud in debug mode
    if set_debug or sm.active_state == "init":
        hud.update()
        
    # refresh display
    #pygame.display.flip()
    pygame.display.update()
    
    # set framerate
    fpsClock.tick(FPS)
            
# exit
sm.activate("quit")
netctl.quit()
#GPIO.cleanup() # Clean up
logger.info("mybooth quit --------------------------------------------------")
sys.exit()

