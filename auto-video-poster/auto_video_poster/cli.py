from __future__ import annotations
import argparse
from pathlib import Path
from typing import List
import tempfile
import shutil
import os
from rich import print

from .config import load_config
from .generate_script import generate_script
from .tts import synthesize_tts
from .assets import fetch_broll_videos, create_fallback_background
from .compose import compose_vertical_video
from .uploader import upload_to_youtube, ensure_youtube_auth

import requests


def _download_file(url: str, dest: Path):
	r = requests.get(url, timeout=60, stream=True)
	r.raise_for_status()
	with dest.open("wb") as f:
		for chunk in r.iter_content(chunk_size=8192):
			if chunk:
				f.write(chunk)


def main():
	parser = argparse.ArgumentParser(description="Auto Video Poster")
	parser.add_argument("--prompt", type=str, help="Prompt/topic for the video")
	parser.add_argument("--out_name", type=str, default=None, help="Output filename")
	parser.add_argument("--voice", type=str, default="alloy", help="OpenAI TTS voice")
	parser.add_argument("--duration_s", type=int, default=60)
	parser.add_argument("--upload", type=str, choices=["youtube"], default=None)
	parser.add_argument("--video", type=str, default=None, help="Path to existing video to upload")
	parser.add_argument("--title", type=str, default=None)
	parser.add_argument("--description", type=str, default="")
	parser.add_argument("--tags", type=str, default="")
	parser.add_argument("--auth_youtube", action="store_true")
	args = parser.parse_args()

	cfg = load_config()

	if args.auth_youtube:
		if not cfg.yt_client_secret_file or not cfg.yt_client_secret_file.exists():
			raise SystemExit("Missing YOUTUBE_CLIENT_SECRET_FILE for auth")
		ensure_youtube_auth(cfg.yt_client_secret_file, cfg.yt_tokens_file)
		print("[green]YouTube auth complete.[/green]")
		return

	if args.video and args.upload:
		video_path = Path(args.video)
		if not video_path.exists():
			raise SystemExit(f"Video not found: {video_path}")
		if args.upload == "youtube":
			if not cfg.yt_client_secret_file:
				raise SystemExit("Set YOUTUBE_CLIENT_SECRET_FILE in .env for uploads")
			resp = upload_to_youtube(
				video_path=video_path,
				title=args.title or video_path.stem,
				description=args.description or "",
				tags=[t.strip() for t in args.tags.split(",") if t.strip()],
				category_id=cfg.yt_category_id,
				client_secret_file=cfg.yt_client_secret_file,
				tokens_file=cfg.yt_tokens_file,
			)
			print("[green]Uploaded to YouTube.[/green]")
		return

	if not args.prompt:
		raise SystemExit("--prompt is required when generating a new video")

	out_name = args.out_name or f"video_{abs(hash(args.prompt)) % 10_000_000}.mp4"
	out_path = (cfg.output_dir / out_name).absolute()

	print("[cyan]Generating script...[/cyan]")
	script_text, segments = generate_script(cfg.openai_api_key, args.prompt, args.duration_s)

	print("[cyan]Synthesizing voiceover...[/cyan]")
	voice_path = cfg.output_dir / "voiceover.wav"
	voice_path = synthesize_tts(cfg.openai_api_key, script_text, voice=args.voice, out_path=voice_path)

	print("[cyan]Fetching b-roll...[/cyan]")
	broll_urls = fetch_broll_videos(cfg.pexels_api_key, args.prompt, max_results=4)
	broll_paths: List[Path] = []
	with tempfile.TemporaryDirectory() as td:
		tmp = Path(td)
		for i, url in enumerate(broll_urls):
			try:
				dp = tmp / f"broll_{i}.mp4"
				_download_file(url, dp)
				broll_paths.append(dp)
			except Exception:
				continue
		if not broll_paths:
			fallback = tmp / "bg.png"
			create_fallback_background(fallback)
			broll_paths.append(fallback)

	print("[cyan]Composing video... this may take a minute[/cyan]")
	compose_vertical_video(script_text, segments, voice_path, broll_paths, out_path)
	print(f"[green]Saved video to {out_path}[/green]")

	if args.upload == "youtube":
		if not cfg.yt_client_secret_file:
			raise SystemExit("Set YOUTUBE_CLIENT_SECRET_FILE in .env for uploads")
		upload_to_youtube(
			video_path=out_path,
			title=args.title or out_path.stem,
			description=args.description or "",
			tags=[t.strip() for t in args.tags.split(",") if t.strip()],
			category_id=cfg.yt_category_id,
			client_secret_file=cfg.yt_client_secret_file,
			tokens_file=cfg.yt_tokens_file,
		)
		print("[green]Uploaded to YouTube.[/green]")


if __name__ == "__main__":
	main()