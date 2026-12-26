"""Camera stand-in for development systems without Raspberry Pi hardware."""

import datetime
import os

from PIL import Image, ImageDraw

from mybooth.worker import CameraWorker


class DemoCamera:
    """Provide the camera interface without accessing USB or gphoto2."""

    def __init__(self, logger, config=None):
        self.logger = logger
        self.config = config or {}
        self.executor = CameraWorker(thread_name_prefix='demo-camera')
        self.storage_info = (0, 0)
        self.image = None
        self.rect = None
        self._preview_active = False
        self.logger.warning('CAM: Demo mode active; no physical camera is used')

    def cam_connected_check(self):
        return True

    def storage(self):
        return self.storage_info

    def focus(self):
        return True

    def preview(self):
        return False

    def stop_preview(self):
        self._preview_active = False

    def update(self, time_passed, screen):
        return None

    def take_picture(self):
        return 'demo.jpg'

    def copy_picture(self, store_to, file_path):
        try:
            now = datetime.datetime.now()
            date_folder = os.path.normpath(os.path.join(store_to, now.strftime('%d.%m.%y')))
            os.makedirs(date_folder, exist_ok=True)
            target = os.path.normpath(os.path.join(date_folder, now.strftime('%H-%M-%S') + '.jpg'))
            image = Image.new('RGB', (1280, 720), (45, 85, 150))
            draw = ImageDraw.Draw(image)
            draw.text((50, 50), 'mybooth DEMO', fill=(255, 255, 255))
            image.save(target, 'JPEG')
            return target
        except Exception as exc:
            self.logger.error(f'CAM: Could not create demo picture: {exc}')
            return ''

    def close(self):
        self.executor.shutdown(wait=False, cancel_futures=True)
