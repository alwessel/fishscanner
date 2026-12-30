"""
Web page for sending fish photos from a phone to the photos folder.

Started by run.sh together with FishScanner. Only saves photos with all four corner markers.
The password is generated at every start and printed in the terminal.
Environment variables:
    PHOTOS_PATH      folder for the photos (default: ./photos)
    UPLOAD_PORT      port of the web page (default: 8000)
"""
import base64
import binascii
import hmac
import io
import ipaddress
import os
import secrets
import socket
import sys
import time
from datetime import datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Lock, Timer

# Small files can contain huge images that need several GB of memory. OpenCV reads the limit on import.
MAX_IMAGE_PIXELS = 100_000_000  # Same as in main_ocean.py
os.environ['OPENCV_IO_MAX_IMAGE_PIXELS'] = str(MAX_IMAGE_PIXELS)

import cv2
import numpy as np
from pillow_heif import register_heif_opener
from PIL import Image

from engine.simplescanner import SimpleScanner

register_heif_opener()
Image.MAX_IMAGE_PIXELS = MAX_IMAGE_PIXELS // 2  # Pillow rejects images with more than twice this value

PHOTOS_PATH = os.environ.get('PHOTOS_PATH', './photos')
PORT = int(os.environ.get('UPLOAD_PORT', '8000'))
USER = 'fishscanner'
PASSWORD = f'{secrets.randbelow(10 ** 6):06d}'
MAX_FAILED_LOGINS = 10  # Wrong passwords per device until it is locked out
LOCKOUT_SECONDS = 300
MAX_CONNECTIONS = 32  # At the same time, from all devices
MAX_CONNECTIONS_PER_DEVICE = 8
REQUEST_SECONDS = 120  # Maximum duration of one request
MAX_BYTES = 10 * 1024 * 1024  # Maximum size of one photo
MAX_PHOTOS = 100  # Maximum number of photos in the folder, including those not uploaded here
PHOTO_EXTENSIONS = ('.jpg', '.heic', '.png')  # Same as in main_ocean.py
FOLDER_FULL = f'The ocean is full, there are already {MAX_PHOTOS} photos'

save_lock = Lock()  # Parallel uploads must not exceed MAX_PHOTOS
scan_lock = Lock()  # Decoded photos are large, check one at a time
login_lock = Lock()
failed_logins = {}  # IP address -> (number of wrong passwords, time of the last one)

PAGE = '''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Aquarium</title>
<style>
  body { margin: 0; min-height: 100vh; box-sizing: border-box; padding: 32px 20px;
         font: 18px/1.5 system-ui, sans-serif; color: #fff;
         background: linear-gradient(#0b7fab, #04293f) fixed; }
  main { max-width: 420px; margin: 0 auto; }
  h1 { margin: 0 0 8px; font-size: 30px; }
  label { display: block; margin-top: 16px; padding: 20px; border-radius: 14px;
          text-align: center; font-weight: 600; background: #ffd166; color: #04293f; }
  label.second { background: #fff; }
  label:focus-within { outline: 3px solid #fff; outline-offset: 3px; }
  input { position: absolute; opacity: 0; width: 1px; height: 1px; }
  ul { list-style: none; margin: 24px 0 0; padding: 0; }
  li { padding: 10px 0; border-top: 1px solid #ffffff40; overflow-wrap: anywhere; }
</style>
</head>
<body>
<main>
  <h1>Send a fish</h1>
  <p>Lay the paper flat. All four corner markers have to be in the photo.</p>
  <label>Take a photo<input type="file" accept="image/*" capture="environment"></label>
  <label class="second">Choose photos<input type="file" accept="image/*" multiple></label>
  <ul id="status" aria-live="polite"></ul>
</main>
<script>
const list = document.getElementById('status');
async function send(file) {
  const item = document.createElement('li');
  list.prepend(item);
  item.textContent = file.name + ': sending ...';
  try {
    if (file.size > MAX_BYTES) throw new Error('The photo is larger than 10 MB');
    const response = await fetch('/upload', {
      method: 'POST', headers: {'X-Aquarium': '1'}, body: file
    });
    const text = await response.text();
    if (!response.ok) throw new Error(text);
    item.textContent = '\\u2713 ' + file.name + ': sent, your fish appears in a few seconds';
  } catch (error) {
    item.textContent = '\\u2717 ' + file.name + ': ' + error.message;
  }
}
for (const input of document.querySelectorAll('input')) {
  input.addEventListener('change', async () => {
    const files = [...input.files];
    input.value = '';
    for (const file of files) await send(file);
  });
}
</script>
</body>
</html>
'''.replace('MAX_BYTES', str(MAX_BYTES))


