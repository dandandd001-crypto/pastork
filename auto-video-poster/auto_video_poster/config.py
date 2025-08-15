import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

@dataclass
class AppConfig:
	openai_api_key: str
	pexels_api_key: str | None
	output_dir: Path
	yt_client_secret_file: Path | None
	yt_tokens_file: Path
	yt_category_id: str


def load_config() -> AppConfig:
	openai_api_key = os.getenv("OPENAI_API_KEY", "").strip()
	if not openai_api_key:
		raise RuntimeError("OPENAI_API_KEY is required in .env")

	pexels_api_key = os.getenv("PEXELS_API_KEY")
	output_dir = Path(os.getenv("OUTPUT_DIR", "outputs")).absolute()
	output_dir.mkdir(parents=True, exist_ok=True)

	yt_client_secret_file_env = os.getenv("YOUTUBE_CLIENT_SECRET_FILE", "").strip()
	yt_client_secret_file = Path(yt_client_secret_file_env).absolute() if yt_client_secret_file_env else None
	yt_tokens_file = Path(os.getenv("YOUTUBE_TOKENS_FILE", "secrets/youtube_tokens.json")).absolute()
	yt_tokens_file.parent.mkdir(parents=True, exist_ok=True)
	yt_category_id = os.getenv("YOUTUBE_CATEGORY_ID", "26")

	return AppConfig(
		openai_api_key=openai_api_key,
		pexels_api_key=pexels_api_key,
		output_dir=output_dir,
		yt_client_secret_file=yt_client_secret_file,
		yt_tokens_file=yt_tokens_file,
		yt_category_id=yt_category_id,
	)