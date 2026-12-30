"""
Window, OpenGL context, keyboard and main loop, based on GLFW
"""
import os
import sys
import time
from typing import Callable, Optional, Tuple

if sys.platform.startswith('linux') and os.environ.get('PYOPENGL_PLATFORM') == 'glx':
    # GLX needs an X11 window. In a Wayland session pyGLFW would load its Wayland library,
    # so the variant has to be selected before the import.
    os.environ.setdefault('PYGLFW_LIBRARY_VARIANT', 'x11')

import glfw
import OpenGL.GL as gl

KEY_ESCAPE = glfw.KEY_ESCAPE
KEY_LEFT = glfw.KEY_LEFT
KEY_RIGHT = glfw.KEY_RIGHT

# The loop drops missed ticks when it is further behind than this, e.g. after the window was dragged
MAX_TICKS_BEHIND = 4


class Window:
    """
    Window with an OpenGL context that supports the fixed-function pipeline
    """

    def __init__(self, width: int, height: int, title: str):
        """
        Open the window and make its OpenGL context current
        :param width: Width of the window
        :param height: Height of the window
        :param title: Title of the window
        """
        if sys.platform.startswith('linux') and os.environ.get('PYOPENGL_PLATFORM') == 'glx':
            glfw.init_hint(glfw.PLATFORM, glfw.PLATFORM_X11)
        if not glfw.init():
            raise RuntimeError(f'Could not initialize GLFW: {self._last_error()}')

        self._window = self._create_window(width, height, title)
        if not self._window:
            error = self._last_error()
            glfw.terminate()
            raise RuntimeError(f'Could not open a window with OpenGL: {error}')

        glfw.make_context_current(self._window)
        glfw.swap_interval(1)
        glfw.set_framebuffer_size_callback(self._window, lambda _, w, h: gl.glViewport(0, 0, w, h))

    @staticmethod
    def _last_error() -> str:
        """
        Get description of the last GLFW error
        :return: Description of the error
        """
        code, description = glfw.get_error()
        if isinstance(description, bytes):
            description = description.decode('utf-8', 'replace')
        return f'{description} ({code})'

    @staticmethod
    def _create_window(width: int, height: int, title: str):
        """
        Create window with the first OpenGL version that the system supports
        :param width: Width of the window
        :param height: Height of the window
        :param title: Title of the window
        :return: GLFW window or None
        """
        # The renderer uses functions that were removed from the core profile. macOS has no
        # compatibility profile and offers these functions only up to OpenGL 2.1.
        versions: Tuple[Optional[Tuple[int, int]], ...]
        versions = ((2, 1),) if sys.platform == 'darwin' else ((3, 3), None)

        for version in versions:
            glfw.default_window_hints()
            glfw.window_hint(glfw.DOUBLEBUFFER, glfw.TRUE)
            glfw.window_hint(glfw.DEPTH_BITS, 24)
            glfw.window_hint(glfw.ALPHA_BITS, 0)
            glfw.window_hint(glfw.SCALE_TO_MONITOR, glfw.TRUE)
            if version is not None:
                glfw.window_hint(glfw.CONTEXT_VERSION_MAJOR, version[0])
                glfw.window_hint(glfw.CONTEXT_VERSION_MINOR, version[1])
                if version >= (3, 2):
                    glfw.window_hint(glfw.OPENGL_PROFILE, glfw.OPENGL_COMPAT_PROFILE)
            window = glfw.create_window(width, height, title, None, None)
            if window:
                return window
        return None

    @property
    def framebuffer_size(self) -> Tuple[int, int]:
        """
        Size of the drawing area in pixels. Larger than the window size on Retina displays.
        :return: Width and height
        """
        return glfw.get_framebuffer_size(self._window)

    def set_key_handler(self, handler: Callable[[int], None]) -> None:
        """
        Set function to call once for each key press, without key repeat
        :param handler: Function that receives the key code
        :return:
        """
        def on_key(_window, key, _scancode, action, _mods):
            if action == glfw.PRESS:
                handler(key)

        glfw.set_key_callback(self._window, on_key)

    def request_close(self) -> None:
        """
        Finish the main loop after the current tick
        :return:
        """
        glfw.set_window_should_close(self._window, True)

    def run(self, animate: Callable[[], None], render: Callable[[], None], ticks_per_second: int = 60) -> None:
        """
        Run the main loop until the window is closed.
        Each tick calls both functions exactly once, because rendering also advances the shader timers.
        :param animate: Function to perform one step of animation
        :param render: Function to draw one frame
        :param ticks_per_second: Speed of the animation, independent of faster displays
        :return:
        """
        tick = 1 / ticks_per_second
        next_tick = time.perf_counter()
        while not glfw.window_should_close(self._window):
            delay = next_tick - time.perf_counter()
            if delay > 0:
                time.sleep(delay)
            glfw.poll_events()
            animate()
            render()
            glfw.swap_buffers(self._window)

            next_tick += tick
            if time.perf_counter() - next_tick > MAX_TICKS_BEHIND * tick:
                next_tick = time.perf_counter()

    def close(self) -> None:
        """
        Destroy the window and its OpenGL context
        :return:
        """
        glfw.destroy_window(self._window)
        glfw.terminate()
