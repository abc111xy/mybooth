import logging
import time
import os
import json
import subprocess
from threading import Event, Thread
from urllib.request import Request, urlopen
import urllib.error


def read_config(path_to_config="config.json"):
    try:
        with open(path_to_config, 'r', encoding='utf-8') as f:
            config = json.load(f)
    except (IOError, json.JSONDecodeError, UnicodeError):
        config = ""
    return config


def write_config(path_to_config, value):
    try:
        with open(path_to_config, 'w', encoding='utf-8') as fp:
            json.dump(value, fp, indent=4,)
    except IOError:
        return False
    return True
    

def _is_writable_dir(path):
    if not os.path.isdir(path):
        return False
    if hasattr(os, 'statvfs') and hasattr(os, 'ST_RDONLY'):
        try:
            if os.statvfs(path).f_flag & os.ST_RDONLY:
                return False
        except OSError:
            return False
    return os.access(path, os.W_OK | os.X_OK)


def path_to_usb_drive():
    user = os.environ.get('USER') or os.environ.get('LOGNAME') or 'pi'
    usb_paths = (f'/media/{user}/', '/media/pi/', f'/run/media/{user}/')
    for usb_path in usb_paths:
        if not os.path.isdir(usb_path):
            continue
        try:
            dirs = [name for name in os.listdir(usb_path)
                    if os.path.isdir(os.path.join(usb_path, name))]
        except OSError:
            continue
        for name in sorted(dirs):
            candidate = os.path.join(usb_path, name)
            if _is_writable_dir(candidate):
                return candidate + "/"
    return ""
        

def get_wifi_ssid():
    """Return the active wireless SSID, or an empty string if unavailable."""
    commands = (
        ['iwgetid', '-r'],
        ['nmcli', '-t', '-f', 'ACTIVE,SSID', 'dev', 'wifi'],
    )
    for index, command in enumerate(commands):
        try:
            result = subprocess.run(command, capture_output=True, text=True,
                                    timeout=1, check=False)
        except (OSError, subprocess.SubprocessError, UnicodeError):
            continue
        if result.returncode != 0:
            continue
        if index == 0:
            ssid = result.stdout.strip()
            if ssid:
                return ssid
        else:
            for line in result.stdout.splitlines():
                if line.startswith('yes:'):
                    ssid = line.split(':', 1)[1].strip()
                    if ssid:
                        return ssid
    return ''


def log_setup(log_level=logging.DEBUG):
    logger = logging.getLogger('mybooth')
    logger.setLevel(log_level)
    formatter = logging.Formatter('%(asctime)s [%(threadName)-12.12s] - %(name)s - %(levelname)s - %(message)s')
    
    # setting up file logging    
    if not logger.handlers:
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
        self.stop_event = Event()
        self.net_thread = Thread(target=self.thread_check_connection, args=(url, timeout, 10),
                                 daemon=True)
        self.logger.info("Starting external thread for network is connected check...")
        self.net_thread.start()
  
        
    def check_connection(self):
        return self.connected
   
    
    def quit(self):
        self.logger.info("Quit signal send to external thread -check network connection-")
        self.run = False
        self.stop_event.set()
        self.net_thread.join(timeout=1)

    def thread_check_connection(self, url, max_time, wait_time):
        '''
        Function as external thread to check if raspi has connection to url 
        '''
        if self.run:
            self.logger.debug(f"External Thread for network check started under PID {os.getpid()}")
        while self.run:
            try:
                req = Request(url)
                with urlopen(req, timeout=max_time):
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
            self.stop_event.wait(wait_time)
        else:
            self.logger.info("Ending thread -check network connection-")
