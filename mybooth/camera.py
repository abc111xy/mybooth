import os
import io
import datetime
from subprocess import call
import pygame
from PIL import Image, ImageFilter

# check if lib gphoto2 exists
try:
      import gphoto2 as gp
except Exception as e:
      #logger.error("gphoto2 lib not found")
      print("ERROR: gphoto2 lib not found -> no photos can be taken!")
              
              
class cam_ctl(object):
    ''' init gphoto2 and check camera 
    '''
    IMAGE_EFFECTS = [u'none',
                     u'blur',
                     u'contour',
                     u'detail',
                     u'edge_enhance',
                     u'edge_enhance_more',
                     u'emboss',
                     u'find_edges',
                     u'smooth',
                     u'smooth_more',
                     u'sharpen']
                     
    def __init__(self, logger):
        self.logger = logger
        self._preview_compatible = None
        self.image = None               # used for preview updates
        self.rect = None                # used for preview updates
        
        callback_obj = gp.check_result(gp.use_python_logging())
         
        # check if camera can be initialised
        try:
            self.slr_camera = gp.Camera()
            self.slr_camera.init()
        except Exception as e:
            if str(e) == "[-105] Unknown model":
                print("--------------------------------------------")
                print("CAMERA not found or camera is switched off !")
                print("Connect or switch on camera and start program again.")
                print("Press Ctrl+C to close!")
                self.logger.error("CAM: Camera not found")              
                quit()
            elif str(e) == "[-53] Could not claim the USB device":
                print("--------------------------------------------")
                print("CAMERA seems to be in use by another programm!")
                print("Close the other programm and restart mybooth")
                print("Press Ctrl+C to close!")
                self.logger.error("CAM: Could not claim the USB device")              
                quit()
            else:
                print(f"CAM: {e}")
                self.logger.error(f"CAM: {e}")
                
        # detect camera
        if hasattr(gp, 'gp_camera_autodetect'):
            # gphoto2 version 2.5+
            cameras = gp.check_result(gp.gp_camera_autodetect())
        else:
            port_info_list = gp.PortInfoList()
            port_info_list.load()
            abilities_list = gp.CameraAbilitiesList()
            abilities_list.load()
            cameras = abilities_list.detect(port_info_list)
        n = 1
        for name, value in cameras:
            print('camera number', n)
            print('===============')
            print(name)
            print(value)
            print
            n += 1
            
        # check if camera is preview compatible
        try:
            self.get_config_value('actions', 'viewfinder')
            self._preview_compatible = True
            print ("CAMERA: preview compatible")
        except ValueError:
            self.logger.warning("The connected DSLR camera is not compatible with preview")
            self._preview_compatible = False
            print ("CAMERA: not preview compatible")

    def cam_connected_check(self):
            error = gp.gp_camera_init(self.slr_camera)
            if error >= gp.GP_OK:
                return True
            if error != gp.GP_ERROR_MODEL_NOT_FOUND:
                # some other error we can't handle here
                raise gp.GPhoto2Error(error)
                return False

    def storage(self):
        storage_info = self.slr_camera.get_storageinfo()
        si = storage_info[0]
        #print('Camera has %.1f%% free space' % (100.0 * float(si.freekbytes) / float(si.capacitykbytes)))
        return si.freekbytes/1024, si.capacitykbytes/1024
        
    def take_picture(self):
        '''
        take photo and return path where picture is stored
        '''
        self.logger.info('CAM: Capturing image')
        if self._preview_compatible:
            self.set_config_value('actions', 'viewfinder', 0)

        #effect = str(effect).lower()
        #if effect not in self.IMAGE_EFFECTS:
        #    raise ValueError("Invalid capture effect '{}' (choose among {})".format(effect, self.IMAGE_EFFECTS))

        try:
            # take picture and get path on camera
            file_path = self.slr_camera.capture(gp.GP_CAPTURE_IMAGE)
            #self._captures[filename] = (self._cam.capture(gp.GP_CAPTURE_IMAGE), effect)
            self.logger.debug(f'CAM: Camera file path: {file_path.folder}/{file_path.name}')

        except Exception as e:
            self.logger.error(f"CAM: Take photo error: {e}")
            if str(e)[:6]== "[-110]":
                self.logger.error("CAM: Got no camera focus")
            file_path = ""
        return file_path
    
    
    def copy_picture(self, store_to, file_path):
        '''
        Copy picture from camera to local path
        Return path where raw image is stored
        '''
        try:
            self.logger.debug(f"pic path on camera {file_path}")
            # date+time for picture file name
            pic_time = datetime.datetime.now()
            # check if date folder exists
            if not os.path.exists(store_to + pic_time.strftime("%d.%m.%y") + "/"):
                self.logger.info(f"CAM: Copy picture: Create date folder for pictures")
                os.makedirs(store_to + pic_time.strftime("%d.%m.%y") + "/")
            target = store_to + pic_time.strftime("%d.%m.%y") + "/" + pic_time.strftime("%H-%M-%S") + ".jpg"
            self.logger.debug(f'CAM: Copying image to {target}')
            camera_file = self.slr_camera.file_get(
                file_path.folder, file_path.name, gp.GP_FILE_TYPE_NORMAL)
            camera_file.save(target)
            # after download delete image on camera
            
        except Exception as e:
            self.logger.error(f"CAM: Copy error: {e}")
            target = ""
            
        #logging.debug('** camera delete')
        #retval = gp.gp_camera_file_delete(self.camera, 
        #                cam_path.folder, cam_path.name, context)
        #if retval != GP_OK:
        #    logging.error('delete error')
        #else:
        #    logging.debug("delete complete")
        #gp.gp_file_unref(cam_file)
        return target
    
    
    def _get_preview_image(self):
        """Capture a new preview image.
        """
        #rect = self.get_rect()
        if self._preview_compatible:
            cam_file = self.slr_camera.capture_preview()
            image = Image.open(io.BytesIO(cam_file.get_data_and_size()))
            img_w, img_h = image.size
            img_format = img_w / img_h
            image = image.resize((int(img_w / 1.3), int(img_h / 1.3)))
            image = image.transpose(Image.FLIP_LEFT_RIGHT)
        else:
            image = Image.new('RGB', (rect.width, rect.height), color=(0, 0, 0))
        return pygame.image.fromstring(image.tobytes(), image.size, image.mode)
        
    def preview(self):
        """Start preview.
        """
        if self._preview_compatible:
            self.set_config_value('actions', 'viewfinder', 1)
            return True
        else:
            return False
            
    def update(self, time_passed, screen):
        """Update preview.
        """
        self.image = self._get_preview_image()
        img_width = self.image.get_size()[0]
        img_height = self.image.get_size()[1]
        screen_width = screen.get_size()[0]
        screen_height = screen.get_size()[1]
        self.rect = pygame.Rect(((screen_width-img_width)/2,20),(img_width, img_height)) 
        screen.blit(self.image, self.rect)
            
   
    def set_config_value(self, section, option, value):
        """Set camera configuration. This method don't send the updated
        configuration to the camera (avoid connection flooding if several
        values have to be changed)
        """
        try:
            #LOGGER.debug('Setting option %s/%s=%s', section, option, value)
            config = self.slr_camera.get_config()
            child = config.get_child_by_name(section).get_child_by_name(option)
            if child.get_type() == gp.GP_WIDGET_RADIO:
                choices = [c for c in child.get_choices()]
            else:
                choices = None
            data_type = type(child.get_value())
            value = data_type(value)  # Cast value
            if choices and value not in choices:
                self.logger.warning("Invalid value '%s' for option %s (possible choices: %s), trying to set it anyway", value, option, choices)
            child.set_value(value)
            self.slr_camera.set_config(config)
        except gp.GPhoto2Error as ex:
            self.logger.warning('Unsupported option %s/%s=%s (%s), configure your DSLR manually', section, option, value, ex)

                 
    def get_config_value(self, section, option):
        """Get camera configuration option.
        """
        try:
            config = self.slr_camera.get_config()
            child = config.get_child_by_name(section).get_child_by_name(option)
            value = child.get_value()
            #LOGGER.debug('Getting option %s/%s=%s', section, option, value)
            return value
        except gp.GPhoto2Error:
            raise ValueError('Unknown option {}/{}'.format(section, option))
