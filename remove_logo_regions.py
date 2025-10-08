"""
Region-Based Logo Removal Tool with High Quality and Audio Preservation
A fast, reliable tool for removing logos from videos by covering specific regions.
Uses intelligent color sampling and blending for natural-looking results.
Preserves audio and maintains video quality using FFmpeg.
"""

import cv2
import numpy as np
import argparse
import sys
import json
import subprocess
import shutil
from pathlib import Path
from tqdm import tqdm
from typing import List, Dict, Tuple, Optional


class RegionLogoRemover:
    """
    Remove logos from specific regions in video frames using color sampling or inpainting.
    Supports both percentage-based and pixel-based coordinates with frame-specific timing.
    """
    
    def __init__(self, video_path: str, regions: List[Dict], use_inpainting: bool = False, 
                 blur_strength: int = 5, margin: int = 15):
        """
        Initialize the region-based logo remover with video and region configurations.
        """
        self.video_path = video_path
        self.regions = regions
        self.use_inpainting = use_inpainting
        self.blur_strength = blur_strength if blur_strength % 2 == 1 else blur_strength + 1
        self.margin = margin
        
        if not Path(video_path).exists():
            raise FileNotFoundError(f"Video file not found: {video_path}")
        
        # Check if ffmpeg is available
        if not shutil.which('ffmpeg'):
            print("⚠️  Warning: ffmpeg not found. Audio will not be preserved and quality may be reduced.")
            print("   Install ffmpeg for best results: https://ffmpeg.org/download.html")
            self.has_ffmpeg = False
        else:
            self.has_ffmpeg = True
        
        print(f"✓ Video loaded: {video_path}")
        print(f"✓ Regions to process: {len(regions)}")
        print(f"✓ Method: {'Inpainting' if use_inpainting else 'Color sampling with blur'}")
        print(f"✓ Blur strength: {self.blur_strength}")
        print(f"✓ FFmpeg available: {self.has_ffmpeg}")
    
    def _parse_region(self, region: Dict, frame_width: int, frame_height: int) -> Tuple[int, int, int, int]:
        """
        Convert region coordinates from percentage or pixel values to absolute pixels.
        Ensures all coordinates stay within frame boundaries.
        """
        def parse_value(value, dimension):
            if isinstance(value, str) and '%' in value:
                percentage = float(value.strip('%')) / 100
                return int(dimension * percentage)
            return int(value)
        
        x = parse_value(region['x'], frame_width)
        y = parse_value(region['y'], frame_height)
        w = parse_value(region['w'], frame_width)
        h = parse_value(region['h'], frame_height)
        
        x = max(0, min(x, frame_width - 1))
        y = max(0, min(y, frame_height - 1))
        w = max(1, min(w, frame_width - x))
        h = max(1, min(h, frame_height - y))
        
        return x, y, w, h
    
    def _sample_surrounding_color(self, frame: np.ndarray, x: int, y: int, 
                                   w: int, h: int) -> Tuple[int, int, int]:
        """
        Sample average color from pixels surrounding the region for natural blending.
        Samples from strips around the target area and falls back to corners if needed.
        """
        frame_h, frame_w = frame.shape[:2]
        regions = []
        
        if y - self.margin >= 0:
            regions.append(frame[max(0, y-self.margin):y, x:x+w])
        
        if y + h + self.margin <= frame_h:
            regions.append(frame[y+h:min(frame_h, y+h+self.margin), x:x+w])
        
        if x - self.margin >= 0:
            regions.append(frame[y:y+h, max(0, x-self.margin):x])
        
        if x + w + self.margin <= frame_w:
            regions.append(frame[y:y+h, x+w:min(frame_w, x+w+self.margin)])
        
        if regions:
            all_pixels = np.vstack([region.reshape(-1, 3) for region in regions if region.size > 0])
            avg_color = np.mean(all_pixels, axis=0).astype(np.uint8)
        else:
            corners = [
                frame[max(0, y-5), max(0, x-5)],
                frame[max(0, y-5), min(frame_w-1, x+w+5)],
                frame[min(frame_h-1, y+h+5), max(0, x-5)],
                frame[min(frame_h-1, y+h+5), min(frame_w-1, x+w+5)]
            ]
            avg_color = np.mean(corners, axis=0).astype(np.uint8)
        
        return tuple(map(int, avg_color))
    
    def _cover_region(self, frame: np.ndarray, x: int, y: int, 
                      w: int, h: int) -> Tuple[np.ndarray, Tuple[int, int, int]]:
        """
        Cover a region using either inpainting or color sampling with blur.
        Returns the modified frame and the sampled color used.
        """
        if self.use_inpainting:
            mask = np.zeros(frame.shape[:2], dtype=np.uint8)
            mask[y:y+h, x:x+w] = 255
            frame = cv2.inpaint(frame, mask, inpaintRadius=5, flags=cv2.INPAINT_TELEA)
            color = (0, 0, 0)
        else:
            color = self._sample_surrounding_color(frame, x, y, w, h)
            cv2.rectangle(frame, (x, y), (x + w, y + h), color, -1)
            roi = frame[y:y+h, x:x+w]
            blurred = cv2.GaussianBlur(roi, (self.blur_strength, self.blur_strength), 0)
            frame[y:y+h, x:x+w] = blurred
        
        return frame, color
    
    def _preview_regions(self, frame: np.ndarray, active_regions: List[Tuple[int, int, int, int]]):
        """
        Display frame with colored boxes showing where logos will be removed.
        Helpful for verifying region placement before processing entire video.
        """
        preview = frame.copy()
        
        for i, (x, y, w, h) in enumerate(active_regions):
            cv2.rectangle(preview, (x, y), (x + w, y + h), (0, 255, 0), 2)
            label = f"Region {i+1}: {w}x{h}"
            cv2.putText(preview, label, (x, y-10), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        
        h, w = preview.shape[:2]
        if w > 1280:
            scale = 1280 / w
            preview = cv2.resize(preview, None, fx=scale, fy=scale)
        
        cv2.imshow("Region Preview - Press any key to continue", preview)
        cv2.waitKey(0)
        cv2.destroyAllWindows()
    
    def _merge_audio_with_ffmpeg(self, video_no_audio: str, output_path: str):
        """
        Merge the processed video with audio from the original video using FFmpeg.
        Uses high-quality encoding settings for minimal quality loss.
        """
        print(f"\n🔊 Merging audio and re-encoding with high quality...")
        
        temp_output = output_path + ".temp.mp4"
        
        # FFmpeg command with high-quality settings
        cmd = [
            'ffmpeg',
            '-y',  # Overwrite output file
            '-i', video_no_audio,  # Input video (no audio)
            '-i', self.video_path,  # Original video (for audio)
            '-map', '0:v:0',  # Take video from first input
            '-map', '1:a:0?',  # Take audio from second input (? makes it optional)
            '-c:v', 'libx264',  # Use H.264 codec
            '-preset', 'slow',  # Slower = better quality
            '-crf', '18',  # Constant Rate Factor (18 = visually lossless, 0=lossless, 51=worst)
            '-c:a', 'aac',  # Audio codec
            '-b:a', '320k',  # Audio bitrate (high quality)
            '-movflags', '+faststart',  # Enable streaming
            '-loglevel', 'error',  # Only show errors
            '-stats',  # Show encoding stats
            temp_output
        ]
        
        try:
            result = subprocess.run(cmd, check=True, capture_output=True, text=True)
            
            # Replace the original output with the merged version
            Path(video_no_audio).unlink()  # Delete temp file without audio
            Path(temp_output).rename(output_path)
            
            print(f"✓ Audio merged successfully")
            
        except subprocess.CalledProcessError as e:
            print(f"⚠️  Warning: FFmpeg failed to merge audio")
            print(f"   Error: {e.stderr}")
            print(f"   Using video without audio: {video_no_audio}")
            # Keep the video without audio as final output
            if Path(temp_output).exists():
                Path(temp_output).unlink()
            Path(video_no_audio).rename(output_path)
        except FileNotFoundError:
            print(f"⚠️  Warning: FFmpeg not found, cannot merge audio")
            Path(video_no_audio).rename(output_path)
    
    def process_video(self, output_path: str = "output.mp4", preview: bool = False):
        """
        Process the entire video, covering specified regions frame by frame.
        Displays progress bar and statistics during processing.
        """
        cap = cv2.VideoCapture(self.video_path)
        
        if not cap.isOpened():
            raise ValueError(f"Could not open video: {self.video_path}")
        
        fps = int(cap.get(cv2.CAP_PROP_FPS))
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        print(f"\n📹 Video Info:")
        print(f"   Resolution: {width}x{height}")
        print(f"   FPS: {fps}")
        print(f"   Total frames: {total_frames}")
        print(f"   Duration: {total_frames/fps:.2f} seconds")
        
        parsed_regions = []
        for i, region in enumerate(self.regions):
            x, y, w, h = self._parse_region(region, width, height)
            start_frame = region.get('start_frame', 0)
            end_frame = region.get('end_frame', total_frames - 1)
            
            parsed_regions.append({
                'x': x, 'y': y, 'w': w, 'h': h,
                'start_frame': start_frame,
                'end_frame': end_frame
            })
            
            duration = (end_frame - start_frame + 1) / fps
            print(f"\n   Region {i+1}:")
            print(f"      Position: ({x}, {y})")
            print(f"      Size: {w}x{h} pixels")
            print(f"      Active: frames {start_frame} to {end_frame}")
            print(f"      Duration: {duration:.2f} seconds")
        
        # Create temporary file for video without audio
        temp_video = output_path + ".temp_no_audio.mp4"
        
        # Use higher quality codec settings
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')  # This will be re-encoded by ffmpeg
        out = cv2.VideoWriter(temp_video, fourcc, fps, (width, height))
        
        if not out.isOpened():
            raise ValueError(f"Could not create output video: {temp_video}")
        
        if preview:
            ret, first_frame = cap.read()
            if ret:
                active = [(r['x'], r['y'], r['w'], r['h']) 
                         for r in parsed_regions if r['start_frame'] <= 0 <= r['end_frame']]
                if active:
                    self._preview_regions(first_frame, active)
            cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        
        regions_covered = 0
        print(f"\n🎬 Processing video frames...\n")
        
        with tqdm(total=total_frames, desc="Processing", unit="frame") as pbar:
            frame_idx = 0
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                for region in parsed_regions:
                    if region['start_frame'] <= frame_idx <= region['end_frame']:
                        x, y, w, h = region['x'], region['y'], region['w'], region['h']
                        frame, color = self._cover_region(frame, x, y, w, h)
                        regions_covered += 1
                
                out.write(frame)
                frame_idx += 1
                pbar.update(1)
        
        cap.release()
        out.release()
        
        print(f"\n✅ Frame processing complete!")
        print(f"   Total regions covered: {regions_covered}")
        print(f"   Average per frame: {regions_covered/total_frames:.2f}")
        
        # Merge audio and re-encode with high quality
        if self.has_ffmpeg:
            self._merge_audio_with_ffmpeg(temp_video, output_path)
        else:
            # No ffmpeg available, just rename the temp file
            Path(temp_video).rename(output_path)
            print(f"⚠️  Audio not preserved (ffmpeg not available)")
        
        print(f"\n✅ All done!")
        print(f"   Output saved to: {output_path}")
        print(f"   Output size: {Path(output_path).stat().st_size / (1024*1024):.2f} MB")


def load_config_file(config_path: str) -> Dict:
    """
    Load region configuration from a JSON file for easier batch processing.
    """
    with open(config_path, 'r') as f:
        return json.load(f)


def main():
    parser = argparse.ArgumentParser(
        description="Remove logos from specific regions in videos (preserves audio and quality)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Simple bottom-right logo removal
  python remove_logo_regions.py -v input.mp4 -r "x=85%%,y=90%%,w=12%%,h=6%%"
  
  # Multiple regions with timing
  python remove_logo_regions.py -v input.mp4 \\
      -r "x=85%%,y=90%%,w=12%%,h=6%%,start=300,end=7320" \\
      -r "x=42%%,y=12%%,w=15%%,h=6%%,start=0,end=300" \\
      -o clean_video.mp4 --preview
  
  # Using config file (easier for multiple regions)
  python remove_logo_regions.py -v input.mp4 -c config.json
  
  # Use inpainting method with stronger blur
  python remove_logo_regions.py -v input.mp4 -r "x=1100,y=650,w=150,h=50" \\
      --inpaint --blur 9

Config file format (config.json):
{
  "regions": [
    {"x": "85%%", "y": "90%%", "w": "12%%", "h": "6%%"},
    {"x": "42%%", "y": "12%%", "w": "15%%", "h": "6%%", "start_frame": 0, "end_frame": 100}
  ],
  "use_inpainting": false,
  "blur_strength": 5
}

Note: Requires ffmpeg for audio preservation and high quality encoding.
Install ffmpeg: https://ffmpeg.org/download.html
        """
    )
    
    parser.add_argument('--video', '-v', required=True,
                       help='Input video file path')
    parser.add_argument('--output', '-o', default='output.mp4',
                       help='Output video file path (default: output.mp4)')
    parser.add_argument('--region', '-r', action='append',
                       help='Region to cover (format: x=N,y=N,w=N,h=N[,start=N,end=N]). '
                            'Use %%%% for percentages or pixels. Repeat for multiple regions.')
    parser.add_argument('--config', '-c', type=str,
                       help='Load regions from JSON config file')
    parser.add_argument('--inpaint', '-i', action='store_true',
                       help='Use OpenCV inpainting instead of color fill')
    parser.add_argument('--blur', '-b', type=int, default=5,
                       help='Blur strength for blending (odd number, default: 5)')
    parser.add_argument('--margin', '-m', type=int, default=15,
                       help='Margin for color sampling around region (default: 15)')
    parser.add_argument('--preview', '-p', action='store_true',
                       help='Preview regions on first frame before processing')
    
    args = parser.parse_args()
    
    regions = []
    use_inpainting = args.inpaint
    blur_strength = args.blur
    
    if args.config:
        config = load_config_file(args.config)
        regions = config.get('regions', [])
        use_inpainting = config.get('use_inpainting', use_inpainting)
        blur_strength = config.get('blur_strength', blur_strength)
    
    if args.region:
        for region_str in args.region:
            try:
                parts = {}
                for part in region_str.split(','):
                    key, value = part.split('=')
                    key = key.strip()
                    value = value.strip()
                    
                    if '%' in value:
                        parts[key] = value
                    elif key in ['start_frame', 'end_frame', 'start', 'end']:
                        parts[key if 'frame' in key else f'{key}_frame'] = int(value)
                    else:
                        parts[key] = int(value) if value.isdigit() else value
                
                if not all(k in parts for k in ['x', 'y', 'w', 'h']):
                    raise ValueError("Region must have x, y, w, h")
                
                regions.append(parts)
            except Exception as e:
                print(f"❌ Error parsing region '{region_str}': {e}", file=sys.stderr)
                sys.exit(1)
    
    if not regions:
        print("❌ Error: At least one region must be specified (use -r or -c)", file=sys.stderr)
        sys.exit(1)
    
    try:
        remover = RegionLogoRemover(
            video_path=args.video,
            regions=regions,
            use_inpainting=use_inpainting,
            blur_strength=blur_strength,
            margin=args.margin
        )
        
        remover.process_video(output_path=args.output, preview=args.preview)
        
    except FileNotFoundError as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        sys.exit(1)
    except ValueError as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n⚠️  Processing interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Unexpected error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()