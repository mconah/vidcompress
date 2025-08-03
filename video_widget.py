"""
Video Compression Widget
Handles the main functionality for video compression
"""

import os
import subprocess
import threading
from pathlib import Path

from kivy.factory import Factory
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.filechooser import FileChooserIconView
from kivy.uix.popup import Popup
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.clock import Clock
from kivy.properties import BooleanProperty

class VideoCompressWidget(BoxLayout):
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.compression_thread = None
        self.is_compressing = False
    
    def can_compress(self):
        """Check if compression can start"""
        input_path = self.ids.input_path.text
        output_path = self.ids.output_path.text
        return (input_path and output_path and 
                os.path.exists(input_path) and 
                not self.is_compressing)
    
    def select_input_file(self):
        """Open file chooser for input video"""
        content = FileChooserIconView(
            filters=['*.mp4', '*.avi', '*.mov', '*.mkv', '*.wmv'],
            path=str(Path.home())
        )
        
        popup = Popup(
            title='Select Input Video',
            content=content,
            size_hint=(0.9, 0.9)
        )
        
        def on_selection(instance):
            if content.selection:
                self.ids.input_path.text = content.selection[0]
                # Auto-generate output path
                input_file = Path(content.selection[0])
                output_file = input_file.parent / f"{input_file.stem}_compressed{input_file.suffix}"
                self.ids.output_path.text = str(output_file)
            popup.dismiss()
        
        # Add select button
        select_btn = Button(text='Select', size_hint_y=None, height='48dp')
        select_btn.bind(on_press=lambda x: on_selection(content))
        
        box = BoxLayout(orientation='vertical')
        box.add_widget(content)
        box.add_widget(select_btn)
        
        popup.content = box
        popup.open()
    
    def select_output_file(self):
        """Open file chooser for output location"""
        content = FileChooserIconView(
            path=str(Path.home())
        )
        
        popup = Popup(
            title='Select Output Location',
            content=content,
            size_hint=(0.9, 0.9)
        )
        
        def on_selection(instance):
            if content.path:
                # Create output filename
                input_file = Path(self.ids.input_path.text) if self.ids.input_path.text else Path("video")
                output_file = Path(content.path) / f"{input_file.stem}_compressed.mp4"
                self.ids.output_path.text = str(output_file)
            popup.dismiss()
        
        # Add select button
        select_btn = Button(text='Select Folder', size_hint_y=None, height='48dp')
        select_btn.bind(on_press=lambda x: on_selection(content))
        
        box = BoxLayout(orientation='vertical')
        box.add_widget(content)
        box.add_widget(select_btn)
        
        popup.content = box
        popup.open()
    
    def get_ffmpeg_command(self, input_path, output_path, quality):
        """Generate FFmpeg command based on quality setting"""
        quality_settings = {
            'High': ['-crf', '18', '-preset', 'slow'],
            'Medium': ['-crf', '23', '-preset', 'medium'],
            'Low': ['-crf', '28', '-preset', 'fast']
        }
        
        base_cmd = ['ffmpeg', '-i', input_path, '-c:v', 'libx264', '-c:a', 'aac']
        quality_args = quality_settings.get(quality, quality_settings['Medium'])
        
        return base_cmd + quality_args + ['-y', output_path]
    
    def compress_video(self):
        """Start video compression in a separate thread"""
        if self.is_compressing:
            return
        
        input_path = self.ids.input_path.text
        output_path = self.ids.output_path.text
        quality = self.ids.quality_spinner.text
        
        if not input_path or not output_path:
            self.update_status("Please select input and output files")
            return
        
        if not os.path.exists(input_path):
            self.update_status("Input file does not exist")
            return
        
        # Start compression in background thread
        self.is_compressing = True
        self.ids.progress_bar.value = 0
        self.update_status("Starting compression...")
        
        self.compression_thread = threading.Thread(
            target=self._compress_worker,
            args=(input_path, output_path, quality)
        )
        self.compression_thread.daemon = True
        self.compression_thread.start()
    
    def _compress_worker(self, input_path, output_path, quality):
        """Worker function for video compression"""
        try:
            cmd = self.get_ffmpeg_command(input_path, output_path, quality)
            
            # Check if ffmpeg is available
            try:
                subprocess.run(['ffmpeg', '-version'], 
                             capture_output=True, check=True)
            except (subprocess.CalledProcessError, FileNotFoundError):
                Clock.schedule_once(
                    lambda dt: self.compression_error(
                        "FFmpeg not found. Please install FFmpeg first."
                    )
                )
                return
            
            # Start compression
            Clock.schedule_once(
                lambda dt: self.update_status("Compressing video...")
            )
            
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                universal_newlines=True
            )
            
            # Simple progress simulation (FFmpeg progress parsing is complex)
            for i in range(1, 101):
                if process.poll() is not None:
                    break
                Clock.schedule_once(
                    lambda dt, progress=i: self.update_progress(progress)
                )
                threading.Event().wait(0.1)  # Small delay
            
            # Wait for process to complete
            stdout, stderr = process.communicate()
            
            if process.returncode == 0:
                Clock.schedule_once(
                    lambda dt: self.compression_complete(output_path)
                )
            else:
                Clock.schedule_once(
                    lambda dt: self.compression_error(
                        f"Compression failed: {stderr[:100]}..."
                    )
                )
                
        except Exception as e:
            Clock.schedule_once(
                lambda dt: self.compression_error(f"Error: {str(e)}")
            )
    
    def update_progress(self, value):
        """Update progress bar"""
        self.ids.progress_bar.value = value
    
    def update_status(self, message):
        """Update status label"""
        self.ids.status_label.text = message
    
    def compression_complete(self, output_path):
        """Handle successful compression"""
        self.is_compressing = False
        self.ids.progress_bar.value = 100
        self.update_status(f"Compression complete! Saved to: {os.path.basename(output_path)}")
    
    def compression_error(self, error_msg):
        """Handle compression error"""
        self.is_compressing = False
        self.ids.progress_bar.value = 0
        self.update_status(f"Error: {error_msg}")
    
    def clear_all(self):
        """Clear all fields"""
        self.ids.input_path.text = ""
        self.ids.output_path.text = ""
        self.ids.progress_bar.value = 0
        self.ids.quality_spinner.text = "Medium"
        self.update_status("Ready")

# Register the widget with Factory
Factory.register('VideoCompressWidget', VideoCompressWidget)
