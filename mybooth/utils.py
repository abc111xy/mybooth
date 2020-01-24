import logging
import time
import os
import json
from threading import Thread
from urllib.request import Request, urlopen
import urllib.error


def read_config(path_to_config="config.json"):
    try:
        with open(path_to_config, 'r', encoding='utf-8') as f:
            config = json.load(f)
    except IOError:
        config = ""
    return config


def write_config(path_to_config, value):
    try:
        with open(path_to_config, 'w', encoding='utf-8') as fp:
            json.dump(value, fp, indent=4,)
    except IOError:
        return False
    return True
    

def path_to_usb_drive():
    usb_path="/media/pi/"
    # grab folders in usb_path
    dirs = os.listdir(usb_path)
    # if there are pathes, get the first one and return full path
    if len(dirs) > 0:
        return "/media/pi/" + dirs[0] + "/"
    else:
        return ""
        

def log_setup(log_level=logging.DEBUG):
    logger = logging.getLogger('mybooth')
    logger.setLevel(log_level)
    formatter = logging.Formatter('%(asctime)s [%(threadName)-12.12s] - %(name)s - %(levelname)s - %(message)s')
    
    # setting up file logging    
    fileHandler = logging.FileHandler('mybooth.log')
    fileHandler.setFormatter(formatter)
    logger.addHandler(fileHandler)

    # setting up console output
    consoleHandler = logging.StreamHandler()
    consoleHandler.setFormatter(formatter)
    logger.addHandler(consoleHandler)
    return logger
    

class net_ctl(object):
    '''
    Class for checking network states
    '''
    def __init__(self, logger, url, timeout):
        self.logger = logger
        self.old_status = False
        self.run = True
        self.connected = False
        self.net_thread = Thread(target=self.thread_check_connection, args=(url, timeout, 10))
        self.logger.info("Starting external thread for network is connected check...")
        self.net_thread.start()
  
        
    def check_connection(self):
        return self.connected
   
    
    def quit(self):
        self.logger.info("Quit signal send to external thread -check network connection-")
        self.run = False
        
        
    def thread_check_connection(self, url, max_time, wait_time):
        '''
        Function as external thread to check if raspi has connection to url 
        '''
        if self.run:
            self.logger.debug(f"External Thread for network check started under PID {os.getpid()}")
        while self.run:
            try:
                req = Request(url)
                urlopen(req, timeout=max_time)
                self.connected = True
            except urllib.error.HTTPError as e:
                #print(e.__dict__)
                self.connected = False
            except urllib.error.URLError as e:
                #print(e.__dict__)
                self.connected = False
            except TimeoutError as e:
                #print(e.__dict__)
                self.connected = False
            except Exception as e:
                self.logger.error(f"NET: Exception: {e}")
            time.sleep(wait_time)           # dont use sleep, it holds back the closing of the programm. rewrite with microseconds + 10000 <=
        else:
            self.logger.info("Ending thread -check network connection-")
