"""
Video Compression App - Main Entry Point
Minimal Kivy app for video compression using FFmpeg
"""

from kivy.app import App
from kivy.factory import Factory
from kivy.lang import Builder

# Load the KV file
Builder.load_file('vidcompress.kv')

class VideoCompressApp(App):
    def build(self):
        return Factory.VideoCompressWidget()

if __name__ == '__main__':
    VideoCompressApp().run()
