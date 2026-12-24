from pathlib import Path

from PIL import Image, ImageFont, ImageDraw
import piexif
import os
import datetime
from mybooth.utils import path_to_usb_drive


BASE_DIR = Path(__file__).resolve().parent.parent

      
def process_pic(path_to_pics, pic_file, logger, pic_nr, config):
    if not os.path.isfile(pic_file):
        logger.error("PROCESS: Error: Image file did not arrive from camera")
        return ""

    # company logo
    logo = Image.open(str(BASE_DIR / "images" / config.get('image_logo', 'logo.jpg')), 'r')
    logo_w, logo_h = logo.size
    logo = logo.convert("RGBA")
    datas = logo.getdata()
    newData = []
    for item in datas:
        if item[0] == 255 and item[1] == 255 and item[2] == 255:
            newData.append((255, 255, 255, 10))
        else:
            newData.append(item)
    logo.putdata(newData)
    
    # picture
    img = Image.open(pic_file, 'r')
    img_w, img_h = img.size
    
    # background
    background = Image.new('RGB', (img_w+100, img_h+330), (255, 255, 255))
    bg_w, bg_h = background.size
    
    # offset of picture on background 
    offset = ((bg_w - img_w) // 2, 50)
    background.paste(img, offset)
    
    # offset of logo on background 
    background.paste(logo, (config.get('image_logo_x', 2000),config.get('image_logo_y', 1960)))
    
    # add text
    draw = ImageDraw.Draw(background) 
    font = ImageFont.truetype(str(BASE_DIR / "fonts" / config.get('image_text_font', 'DancingScript-Bold.ttf')),
                              config.get('image_text_font_size', 100))
    draw.text((config.get('image_text_x', 800), config.get('image_text_y', 2050)),
              config.get('image_text', ''), font=font,
              fill=tuple(config.get('image_text_color', [179, 161, 85, 255])))
    pic_time = datetime.datetime.now()    
    
    # save to internal memory if no usb drive exists
    if path_to_usb_drive() == "":
        if not os.path.exists(path_to_pics + pic_time.strftime("%d.%m.%y") + "/"):
            os.makedirs(path_to_pics + pic_time.strftime("%d.%m.%y") + "/")
        if config.get("pic_save_filename_as_nr", False):
            pic_name_and_path = path_to_pics + pic_time.strftime("%d.%m.%y") + "/Prinsenhof-" + str(pic_nr) + ".jpg"
        else:
            pic_name_and_path = path_to_pics + pic_time.strftime("%d.%m.%y") + "/Prinsenhof-" + pic_time.strftime("%H%M%S") + ".jpg"
        logger.info("PROCESS: Pic: " + pic_name_and_path)
        background.save(pic_name_and_path, "JPEG", quality=85, optimize=True, progressive=True)
    else:
        if not os.path.exists(path_to_usb_drive() + pic_time.strftime("%d.%m.%y") + "/"):
            os.makedirs(path_to_usb_drive() + pic_time.strftime("%d.%m.%y") + "/")
        if config.get("pic_save_filename_as_nr", False):
            pic_name_and_path = path_to_usb_drive() + pic_time.strftime("%d.%m.%y") + "/Prinsenhof-" + str(pic_nr) + ".jpg"
        else:
            pic_name_and_path = path_to_usb_drive() + pic_time.strftime("%d.%m.%y") + "/Prinsenhof-" + pic_time.strftime("%H%M%S") + ".jpg"
        logger.info("PROCESS: Pic: " + pic_name_and_path)
        background.save(pic_name_and_path, "JPEG", quality=85, optimize=True, progressive=True)
    
    # write exif into file
    write_exif(pic_name_and_path, 0, "000", logger)
    return pic_name_and_path
      
      
def write_exif(filename, capture_nbr, pic_id, logger):
	"""Adding Exif data to image files
	"""
	try:
		im = Image.open(filename)
		exif_dict = piexif.load(filename)
		# process im and exif_dict...
		w, h = im.size
		exif_dict["0th"][piexif.ImageIFD.XResolution] = (w, 1)
		exif_dict["0th"][piexif.ImageIFD.YResolution] = (h, 1)
		exif_dict["0th"][piexif.ImageIFD.Model] = "Fotobox vom Prinsenhof"
		exif_dict["0th"][piexif.ImageIFD.Make] = "Prinsenhof"
		exif_dict["0th"][piexif.ImageIFD.Software] = "pibooth"
		exif_dict["0th"][piexif.ImageIFD.ImageDescription] = "Ein Foto aus der Fotobooth vom Prinsenhof in Porta Westfalica"
		exif_dict["0th"][piexif.ImageIFD.DocumentName] = "Fotobox Image"
		exif_dict["0th"][piexif.ImageIFD.Artist] = "bpw23"
		exif_dict["0th"][piexif.ImageIFD.HostComputer] = "www.prinsenhof.de"
		exif_dict["0th"][piexif.ImageIFD.ImageNumber] = capture_nbr
		exif_dict["0th"][piexif.ImageIFD.Copyright] = "www.prinsenhof.de"
		exif_dict["Exif"][piexif.ExifIFD.ImageUniqueID] = str(pic_id)
		exif_dict["Exif"][piexif.ExifIFD.CameraOwnerName] = "Prinsenhof"
		exif_dict["GPS"][piexif.GPSIFD.GPSLatitudeRef] = "N"
		exif_dict["GPS"][piexif.GPSIFD.GPSLongitudeRef] = "O"		
		#exif_dict["GPS"][piexif.ImageIFD.GPSLatitude] = ()
		#exif_dict["GPS"][piexif.ImageIFD.GPSLongitude] = ()	
		exif_bytes = piexif.dump(exif_dict)
		logger.info("EXIF: adding metadata to image file")
		im.save(filename, "jpeg", exif=exif_bytes)
	except Exception as e:
		#LOGGER.warning(f"EXIF: couldn't add exif informations to picture [{e}]")
		logger.warning(f"EXIF: couldn't add exif informations to picture [{e}]")
    
