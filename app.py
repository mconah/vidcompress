"""
Video Compression Application
A Flask-based web application for compressing videos with quality control
"""

import os
import threading
import time
import uuid
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
import cv2
import numpy as np
from flask import Flask, render_template, request, jsonify, send_file
from werkzeug.utils import secure_filename
import json

app = Flask(__name__)
app.config['SECRET_KEY'] = 'video-compression-app-2025'
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['OUTPUT_FOLDER'] = 'outputs'
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 500MB max file size

# Create necessary directories
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['OUTPUT_FOLDER'], exist_ok=True)

# Global dictionary to track compression jobs
compression_jobs = {}

# Supported video formats
ALLOWED_EXTENSIONS = {'mp4', 'avi', 'mov', 'mkv', 'wmv', 'flv', 'webm', 'm4v'}

def allowed_file(filename):
    """Check if the uploaded file has an allowed extension"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_video_info(video_path):
    """Extract video information using OpenCV"""
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return None
    
    fps = cap.get(cv2.CAP_PROP_FPS)
    frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    duration = frame_count / fps if fps > 0 else 0
    
    cap.release()
    
    return {
        'fps': fps,
        'frame_count': frame_count,
        'width': width,
        'height': height,
        'duration': duration,
        'original_size': os.path.getsize(video_path)
    }

def calculate_target_bitrate(target_size_mb, duration_seconds):
    """Calculate target bitrate based on desired file size"""
    if duration_seconds <= 0:
        return 1000  # Default bitrate
    
    # Convert MB to bits, account for audio bitrate (~128kbps)
    target_bits = target_size_mb * 8 * 1024 * 1024
    audio_bits = 128 * 1000 * duration_seconds  # 128kbps audio
    video_bits = target_bits - audio_bits
    
    # Calculate video bitrate in kbps
    target_bitrate = max(100, int(video_bits / duration_seconds / 1000))
    return target_bitrate

def get_compression_params(preset, video_info, target_size_mb=None, output_format='mp4'):
    """Get compression parameters based on preset and target size"""
    width, height = video_info['width'], video_info['height']
    duration = video_info['duration']
    
    # Define presets
    presets = {
        'high_quality': {'crf': 18, 'scale_factor': 1.0, 'fps_factor': 1.0},
        'medium_quality': {'crf': 23, 'scale_factor': 0.8, 'fps_factor': 1.0},
        'low_quality': {'crf': 28, 'scale_factor': 0.6, 'fps_factor': 0.8},
        'very_low_quality': {'crf': 32, 'scale_factor': 0.5, 'fps_factor': 0.5},
    }
    
    preset_params = presets.get(preset, presets['medium_quality'])
    
    # Calculate new dimensions (ensure even numbers)
    new_width = int(width * preset_params['scale_factor'])
    new_height = int(height * preset_params['scale_factor'])
    new_width = new_width - (new_width % 2)
    new_height = new_height - (new_height % 2)
    
    # Calculate FPS
    new_fps = min(30, video_info['fps'] * preset_params['fps_factor'])
    
    params = {
        'width': new_width,
        'height': new_height,
        'fps': new_fps,
        'crf': preset_params['crf'],
        'output_format': output_format.lower()
    }
    
    # If target size is specified, calculate bitrate
    if target_size_mb and target_size_mb > 0:
        params['bitrate'] = calculate_target_bitrate(target_size_mb, duration)
        params['use_bitrate'] = True
    else:
        params['use_bitrate'] = False
    
    return params

def compress_video_opencv(input_path, output_path, params, job_id):
    """Compress video using OpenCV with progress tracking"""
    try:
        cap = cv2.VideoCapture(input_path)
        if not cap.isOpened():
            raise Exception("Could not open input video")
        
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        # Define codec based on output format
        output_format = params['output_format']
        if output_format == 'mp4':
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        elif output_format == 'mov':
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        elif output_format == 'gif':
            # For GIF, we'll create frames and use a different approach
            return compress_to_gif(input_path, output_path, params, job_id)
        else:
            fourcc = cv2.VideoWriter_fourcc(*'XVID')
        
        # Create video writer
        out = cv2.VideoWriter(
            output_path, 
            fourcc, 
            params['fps'], 
            (params['width'], params['height'])
        )
        
        if not out.isOpened():
            raise Exception("Could not create output video writer")
        
        frame_count = 0
        processed_frames = 0
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Skip frames based on FPS reduction
            original_fps = cap.get(cv2.CAP_PROP_FPS)
            frame_skip = int(original_fps / params['fps']) if params['fps'] < original_fps else 1
            
            if frame_count % frame_skip == 0:
                # Resize frame
                resized_frame = cv2.resize(frame, (params['width'], params['height']))
                out.write(resized_frame)
                processed_frames += 1
            
            frame_count += 1
            
            # Update progress
            if job_id in compression_jobs:
                progress = min(100, (frame_count / total_frames) * 100)
                compression_jobs[job_id]['progress'] = progress
                compression_jobs[job_id]['status'] = f'Processing frame {frame_count}/{total_frames}'
        
        cap.release()
        out.release()
        
        return True
        
    except Exception as e:
        if job_id in compression_jobs:
            compression_jobs[job_id]['error'] = str(e)
        return False

def compress_to_gif(input_path, output_path, params, job_id):
    """Convert video to GIF format"""
    try:
        cap = cv2.VideoCapture(input_path)
        if not cap.isOpened():
            raise Exception("Could not open input video")
        
        frames = []
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        frame_count = 0
        
        # For GIF, limit frames to avoid huge files
        max_frames = min(total_frames, int(params['fps'] * 10))  # Max 10 seconds for GIF
        frame_skip = max(1, total_frames // max_frames)
        
        while len(frames) < max_frames:
            ret, frame = cap.read()
            if not ret:
                break
            
            if frame_count % frame_skip == 0:
                # Resize and convert to RGB
                resized_frame = cv2.resize(frame, (params['width'], params['height']))
                rgb_frame = cv2.cvtColor(resized_frame, cv2.COLOR_BGR2RGB)
                frames.append(rgb_frame)
                
                # Update progress
                if job_id in compression_jobs:
                    progress = min(100, (len(frames) / max_frames) * 100)
                    compression_jobs[job_id]['progress'] = progress
                    compression_jobs[job_id]['status'] = f'Processing GIF frame {len(frames)}/{max_frames}'
            
            frame_count += 1
        
        cap.release()
        
        # Save as GIF using PIL (from Pillow package)
        from PIL import Image
        
        if frames:
            pil_frames = [Image.fromarray(frame) for frame in frames]
            pil_frames[0].save(
                output_path,
                save_all=True,
                append_images=pil_frames[1:],
                duration=int(1000/params['fps']),
                loop=0,
                optimize=True
            )
        
        return True
        
    except Exception as e:
        if job_id in compression_jobs:
            compression_jobs[job_id]['error'] = str(e)
        return False

def process_single_video(job_data):
    """Process a single video compression job"""
    job_id = job_data['job_id']
    input_path = job_data['input_path']
    output_path = job_data['output_path']
    params = job_data['params']
    
    try:
        compression_jobs[job_id]['status'] = 'Starting compression...'
        compression_jobs[job_id]['progress'] = 0
        
        # Get video info
        video_info = get_video_info(input_path)
        if not video_info:
            raise Exception("Could not read video information")
        
        # Start compression
        success = compress_video_opencv(input_path, output_path, params, job_id)
        
        if success and os.path.exists(output_path):
            output_size = os.path.getsize(output_path)
            compression_ratio = (1 - output_size / video_info['original_size']) * 100
            
            compression_jobs[job_id].update({
                'status': 'Completed',
                'progress': 100,
                'output_size': output_size,
                'compression_ratio': compression_ratio,
                'completed_at': datetime.now().isoformat()
            })
        else:
            raise Exception("Compression failed")
            
    except Exception as e:
        compression_jobs[job_id].update({
            'status': 'Failed',
            'error': str(e),
            'progress': 0
        })

@app.route('/')
def index():
    """Main page"""
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_files():
    """Handle file upload and start compression"""
    try:
        if 'files' not in request.files:
            return jsonify({'error': 'No files provided'}), 400
        
        files = request.files.getlist('files')
        if not files or all(file.filename == '' for file in files):
            return jsonify({'error': 'No files selected'}), 400
        
        # Get compression parameters
        preset = request.form.get('preset', 'medium_quality')
        target_size = request.form.get('target_size', type=float)
        output_format = request.form.get('output_format', 'mp4')
        
        job_ids = []
        jobs_data = []
        
        for file in files:
            if file and allowed_file(file.filename):
                # Generate unique job ID
                job_id = str(uuid.uuid4())
                job_ids.append(job_id)
                
                # Save uploaded file
                filename = secure_filename(file.filename)
                base_name = os.path.splitext(filename)[0]
                input_path = os.path.join(app.config['UPLOAD_FOLDER'], f"{job_id}_{filename}")
                output_path = os.path.join(app.config['OUTPUT_FOLDER'], f"{job_id}_{base_name}_compressed.{output_format}")
                
                file.save(input_path)
                
                # Get video info and compression params
                video_info = get_video_info(input_path)
                if not video_info:
                    continue
                
                params = get_compression_params(preset, video_info, target_size, output_format)
                
                # Initialize job tracking
                compression_jobs[job_id] = {
                    'filename': filename,
                    'status': 'Queued',
                    'progress': 0,
                    'input_path': input_path,
                    'output_path': output_path,
                    'params': params,
                    'video_info': video_info,
                    'created_at': datetime.now().isoformat()
                }
                
                jobs_data.append({
                    'job_id': job_id,
                    'input_path': input_path,
                    'output_path': output_path,
                    'params': params
                })
        
        # Start processing jobs in background threads
        if jobs_data:
            with ThreadPoolExecutor(max_workers=min(4, len(jobs_data))) as executor:
                futures = [executor.submit(process_single_video, job_data) for job_data in jobs_data]
                
                # Don't wait for completion, let them run in background
                for future in futures:
                    pass
        
        return jsonify({
            'success': True,
            'job_ids': job_ids,
            'message': f'Started processing {len(job_ids)} video(s)'
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/status/<job_id>')
def get_job_status(job_id):
    """Get the status of a compression job"""
    if job_id not in compression_jobs:
        return jsonify({'error': 'Job not found'}), 404
    
    job = compression_jobs[job_id].copy()
    # Remove sensitive file paths from response
    job.pop('input_path', None)
    job.pop('output_path', None)
    
    return jsonify(job)

@app.route('/download/<job_id>')
def download_file(job_id):
    """Download the compressed video"""
    if job_id not in compression_jobs:
        return jsonify({'error': 'Job not found'}), 404
    
    job = compression_jobs[job_id]
    if job['status'] != 'Completed':
        return jsonify({'error': 'Job not completed'}), 400
    
    output_path = job['output_path']
    if not os.path.exists(output_path):
        return jsonify({'error': 'File not found'}), 404
    
    return send_file(output_path, as_attachment=True)

@app.route('/jobs')
def list_jobs():
    """List all compression jobs"""
    jobs = {}
    for job_id, job_data in compression_jobs.items():
        job_copy = job_data.copy()
        job_copy.pop('input_path', None)
        job_copy.pop('output_path', None)
        jobs[job_id] = job_copy
    
    return jsonify(jobs)

if __name__ == '__main__':
    print("Starting Video Compression App...")
    print("Access the app at: http://localhost:5000")
    app.run(debug=True, host='0.0.0.0', port=5000)
