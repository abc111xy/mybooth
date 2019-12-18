import os
import datetime
from subprocess import call

class cam():
      def __init__(self):
            try:
                  import gphoto2 as gp
            except Exception as e:
                  print("gphoto2 lib not found")
                  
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
