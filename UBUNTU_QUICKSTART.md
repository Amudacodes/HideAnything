# Ubuntu Quick Start Guide

Complete setup guide for Ubuntu/Linux users.

## 1. Install System Dependencies

```bash
# Update package list
sudo apt update

# Install Python 3 and pip (if not already installed)
sudo apt install python3 python3-pip -y 

# Install system libraries for OpenCV
sudo apt install python3-opencv libopencv-dev -y

# IMPORTANT: Install FFmpeg (required for audio and high quality)
sudo apt install ffmpeg -y
```

**⚠️ Critical**: FFmpeg is **required** for:
- Preserving audio from original video
- High-quality video encoding (CRF 18)
- Proper MP4 container handling

Without FFmpeg, the output will have **no audio** and **reduced quality**.

## 2. Clone/Download the Project

```bash
# Option A: If using git
git clone https://github.com/yourusername/video-logo-remover.git
cd video-logo-remover

# Option B: If downloaded as ZIP
unzip video-logo-remover.zip
cd video-logo-remover
```

## 3. Install Python Dependencies

```bash
# Install from requirements.txt
pip3 install -r requirements.txt

# Or install individually
pip3 install opencv-python numpy tqdm
```

## 4. Verify Installation

```bash
# Check Python script
python3 remove_logo_regions.py --help

# Check FFmpeg (IMPORTANT!)
ffmpeg -version

# Check Python packages
python3 -c "import cv2, numpy, tqdm; print('All packages installed!')"
```

You should see:
- Help message from the script
- FFmpeg version info (4.x or higher)
- "All packages installed!" message

## 5. Process Your First Video

### Quick Test with Preview

```bash
# Remove logo from bottom-right corner
python3 remove_logo_regions.py \
    -v your_video.mp4 \
    -r "x=85%,y=90%,w=12%,h=6%" \
    -o clean_video.mp4 \
    --preview
```

The `--preview` flag will show you where the region is before processing.

### Check Output Quality

```bash
# Check if audio is present
ffprobe clean_video.mp4 2>&1 | grep "Audio"

# Check video encoding quality
ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,bit_rate clean_video.mp4

# Play the video
vlc clean_video.mp4  # or any video player
```

## Common Ubuntu/Linux Commands

### Find Video Resolution

```bash
ffprobe -v error -select_streams v:0 -show_entries stream=width,height -of csv=p=0 your_video.mp4
```

### Check if Video Has Audio

```bash
ffprobe -v error -select_streams a:0 -show_entries stream=codec_name your_video.mp4
```

### Extract a Frame for Testing

```bash
# Extract frame at 10 seconds
ffmpeg -ss 00:00:10 -i your_video.mp4 -vframes 1 frame.png
```

### Check Video Info (Full Details)

```bash
ffprobe your_video.mp4
```

### Batch Process All Videos in a Folder

```bash
#!/bin/bash
# Save as batch_process.sh

for video in *.mp4; do
    echo "Processing: $video"
    python3 remove_logo_regions.py \
        -v "$video" \
        -r "x=85%,y=90%,w=12%,h=6%" \
        -o "clean_${video}"
done
```

Make it executable and run:

```bash
chmod +x batch_process.sh
./batch_process.sh
```

## Troubleshooting

### "FFmpeg not found" Warning

This is critical! Install FFmpeg immediately:

```bash
sudo apt update
sudo apt install ffmpeg -y

# Verify installation
ffmpeg -version
which ffmpeg
```

### No Audio in Output Video

**Cause**: FFmpeg not installed or original video has no audio

**Solution**:
```bash
# Check if FFmpeg is installed
which ffmpeg

# If not found, install it
sudo apt install ffmpeg -y

# Check if original video has audio
ffprobe -v error -select_streams a -show_entries stream=codec_name input.mp4

# Re-process the video
python3 remove_logo_regions.py -v input.mp4 -r "x=85%,y=90%,w=12%,h=6%" -o output.mp4
```

### Poor Video Quality

**Cause**: FFmpeg not installed, using fallback encoding

**Solution**:
```bash
# Install FFmpeg
sudo apt install ffmpeg -y

# For even higher quality, edit the script and change CRF value:
# In remove_logo_regions.py, find: '-crf', '18'
# Change to: '-crf', '15'  (higher quality, larger files)
```

### "Permission Denied" Error

```bash
chmod +x remove_logo_regions.py
chmod +x setup.sh
chmod +x batch_process.sh
```

### "Module Not Found" Error

```bash
# Reinstall dependencies
pip3 install --upgrade -r requirements.txt

# Or install individually
pip3 install opencv-python numpy tqdm
```

### "Cannot Open Video" Error

```bash
# Check if file exists
ls -lh your_video.mp4

# Check file permissions
chmod 644 your_video.mp4

# Try converting to MP4 with proper codecs
ffmpeg -i input.avi -c:v libx264 -c:a aac -strict experimental output.mp4
```

### Slow Processing

```bash
# Check CPU usage
htop

# For faster processing (lower quality)
# Edit script and change:
# '-preset', 'slow' to '-preset', 'medium' or 'fast'

# Use hardware acceleration (if available)
# Check if your GPU supports hardware encoding:
ffmpeg -encoders | grep nvenc  # NVIDIA
ffmpeg -encoders | grep vaapi  # Intel/AMD
```

### Large Output Files

**Cause**: CRF 18 (high quality) creates large files

**Solution**: Adjust quality settings in the script:

```bash
# Edit remove_logo_regions.py
# Find the line: '-crf', '18'
# Change to:
# '-crf', '23'  # Good quality, smaller files (recommended)
# '-crf', '28'  # Lower quality, much smaller files
```

## File Permissions

Make sure all scripts are executable:

```bash
chmod +x *.sh
chmod +x *.py
```

