#!/usr/bin/env python3
# Combined YouTube Video Downloader - Single Flask App File
# Run: python app.py
# Visit: http://127.0.0.1:5000

from flask import Flask, request, flash, render_template_string
import yt_dlp
import re

app = Flask(__name__)
app.secret_key = 'your_secret_key_change_this_for_production'

# yt-dlp options
ydl_opts = {
    'quiet': True,
    'no_warnings': True,
    'extract_flat': False,
    'simulate': True,
}

def validate_youtube_url(url):
    """Validate YouTube URL and extract video ID."""
    if not url:
        return None
    patterns = [
        r'(?:youtube\.com/watch\?v=)([a-zA-Z0-9_-]{11})',
        r'(?:youtu\.be/)([a-zA-Z0-9_-]{11})',
        r'(?:youtube\.com/embed/)([a-zA-Z0-9_-]{11})'
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    return None

def get_video_info(url):
    """Fetch video metadata and MP4 download URLs using yt-dlp."""
    video_id = validate_youtube_url(url)
    if not video_id:
        return {'error': 'Invalid YouTube URL. Please enter a valid link (e.g., https://www.youtube.com/watch?v=...).'}
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
        
        if not info or 'entries' in info:
            return {'error': 'Unsupported URL (must be a single public video, not a playlist).'}
        
        title = info.get('title', 'Unknown Title')
        duration = info.get('duration', 0)
        thumbnail = info.get('thumbnail', '')
        duration_str = f"{duration // 60}:{duration % 60:02d}" if duration else "Unknown"
        
        formats = []
        for f in info.get('formats', []):
            if (f.get('vcodec') != 'none' and
                f.get('ext') == 'mp4' and
                f.get('height') and
                f.get('url')):
                height = f.get('height')
                filesize = f.get('filesize_approx', 0) / (1024 * 1024) if f.get('filesize_approx') else 0
                format_note = f"{height}p ({filesize:.1f}MB)" if filesize else f"{height}p"
                formats.append({
                    'url': f['url'],
                    'note': format_note,
                    'height': height,
                    'title': title.replace('/', '_')
                })

        # Remove duplicates by height and sort
        formats = list({f['height']: f for f in formats}.values())
        formats.sort(key=lambda x: x['height'], reverse=True)

        if not formats:
            return {'error': 'No MP4 video formats available for this video.'}
        
        return {
            'title': title,
            'duration': duration_str,
            'thumbnail': thumbnail,
            'formats': formats
        }
    except yt_dlp.DownloadError as e:
        return {'error': f'Video access error: {str(e)[:100]}...'}
    except Exception as e:
        return {'error': f'Failed to fetch video info: {str(e)[:100]}...'}

# Full Embedded HTML Template
HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>YouTube Video Downloader - Combined App</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            background: linear-gradient(to bottom, #0f0f0f, #1a1a1a);
            color: white;
            text-align: center;
            margin: 0;
            padding: 20px;
            min-height: 100vh;
        }
        .container {
            max-width: 700px;
            margin: 0 auto;
            background: rgba(28, 28, 28, 0.9);
            padding: 30px;
            border-radius: 20px;
            box-shadow: 0 0 30px rgba(0, 0, 0, 0.8);
        }
        h1 { font-size: 28px; color: #00ff00; margin-bottom: 10px; }
        .subtitle { opacity: 0.8; margin-bottom: 20px; font-size: 16px; }
        input[type="text"] {
            width: 80%; max-width: 500px; padding: 15px; border-radius: 12px;
            border: 2px solid #333; background: #2a2a2a; color: white;
            text-align: center; font-size: 16px; transition: border-color 0.3s;
        }
        input[type="text"]:focus { border-color: #007bff; outline: none; }
        button {
            padding: 15px 25px; border: none; border-radius: 12px; cursor: pointer;
            font-size: 16px; font-weight: bold; transition: all 0.3s;
            margin: 10px; min-width: 120px;
        }
        .get-formats { background: linear-gradient(45deg, #ff0000, #cc0000); color: white; }
        .get-formats:hover { background: linear-gradient(45deg, #d60000, #a00000); transform: scale(1.05); }
        .clear { background: linear-gradient(45deg, #666, #555); color: white; }
        .clear:hover { background: linear-gradient(45deg, #555, #444); transform: scale(1.05); }
        .loader {
            display: none; margin: 20px auto; border: 6px solid #333;
            border-top: 6px solid #007bff; border-radius: 50%;
            width: 50px; height: 50px; animation: spin 1s linear infinite;
        }
        @keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }
        .flash-message { padding: 15px; border-radius: 10px; margin: 15px 0; font-weight: bold; }
        .error { background: rgba(255, 0, 0, 0.2); color: #ff4c4c; border: 1px solid #ff0000; }
        .results img {
            max-width: 80%; max-height: 200px; border-radius: 15px; margin: 20px auto;
            display: block; box-shadow: 0 5px 20px rgba(0, 0, 0, 0.5);
        }
        .video-title { color: #00ff00; font-size: 22px; margin: 15px 0; word-break: break-word; }
        .download-btn {
            display: inline-block; background: linear-gradient(45deg, #007bff, #0056b3);
            color: white; padding: 15px 20px; border-radius: 12px; margin: 10px;
            font-weight: bold; font-size: 16px; text-decoration: none;
            box-shadow: 0 4px 12px rgba(0, 123, 255, 0.3);
        }
        .download-btn:hover { background: linear-gradient(45deg, #0056b3, #004494); transform: scale(1.03); }
    </style>
</head>
<body>
    <div class="container">
        <h1>🎥 YouTube Video Downloader</h1>
        <p class="subtitle">Enter a public YouTube URL to get MP4 links</p>
        <form method="POST">
            <input type="text" name="url" placeholder="https://www.youtube.com/watch?v=dQw4w9WgXcQ" value="{{ url or '' }}" required>
            <br><br>
            <button type="submit" class="get-formats">Get MP4 Formats</button>
            <button type="button" class="clear" onclick="location.reload()">Clear</button>
        </form>
        <div class="loader" id="loader"></div>
        {% with messages = get_flashed_messages(with_categories=true) %}
            {% if messages %}
                {% for category, message in messages %}
                    <div class="flash-message {{ category }}">{{ message }}</div>
                {% endfor %}
            {% endif %}
        {% endwith %}
        {% if info and 'error' not in info %}
            <div class="results">
                <img src="{{ info.thumbnail }}" alt="Thumbnail" onerror="this.style.display='none';">
                <h2 class="video-title">{{ info.title }}</h2>
                <p>Duration: {{ info.duration }}</p>
                {% for fmt in info.formats %}
                    <a href="{{ fmt.url }}" class="download-btn" download="{{ info.title }}_{{ fmt.height }}p.mp4">
                        📹 Download ({{ fmt.note }})
                    </a><br>
                {% endfor %}
            </div>
        {% endif %}
    </div>
    <script>
        document.querySelector('form').addEventListener('submit', function() {
            document.getElementById('loader').style.display = 'block';
            this.querySelector('button[type="submit"]').disabled = true;
            this.querySelector('button[type="submit"]').textContent = 'Loading...';
        });
    </script>
</body>
</html>
'''

@app.route('/', methods=['GET', 'POST'])
def index():
    url = ''
    info = None
    if request.method == 'POST':
        url = request.form.get('url', '').strip()
        if not url:
            flash(('error', 'Please enter a YouTube URL.'))
        else:
            info = get_video_info(url)
            if 'error' in info:
                flash(('error', info['error']))
    return render_template_string(HTML_TEMPLATE, url=url, info=info)

if __name__ == '__main__':
    app.run(debug=True)