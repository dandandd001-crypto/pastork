from pathlib import Path
from openai import OpenAI


def synthesize_tts(api_key: str, text: str, voice: str = "alloy", out_path: Path | None = None) -> Path:
	client = OpenAI(api_key=api_key)
	if out_path is None:
		out_path = Path.cwd() / "voiceover.wav"

	with client.audio.speech.with_streaming_response.create(
		model="gpt-4o-mini-tts",
		voice=voice,
		input=text,
		format="wav",
	) as response:
		response.stream_to_file(str(out_path))
	return out_path