## Environment Setup (Optional)

For cleaner dependency management, use a virtual environment:

```bash
# Create virtual environment
python3 -m venv venv

# Activate it
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Now run the tool
python remove_logo_regions.py --help

# Deactivate when done
deactivate
```

## Desktop Integration (Optional)

Create a desktop launcher:

```bash
# Create .desktop file
nano ~/.local/share/applications/logo-remover.desktop
```

Add this content:

```ini
[Desktop Entry]
Type=Application
Name=Video Logo Remover
Comment=Remove logos from videos (with audio preservation)
Exec=/full/path/to/remove_logo_regions.py %f
Icon=video-x-generic
Terminal=true
Categories=AudioVideo;Video;
MimeType=video/mp4;video/x-matroska;video/avi;
```

Make it executable:

```bash
chmod +x ~/.local/share/applications/logo-remover.desktop
```

## System Requirements

- **OS**: Ubuntu 18.04+ (or any Linux distro)
- **Python**: 3.7 or higher
- **FFmpeg**: 4.x or higher (REQUIRED)
- **RAM**: 2GB minimum (4GB+ recommended for HD videos)
- **CPU**: Any modern CPU (faster = better)
- **Disk**: Enough space for:
  - Input video
  - Temporary file (same size as input)
  - Output video (~80-120% of input size with CRF 18)

## Performance Tips

### For Faster Processing

1. **Use medium preset**: Edit script, change `'slow'` to `'medium'`
2. **Lower quality**: Use CRF 23 instead of 18
3. **Close other programs**: Free up RAM and CPU
4. **Process at lower resolution**: Resize video first if needed

### For Better Quality

1. **Increase blur**: `--blur 7` or `--blur 9`
2. **Try inpainting**: `--inpaint` (slower but better)
3. **Adjust margin**: `--margin 20` for better color sampling
4. **Use slower preset**: Edit script, use `'slower'` or `'veryslow'`
5. **Lower CRF**: Change to 15 for near-perfect quality

### Quality Settings Explained

**CRF (Constant Rate Factor)**: Controls quality vs file size
- **0**: Lossless (huge files)
- **15**: Excellent quality (large files)
- **18**: Near visually lossless (recommended, default)
- **23**: Good quality (smaller files)
- **28**: Lower quality (much smaller files)
- **51**: Worst quality (tiny files)

**Preset**: Controls encoding speed vs compression efficiency
- **veryslow**: Best compression, slowest (2-4x slower)
- **slower**: Better compression, slow (1.5-2x slower)
- **slow**: Good compression, slower (default)
- **medium**: Balanced (50% faster)
- **fast**: Less compression, faster (2x faster)
- **veryfast**: Poor compression, very fast (3-4x faster)

## Quick Reference

```bash
# Simple removal with preview
python3 remove_logo_regions.py -v input.mp4 -r "x=85%,y=90%,w=12%,h=6%" -o output.mp4 -p

# Multiple regions with timing
python3 remove_logo_regions.py -v input.mp4 \
    -r "x=85%,y=90%,w=12%,h=6%,start=300,end=7320" \
    -r "x=42%,y=12%,w=15%,h=6%,start=0,end=300" \
    -o output.mp4

# Using config file
python3 remove_logo_regions.py -v input.mp4 -c config.json -o output.mp4

# Better quality (slower)
python3 remove_logo_regions.py -v input.mp4 -r "x=85%,y=90%,w=12%,h=6%" --inpaint --blur 9 -o output.mp4

# Check if audio is preserved
ffprobe output.mp4 2>&1 | grep "Audio"

# Check video quality
ffprobe -v error -show_entries format=bit_rate -of default=noprint_wrappers=1:nokey=1 output.mp4
```

## Testing Your Setup

Run these commands to ensure everything works:

```bash
# 1. Check all dependencies
echo "Checking Python..."
python3 --version

echo "Checking pip..."
pip3 --version

echo "Checking FFmpeg..."
ffmpeg -version

echo "Checking Python packages..."
python3 -c "import cv2; print(f'OpenCV: {cv2.__version__}')"
python3 -c "import numpy; print(f'NumPy: {numpy.__version__}')"
python3 -c "import tqdm; print('tqdm: OK')"

# 2. Test the script
python3 remove_logo_regions.py --help

# 3. Create a test video (optional)
ffmpeg -f lavfi -i testsrc=duration=5:size=1280x720:rate=30 -pix_fmt yuv420p test.mp4

# 4. Process test video
python3 remove_logo_regions.py -v test.mp4 -r "x=85%,y=90%,w=12%,h=6%" -o test_output.mp4

# 5. Verify output has audio (if original had audio)
ffprobe test_output.mp4
```

## Comparing Output Quality

```bash
# Compare file sizes
ls -lh input.mp4 output.mp4

# Compare video quality visually
vlc input.mp4 &
vlc output.mp4 &

# Check encoding details
ffprobe -v error -show_entries stream=codec_name,bit_rate,width,height input.mp4
ffprobe -v error -show_entries stream=codec_name,bit_rate,width,height output.mp4
```

## Need Help?

1. **Check FFmpeg first**: Most issues are due to missing FFmpeg
2. Check README.md for detailed documentation
3. Open an issue on GitHub with:
   - Error message
   - Output of `ffmpeg -version`
   - Output of `python3 --version`
   - Command you ran
4. Check existing issues for solutions

## Important Notes

✅ **Always install FFmpeg** - It's required for audio and quality  
✅ **Test with preview first** - Use `-p` flag to verify regions  
✅ **Keep original files** - Never overwrite your source videos  
✅ **Check output audio** - Use `ffprobe` to verify audio stream  
✅ **Monitor disk space** - Need ~2x input video size during processing  

---

**Happy logo removing! 🎬**