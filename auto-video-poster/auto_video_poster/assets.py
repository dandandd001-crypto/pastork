from pathlib import Path
from typing import List
import requests
from PIL import Image, ImageDraw


PEXELS_VIDEO_SEARCH = "https://api.pexels.com/videos/search"


def fetch_broll_videos(pexels_api_key: str | None, query: str, max_results: int = 3) -> List[str]:
	if not pexels_api_key:
		return []
	headers = {"Authorization": pexels_api_key}
	params = {"query": query, "per_page": max_results, "orientation": "portrait"}
	r = requests.get(PEXELS_VIDEO_SEARCH, headers=headers, params=params, timeout=30)
	if r.status_code != 200:
		return []
	data = r.json()
	urls: List[str] = []
	for v in data.get("videos", []):
		video_files = v.get("video_files", [])
		# Prefer vertical, lower resolution for speed
		vertical = [vf for vf in video_files if vf.get("height", 0) > vf.get("width", 0)]
		candidate = (vertical or video_files)[0] if video_files else None
		if candidate and candidate.get("link"):
			urls.append(candidate["link"]) 
	return urls


def create_fallback_background(path: Path, width: int = 1080, height: int = 1920) -> Path:
	img = Image.new("RGB", (width, height), color=(18, 18, 22))
	draw = ImageDraw.Draw(img)
	draw.rectangle([(0, height-10), (width, height)], fill=(255, 70, 85))
	img.save(path)
	return path