def detect_extension(data: bytes) -> str | None:
    """
    Detect the image format from the content, independent of the file name
    :param data: Content of the file
    :return: File extension or None if FishScanner does not support the format
    """
    if data.startswith(b'\xff\xd8\xff'):
        return '.jpg'
    if data.startswith(b'\x89PNG\r\n\x1a\n'):
        return '.png'
    if data[:2] == b'\0\0' and data[4:8] == b'ftyp' and data[8:12] in (b'heic', b'heix', b'heim', b'heis', b'mif1', b'msf1'):
        return '.heic'
    return None


def has_markers(data: bytes, extension: str) -> bool:
    """
    Check if FishScanner can find the four corner markers in the photo
    :param data: Content of the file
    :param extension: File extension with dot
    :return: True if all markers are found. Raises an exception if the image cannot be read
    """
    with scan_lock:
        if extension == '.heic':
            frame = np.array(Image.open(io.BytesIO(data), formats=['HEIF']).convert('RGB'))
        else:
            frame = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
            if frame is None:
                raise ValueError('Image cannot be decoded')
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        try:
            SimpleScanner().scan(frame)
        except ValueError:
            return False
        return True


def is_folder_full() -> bool:
    """
    :return: True if the folder contains the maximum number of photos
    """
    count = sum(name.lower().endswith(PHOTO_EXTENSIONS) for name in os.listdir(PHOTOS_PATH))
    return count >= MAX_PHOTOS


def save_photo(data: bytes, extension: str) -> str | None:
    """
    Save the photo under a new name. The file is created with its final name, because
    FishScanner reacts to new files but not to renamed ones.
    :param data: Content of the file
    :param extension: File extension with dot
    :return: Name of the created file or None if the folder is full
    """
    name = datetime.now().strftime('upload_%Y%m%d_%H%M%S_%f') + extension
    path = os.path.join(PHOTOS_PATH, name)
    with save_lock:
        if is_folder_full():
            return None
        with open(path, 'xb') as file:
            try:
                file.write(data)
            except OSError:
                os.remove(path)
                raise
    return name


class UploadServer(ThreadingHTTPServer):
    """
    HTTP server with a limited number of connections. Stops when run.sh is gone.
    """
    def __init__(self, *args):
        super().__init__(*args)
        self.connections = {}  # IP address -> number of open connections
        self.connections_lock = Lock()
        self.parent = os.getppid()

    def verify_request(self, request, client_address) -> bool:
        with self.connections_lock:
            count = self.connections.get(client_address[0], 0)
            if count >= MAX_CONNECTIONS_PER_DEVICE or sum(self.connections.values()) >= MAX_CONNECTIONS:
                return False
            self.connections[client_address[0]] = count + 1
        return True

    def process_request_thread(self, request, client_address) -> None:
        # Ends requests that are sent extremely slowly
        timer = Timer(REQUEST_SECONDS, self.abort, [request])
        timer.daemon = True
        timer.start()
        try:
            super().process_request_thread(request, client_address)
        finally:
            timer.cancel()
            with self.connections_lock:
                self.connections[client_address[0]] -= 1
                if not self.connections[client_address[0]]:
                    del self.connections[client_address[0]]

    @staticmethod
    def abort(request: socket.socket) -> None:
        try:
            request.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass  # Already closed

    def service_actions(self) -> None:
        # Called regularly by serve_forever
        if os.getppid() != self.parent:
            sys.exit()

    def handle_error(self, request, client_address) -> None:
        # Closed connections are normal, for example when the phone leaves the Wi-Fi
        if not isinstance(sys.exception(), (ConnectionError, TimeoutError)):
            super().handle_error(request, client_address)


