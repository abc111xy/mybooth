import os
import datetime
from subprocess import call

class cam(object):
    def __init__(self):
        ''' init gphoto2 and check camera 
        '''
        # check if lib gphoto2 exists
        try:
              import gphoto2 as gp
        except Exception as e:
              print("gphoto2 lib not found")

        # check if camera can be initialised
        try:
            self.slr_camera = gp.Camera()
            self.slr_camera.init()
        except Exception as e:
            if str(e) == "[-105] Unknown model":
                print("--------------------------------------------")
                print("CAMERA not found or camera is switched off !")
                print("Connect or switch on camera and start program again.")
                quit()
            else:
                print(f"CAM: Error: {e}")
                
        # detect camera
        if hasattr(gp, 'gp_camera_autodetect'):
            # gphoto2 version 2.5+
            cameras = slr_camera.check_result(slr_camera.gp_camera_autodetect())
        else:
            port_info_list = slr_camera.PortInfoList()
            port_info_list.load()
            abilities_list = slr_camera.CameraAbilitiesList()
            abilities_list.load()
            cameras = abilities_list.detect(port_info_list)
        n = 0
        for name, value in cameras:
            print('camera number', n)
            print('===============')
            print(name)
            print(value)
            print
            n += 1
              
              
    def take_picture(store_to):
        try:
              print ("CAM: Taking photo")
              #call(["gphoto2", "--auto-detect"])
              pic_time = datetime.datetime.now()
              if not os.path.exists(store_to + pic_time.strftime("%d.%m.%y") + "/"):
                    os.makedirs(store_to + pic_time.strftime("%d.%m.%y") + "/")
              pic_file = store_to + pic_time.strftime("%d.%m.%y") + "/" + pic_time.strftime("%H-%M-%S") + ".jpg"
              call(["gphoto2", "--capture-image-and-download","--filename",pic_file])
        except Exception as e:
              print (f"CAM: Error: Take photo (): {e}")
              pic_file = ""
        return pic_file


    def take_picture2(self, store_to):
        print('CAM: Capturing image')
        try:
            file_path = self.slr_camera.capture(slr_camera.GP_CAPTURE_IMAGE)
            print('CAM: Camera file path: {0}/{1}'.format(file_path.folder, file_path.name))
            pic_time = datetime.datetime.now()
            target = store_to + pic_time.strftime("%d.%m.%y") + "/" + pic_time.strftime("%H-%M-%S") + ".jpg"
            print('CAM: Copying image to', target)
            camera_file = self.slr_camera.file_get(
                file_path.folder, file_path.name, slr_camera.GP_FILE_TYPE_NORMAL)
            camera_file.save(target)
        except Exception as e:
            print (f"CAM: Error: {e}")
            target = ""
        return target
        
        #camera.exit()
