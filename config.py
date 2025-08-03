# Video Compression App Configuration

# Server Configuration
HOST = '0.0.0.0'
PORT = 5000
DEBUG = True

# File Upload Configuration
MAX_FILE_SIZE_MB = 500
UPLOAD_FOLDER = 'uploads'
OUTPUT_FOLDER = 'outputs'

# Processing Configuration
MAX_CONCURRENT_JOBS = 4
MAX_GIF_DURATION_SECONDS = 10
DEFAULT_MAX_FPS = 30

# Quality Presets Configuration
QUALITY_PRESETS = {
    'high_quality': {
        'crf': 18,
        'scale_factor': 1.0,
        'fps_factor': 1.0,
        'description': 'High Quality (Larger file)'
    },
    'medium_quality': {
        'crf': 23,
        'scale_factor': 0.8,
        'fps_factor': 1.0,
        'description': 'Medium Quality (Balanced)'
    },
    'low_quality': {
        'crf': 28,
        'scale_factor': 0.6,
        'fps_factor': 0.8,
        'description': 'Low Quality (Smaller file)'
    },
    'very_low_quality': {
        'crf': 32,
        'scale_factor': 0.5,
        'fps_factor': 0.5,
        'description': 'Very Low Quality (Tiny file)'
    }
}

# Supported file formats
SUPPORTED_INPUT_FORMATS = {
    'mp4', 'avi', 'mov', 'mkv', 'wmv', 'flv', 'webm', 'm4v'
}

SUPPORTED_OUTPUT_FORMATS = {
    'mp4': 'MP4 (Recommended)',
    'mov': 'MOV (Apple)',
    'gif': 'GIF (Animation)'
}

# Audio bitrate for calculations (kbps)
DEFAULT_AUDIO_BITRATE = 128
