# -*- coding: utf-8 -*-

import os
import time
import pygame
import shutil
from mybooth.display import show
from mybooth.actions import SpriteAnimation, Countdown
from mybooth.camera import cam_ctl
from mybooth.pic_utils import process_pic, write_exif
from mybooth.qr_upload import ftp_upload, gen_hash_filename, generate_qr_code
from mybooth.utils import log_setup, path_to_usb_drive, read_config, write_config


class StateMachine(object):
    def __init__(self, screen, path_to_pics, camera, net, logger, objects, object_areas, config):
        '''Constructor of StateMachine
          Keyword arguments:
          screen - The
        '''
        self.screen = screen
        self.path_to_pics = path_to_pics
        self.active_state = None
        self.pic_nr = 0
        self.last_pic = ""
        self.camera = camera
        self.show=show(net, camera, object_areas, logger, config)
        self.logger = logger
        self.objects = objects
        self.c_object = None
        self.config = config
        

    def activate(self, state):
        ''' Do what should happen when a state is activated 
        '''
        self.logger.info(f"STATE: Switching to {state}")
        if state == "init":
            self.active_state = "init"
            self.show.screen(self.screen, "init")
            
        elif state == "main":
            # allow user inputs from buttons
            pygame.event.set_allowed(pygame.USEREVENT)
            self.active_state = "main"
            # if no usb drive then only qr downloads are possible. Display a message about that
            if path_to_usb_drive() == "":
                self.show.screen(self.screen, "main", "", "onlyqr")
            else:
                self.show.screen(self.screen, "main", "")
            
        elif state == "take_photo":
            self.active_state = "take_photo"
            self.show.screen(self.screen, "take_photo")
            if self.camera._preview_compatible:
                self.objects.remove(self.camera)   # remove preview camera update from object list
            self.last_pic = self.camera.take_picture()
            if self.last_pic == "":
                self.activate("error")
            else:
                #read counter
                # if config["pic_save_filename_as_nr"]:
                counter = read_config('counter.json')
                self.pic_nr = counter['counter'] + 1
                write_config("counter.json",{"counter":self.pic_nr})
                #else:
                #   self.pic_nr+=1
                self.activate("processing")
            
        elif state == "processing":
            self.active_state = "processing"
            self.show.screen(self.screen, "processing", self.pic_nr)
            self.last_pic = self.camera.copy_picture(self.path_to_pics + "raw/", self.last_pic)
            if self.last_pic == "":
                self.logger.error("PROCESSING: Error: Could not copy picture from camera to mybooth")
                self.activate("error")
                return self.active_state
            else:
                self.last_pic = process_pic(self.path_to_pics + "complete/", self.last_pic, self.logger, self.pic_nr, self.config)
                self.activate("show_pic")
            
        elif state == "countdown":
            # from now on block user inputs from buttons
            pygame.event.set_blocked(pygame.USEREVENT)
            self.active_state = "countdown"
            if self.camera.preview():                               # open camera shutter for preview
                self.objects.append(self.camera)   # add preview camera update to object list
            self.show.screen(self.screen, "countdown")
            self.c_object = Countdown(self.config['wait_seconds_before_capture'], 500, 710, 350, 1, self.screen)
            self.objects.append(self.c_object)         # add countdown animation to animation object list

        elif state == "upload":  
            self.active_state = "upload"
            self.show.screen(self.screen, "upload")
            # create hashed name
            hashed_filename = gen_hash_filename(self.last_pic)
            self.logger.debug("UPLOAD: generating hash")
            # add exif to picture
            write_exif(self.last_pic, self.pic_nr, hashed_filename, self.logger)
            self.logger.debug("UPLOAD: adding exif")
            # generate upload file with hashed name
            shutil.copyfile(self.last_pic, os.getcwd() + "/" + hashed_filename)
            self.logger.debug("UPLOAD: copy filename to hashed upload name")
            # generate download qr code
            generate_qr_code("www.prinsenhof.de/~fotobox/"+hashed_filename,"./link.png")
            self.logger.debug("UPLOAD: generating qr-code")
            # upload picture
            if ftp_upload(os.getcwd() + "/" + hashed_filename,"",self.config['ftp_server'],self.config['ftp_user'],self.config['ftp_pwd']):
                # remove upload file    
                os.remove(os.getcwd() + "/" + hashed_filename)
                self.activate("qr_download")
            else:
                self.logger.error("FTP: upload error")
                # remove upload file    
                os.remove(os.getcwd() + "/" + hashed_filename)
                self.activate("main")
              
        elif state == "qr_download":
            self.active_state = "qr_download"
            self.show.screen(self.screen, "qr_download")
            
        elif state == "show_pic":
            self.active_state = "show_pic"
            self.show.screen(self.screen, "show", self.last_pic, self.pic_nr)
            # now allow user inputs from buttons
            pygame.event.set_allowed(pygame.USEREVENT)
            
        elif state == "settings":
            self.active_state = "settings"
            self.show.screen(self.screen, "settings")
            
        elif state == "error":
            self.active_state = "error"
            self.show.screen(self.screen, "error")
            time.sleep(4)
            self.activate("main")
            self.logger.error("ERROR: showing error screen")
            
        elif state == "quit":
            self.active_state = "quit"
            self.show.screen(self.screen, "quit")
  
        elif state == "shutdown":
            self.active_state = "shutdown"
            self.show.screen(self.screen, "shutdown")
            
        return self.active_state
        
        
    def update(self):
        '''Update screen backgrounds of states
        '''
        if self.active_state == "show_pic":
            self.show.screen(self.screen, "show", self.last_pic, self.pic_nr)
        elif self.active_state == "init":
            self.show.screen(self.screen, "init")
        elif self.active_state == "main":
            # if modus nur qr download
            self.show.screen(self.screen, "main", "", "onlyqr")
            #self.show.screen(self.screen, "main")
        elif self.active_state == "upload":
            self.show.screen(self.screen, "upload")
        elif self.active_state == "countdown":
            #self.show.screen(self.screen, "countdown")
            #wait until countdown has finished
            if not self.c_object in self.objects:
                self.activate("take_photo")
        elif self.active_state == "qr_download":
            self.show.screen(self.screen, "qr_download")
        else:
            pass
        
