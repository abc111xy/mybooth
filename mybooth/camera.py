import os
import datetime
from subprocess import call
# check if lib gphoto2 exists
try:
      import gphoto2 as gp
except Exception as e:
      print("gphoto2 lib not found")
              
              
class cam_ctl(object):
    def __init__(self):
        ''' init gphoto2 and check camera 
        '''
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
                quit()
            else:
                print(f"CAM: Error: {e}")
                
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


    def take_picture(self):
        '''
        take photo and return path where picture is stored
        '''
        print('CAM: Capturing image')
        try:
            # take picture and get path on camera
            file_path = self.slr_camera.capture(gp.GP_CAPTURE_IMAGE)
            print(f'CAM: Camera file path: {file_path.folder}/{file_path.name}')

        except Exception as e:
            print (f"CAM: Take photo error: {e}")
            file_path = ""
        return file_path
    
    
    def copy_picture(self, store_to, file_path):
        '''
        Copy picture from camera to local path
        Return path where raw image is stored
        '''
        try:
            print (f"pic path on camera {file_path}")
            # date+time for picture file name
            pic_time = datetime.datetime.now()
            # check if date folder exists
            if not os.path.exists(store_to + pic_time.strftime("%d.%m.%y") + "/"):
                print(f"CAM: Copy picture: Create date folder for pictures")
                os.makedirs(store_to + pic_time.strftime("%d.%m.%y") + "/")
            target = store_to + pic_time.strftime("%d.%m.%y") + "/" + pic_time.strftime("%H-%M-%S") + ".jpg"
            print('CAM: Copying image to', target)
            camera_file = self.slr_camera.file_get(
                file_path.folder, file_path.name, gp.GP_FILE_TYPE_NORMAL)
            camera_file.save(target)
        except Exception as e:
            print (f"CAM: Copy error: {e}")
            target = ""
        return target
