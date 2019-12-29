#! /etc/python

''' ZUM STARTEN OBEN DEN PAPIERFLIEGER ANKLICKEN !!!!
'''

import pygame
import sys
import time
from pygame.locals import*
import datetime
import os
import json
import logging
import subprocess
from pathlib import Path
from mybooth.control import init_gpio
from mybooth.qr_upload import gen_hash_filename, generate_qr_code, ftp_upload 
from mybooth.pic_utils import write_exif, process_pic
from mybooth.states import StateMachine
from mybooth.camera import cam_ctl
from mybooth.display import show, draw_hud
from mybooth.actions import SpriteAnimation, Countdown
from mybooth.utils import net_ctl, log_setup
    
# init values
objects = []
object_areas = []

# set logging
logger = log_setup()
logger.info('Starting mybooth ----------------------------------------------')

# start network check
netctl = net_ctl(logger)

# init pygame
pygame.init()
pygame.font.init()

#loadconfig()
set_debug = False
path_to_pics = str(Path.home()) + "/Pictures/fotobox/"

#init GPIO handling
init_gpio()

#init camera
camera = cam_ctl(logger)

# set framerate setting
FPS = 60                        #frames per second setting
fpsClock = pygame.time.Clock()
      
# set pygame screen mode
logger.info('SCREEN: setting up screen')
w = pygame.display.Info().current_w
h = pygame.display.Info().current_h
size = w, h
screen = pygame.display.set_mode((size))# ,pygame.FULLSCREEN)
pygame.display.set_caption('mybooth - a simple python photobooth app')

# start state machine and show first screen
sm=StateMachine(screen,path_to_pics, camera, netctl, logger, objects, object_areas)
sm.activate("init")

# init overlay info bar
hud = draw_hud(screen,fpsClock, sm, netctl, camera, object_areas) 

if set_debug:      
    logger.debug(f"Display info: {pygame.display.Info()}")
    logger.debug(f"Display modes: {pygame.display.list_modes()}")

# main loop
run = True
shutdown = False

while run:
    object_areas = []
    for event in pygame.event.get():
        m_pos_x = pygame.mouse.get_pos()[0]
        m_pos_y = pygame.mouse.get_pos()[1]
        if set_debug: 
            pass              # in debug log every new event
            #logger.debug("EVENTS:" + str(event))
 
        if event.type == pygame.KEYDOWN:
            # debug mode on/off
            if event.key == pygame.K_d:
                if set_debug:
                    set_debug = False
                    pygame.mouse.set_visible(False)
                else:
                    set_debug = True
                    pygame.mouse.set_visible(True)
            
            # fullscreen toggle
            if event.key == pygame.K_f:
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
                
            if event.key == pygame.K_SPACE:
                pos = pygame.mouse.get_pos()
                # hier bomb in animation list hinzufügen
                o = smoke((pos[0]-50, pos[1]-50), "particle.png" , 100, 10, 9)
                objects.append(o)

        # if any mouse button is pressed
        if event.type == pygame.MOUSEBUTTONDOWN:
            # if the left button is pressed
            if event.button == 1:
                pos = pygame.mouse.get_pos()
                # hier bomb in animation list hinzufügen
                o = SpriteAnimation("expl.png", 100, 100, (pos[0]-50, pos[1]-50), 50)
                objects.append(o)

            # if the middle button is pressed
            elif event.button == 2:
                pass

            # if the right button is pressed
            elif event.button == 3:
                # hier countdown in animation list hinzufügen
                o = Countdown(3, 500, w/2-20, 100, 1, screen)
                objects.append(o.update())

            # if the wheel is turned forward
            elif event.button == 4:
                pos = pygame.mouse.get_pos()
                # hier bomb in animation list hinzufügen
                o = SpriteAnimation("expl.png", 100, 100, (pos[0]-50, pos[1]-50), 50, True)
                objects.append(o)

            # if the wheel is turned back
            elif event.button == 5:
                pos = pygame.mouse.get_pos()
                # hier bomb in animation list hinzufügen
                o = SpriteAnimation("hourglass.png", 72, 115, (pos[0]-50, pos[1]-50), 4, True)
                objects.append(o)

        # if any mouse button is released
        if event.type == pygame.MOUSEBUTTONUP:
            # if the left button is released
            if event.button == 1:
                if set_debug == True and (m_pos_x >= 10) and (m_pos_x <= 50) and (m_pos_y >= 5) and (m_pos_y <= 45):
                    run = False
                    shutdown = True

            # if the middle button is released
            elif event.button == 2:
                pass

            # if the right button is released
            elif event.button == 3:
                pass

            # if the wheel stops turning forward
            elif event.button == 4:
                pass

            # if the wheel stops turning back
            elif event.button == 5:
                print (f"obj_areas: {object_areas}")

        # Keyboard quit
        if (event.type == pygame.QUIT) or (event.type == KEYDOWN and event.key == K_ESCAPE): # or (event.type==USEREVENT and event.button==18):
            run = False  
            
        # Hardware button events
        if ((sm.active_state == "show_pic" or sm.active_state == "qr_download") and event.type==USEREVENT and event.button==22):
            sm.activate("main")    
                          
        if (sm.active_state == "show_pic" and netctl.check_connection() and event.type==USEREVENT and event.button==16):
            sm.activate("upload")  
                           
        if (sm.active_state == "main") and ((event.type == KEYDOWN and event.key == K_RETURN) or (event.type==USEREVENT and event.button==16)):
            sm.activate("countdown")
        
        if (sm.active_state == "init") and ((event.type == KEYDOWN and event.key == K_RETURN) or (event.type==USEREVENT and event.button==16)):
            sm.activate("countdown")
            pygame.mouse.set_visible(False)
     
    #update background screen depending on state
    sm.update()
        
    # set/get framerate
    time_passed = fpsClock.tick() / 1000.0

    # display objects in list 
    for o in objects:
        status = o.update(time_passed, screen)
        if status == False:
            # if animation has finished delete object from animation list
            objects.remove(o)
            
    # show hud in debug mode
    if set_debug or sm.active_state == "init":
        hud.update()
        
    # refresh display
    if len(object_areas) > 0:
        print("ja")
        pygame.display.update(object_areas)
        
    else:
        pygame.display.update()
    
            
# exit
if shutdown:
    sm.activate("shutdown")
    time.sleep(5)
else:
    sm.activate("quit")
    
netctl.quit()
#GPIO.cleanup() # Clean up
logger.info("mybooth quit --------------------------------------------------")

if shutdown:
    #subprocess.call(["sudo poweroff"])
    os.system("sudo shutdown -P now");
    print("Fahre die Fotobox runter. Bitte mit dem ausschlaten warten bis der Bildschirm sich abschaltet!") 
else:
    sys.exit()


   
            