class UploadHandler(BaseHTTPRequestHandler):
    timeout = 30  # Seconds without data until a connection is closed

    def has_valid_credentials(self) -> bool:
        scheme, _, value = self.headers.get('Authorization', '').partition(' ')
        if scheme.lower() != 'basic':
            return False
        try:
            user, _, password = base64.b64decode(value, validate=True).partition(b':')
        except (binascii.Error, ValueError):
            return False
        # Phones like to start the user name with a capital letter
        return user.strip().lower() == USER.encode() and hmac.compare_digest(password.strip(), PASSWORD.encode())

    def has_valid_host(self) -> bool:
        """
        Only accept addresses of the local network. Otherwise, another website could use its own
        domain name for the address of this computer and access the page (DNS rebinding).
        """
        host = self.headers.get('Host', '').rpartition(':')[0] or self.headers.get('Host', '')
        host = host.lower()
        if host in ('localhost', socket.gethostname().lower()) or host.endswith('.local'):
            return True
        try:
            ipaddress.IPv4Address(host)
            return True
        except ValueError:
            return False

    def check_login(self) -> bool:
        """
        Check the login and send the reply if it is not valid
        :return: True if the request may continue
        """
        if not self.has_valid_host():
            self.reply(HTTPStatus.MISDIRECTED_REQUEST, 'Please use the address shown in the terminal')
            return False
        address = self.client_address[0]
        with login_lock:
            count, last = failed_logins.get(address, (0, 0.0))
            if count and time.monotonic() - last > LOCKOUT_SECONDS:
                del failed_logins[address]
                count = 0
            locked = count >= MAX_FAILED_LOGINS
            valid = not locked and self.has_valid_credentials()
            if valid:
                failed_logins.pop(address, None)
            # The first request of a browser has no login, this is not a wrong password
            elif not locked and 'Authorization' in self.headers:
                failed_logins[address] = (count + 1, time.monotonic())
        if locked:
            self.reply(HTTPStatus.TOO_MANY_REQUESTS, 'Too many wrong passwords, try again in 5 minutes')
        elif not valid:
            self.reply(HTTPStatus.UNAUTHORIZED, 'Login required')
        return valid

    def reply(self, status: HTTPStatus, text: str, content_type: str = 'text/plain') -> None:
        body = text.encode()
        self.send_response(status)
        if status == HTTPStatus.UNAUTHORIZED:
            self.send_header('WWW-Authenticate', 'Basic realm="Aquarium", charset="UTF-8"')
        self.send_header('Content-Type', f'{content_type}; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def discard_body(self, length: int) -> None:
        """
        Skip data the browser is still sending. Closing the connection right away can make
        the browser show a network error instead of the reply.
        :param length: Size of the body
        """
        end = time.monotonic() + 3
        while length > 0 and time.monotonic() < end:
            chunk = self.rfile.read1(min(length, 65536))
            if not chunk:
                break
            length -= len(chunk)

    def do_GET(self) -> None:
        if not self.check_login():
            return
        if self.path == '/':
            self.reply(HTTPStatus.OK, PAGE, 'text/html')
        else:
            self.reply(HTTPStatus.NOT_FOUND, 'Not found')

    def do_POST(self) -> None:
        if not self.check_login():
            return
        if self.path != '/upload':
            self.reply(HTTPStatus.NOT_FOUND, 'Not found')
            return
        # Other websites cannot send this header, so they cannot use the saved login of the browser
        if self.headers.get('X-Aquarium') != '1':
            self.reply(HTTPStatus.FORBIDDEN, 'Please use the upload page')
            return
        length = self.headers.get('Content-Length', '')
        if not (length.isascii() and length.isdigit()):
            self.reply(HTTPStatus.LENGTH_REQUIRED, 'The size of the photo is missing')
            return
        if len(length) > 10 or int(length) > MAX_BYTES:
            self.reply(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, 'The photo is larger than 10 MB')
            return

        # Reject before the photo is transferred
        if is_folder_full():
            self.reply(HTTPStatus.INSUFFICIENT_STORAGE, FOLDER_FULL)
            self.discard_body(int(length))
            return

        data = self.rfile.read(int(length))
        if len(data) != int(length):
            self.reply(HTTPStatus.BAD_REQUEST, 'The photo was not transferred completely')
            return
        extension = detect_extension(data)
        if extension is None:
            self.reply(HTTPStatus.UNSUPPORTED_MEDIA_TYPE, 'Only JPG, PNG and HEIC photos are supported')
            return
        try:
            markers_found = has_markers(data, extension)
        except Exception as e:
            print(f'Rejected photo, it cannot be read: {e}')
            self.reply(HTTPStatus.UNSUPPORTED_MEDIA_TYPE, 'The photo cannot be read')
            return
        if not markers_found:
            print('Rejected photo, corner markers not found')
            self.reply(HTTPStatus.UNPROCESSABLE_ENTITY,
                       'Corner markers not found. Please take the photo again: all four black squares '
                       'have to be visible, sharp and without shadows')
            return
        try:
            name = save_photo(data, extension)
        except OSError as e:
            print(f'Error saving uploaded photo: {e}')
            self.reply(HTTPStatus.INTERNAL_SERVER_ERROR, 'The photo could not be saved')
            return
        if name is None:
            self.reply(HTTPStatus.INSUFFICIENT_STORAGE, FOLDER_FULL)
            return
        print(f'Received photo: {name}')
        self.reply(HTTPStatus.CREATED, name)

    def log_message(self, format: str, *args) -> None:
        pass  # Only received photos and errors are printed


def get_local_ip() -> str:
    """
    :return: Address of this computer in the local network
    """
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            # Selects the network interface, UDP connect does not send any data
            s.connect(('192.0.2.1', 9))
            return s.getsockname()[0]
        except OSError:
            return socket.gethostname()


def main() -> None:
    try:
        server = UploadServer(('0.0.0.0', PORT), UploadHandler)
    except OSError as e:
        sys.exit(f'Upload page not available, port {PORT} cannot be opened: {e}')
    print('Upload page for your phone:')
    print(f'  Address:   http://{get_local_ip()}:{PORT}')
    print(f'  User name: {USER}')
    print(f'  Password:  {PASSWORD}')
    with server:
        server.serve_forever()


if __name__ == '__main__':
    main()
