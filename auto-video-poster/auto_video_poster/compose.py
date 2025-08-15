from __future__ import annotations
from pathlib import Path
from typing import List
from moviepy.editor import (
	AudioFileClip,
	VideoFileClip,
	ImageClip,
	CompositeVideoClip,
	ColorClip,
)
from moviepy.video.fx.all import resize
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from .generate_script import ScriptSegment


W, H = 1080, 1920
FONT_PATHS = [
	"/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
	"/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def _load_font(size: int) -> ImageFont.FreeTypeFont:
	for p in FONT_PATHS:
		try:
			return ImageFont.truetype(p, size=size)
		except Exception:
			continue
	return ImageFont.load_default()


def _wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_width: int) -> List[str]:
	words = text.split()
	lines: List[str] = []
	current = []
	for w in words:
		trial = " ".join(current + [w])
		w_px, _ = draw.textbbox((0,0), trial, font=font)[2:]
		if w_px <= max_width:
			current.append(w)
		else:
			if current:
				lines.append(" ".join(current))
			current = [w]
	if current:
		lines.append(" ".join(current))
	return lines


def _make_caption_clip(text: str, start: float, duration: float) -> ImageClip:
	font = _load_font(60)
	padding_x = 80
	max_width = W - padding_x*2
	img = Image.new("RGBA", (W, 400), (0,0,0,0))
	draw = ImageDraw.Draw(img)
	lines = _wrap_text(draw, text, font, max_width)
	y = 50
	for line in lines:
		bbox = draw.textbbox((0,0), line, font=font, stroke_width=2)
		w_px = bbox[2] - bbox[0]
		x = (W - w_px)//2
		draw.text((x, y), line, font=font, fill=(255,255,255,255), stroke_width=2, stroke_fill=(0,0,0,255))
		y += bbox[3] - bbox[1] + 10
	clip = ImageClip(np.array(img)).set_position((0, H-520)).set_start(start).set_duration(duration)
	return clip


def _progress_bar_clip(total_duration: float) -> CompositeVideoClip:
	bar_height = 8
	bg = ColorClip(size=(W, bar_height), color=(40,40,48)).set_position((0,0)).set_duration(total_duration)
	def moving_bar(t):
		progress = max(0.0, min(1.0, t / total_duration))
		width = max(1, int(progress * W))
		return ColorClip(size=(width, bar_height), color=(255,70,85)).set_position((0,0)).set_start(0).set_duration(total_duration)
	# Compose dynamically by overlaying a progressing foreground via mask-like effect
	# Simpler approach: multiple short clips cause stutter; instead generate a lambda-positioned clip
	fg = ColorClip(size=(W, bar_height), color=(255,70,85)).set_position(lambda t: (-(W - int(max(1, (t/total_duration)*W))), 0)).set_duration(total_duration)
	return CompositeVideoClip([bg, fg]).set_position((0,0))


def compose_vertical_video(script: str, segments: List[ScriptSegment], voice_wav: Path, broll_paths: List[Path] | None, out_path: Path) -> Path:
	audio = AudioFileClip(str(voice_wav))
	base_bg = ColorClip(size=(W, H), color=(18,18,22)).set_duration(audio.duration)

	media_clips: List[VideoFileClip | ImageClip] = []
	if broll_paths:
		start_time = 0.0
		for idx, p in enumerate(broll_paths):
			try:
				if p.suffix.lower() in {".png", ".jpg", ".jpeg"}:
					img = ImageClip(str(p)).set_duration(max(2.0, segments[min(idx, len(segments)-1)].duration_s))
					img = img.resize(height=H)
					img = img.crop(x_center=img.w/2, width=W, y1=0, y2=H)
					clip = img.set_start(start_time)
				else:
					clip = VideoFileClip(str(p)).without_audio()
					clip = resize(clip, height=H)
					clip = clip.crop(x_center=clip.w/2, width=W, y1=0, y2=H)
					dur = min(clip.duration, max(2.0, segments[min(idx, len(segments)-1)].duration_s))
					clip = clip.set_start(start_time).set_duration(dur)
				media_clips.append(clip)
				start_time += clip.duration
				if start_time >= audio.duration:
					break
			except Exception:
				continue
	else:
		bg = ColorClip(size=(W, H), color=(24,24,30)).set_duration(audio.duration)
		media_clips.append(bg)

	caption_clips = []
	current = 0.0
	for seg in segments:
		caption_clips.append(_make_caption_clip(seg.text, current, seg.duration_s))
		current += seg.duration_s
		if current > audio.duration:
			break

	progress = _progress_bar_clip(audio.duration)

	final = CompositeVideoClip([base_bg, *media_clips, *caption_clips, progress])
	final = final.set_audio(audio)
	final.write_videofile(
		filename=str(out_path),
		fps=30,
		codec="libx264",
		audio_codec="aac",
		preset="medium",
		threads=2,
		ffmpeg_params=["-profile:v", "high", "-pix_fmt", "yuv420p"],
	)
	return out_path