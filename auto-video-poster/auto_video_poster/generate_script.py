from typing import List, Tuple
from dataclasses import dataclass
from openai import OpenAI


@dataclass
class ScriptSegment:
	text: str
	duration_s: float


DEFAULT_SYSTEM = (
	"You are a world-class short-form video scriptwriter. "
	"Write punchy hooks, keep sentences short, and end with a strong call to action."
)


def generate_script(api_key: str, prompt: str, target_duration_s: int = 60) -> Tuple[str, List[ScriptSegment]]:
	client = OpenAI(api_key=api_key)
	words_target = max(60, int(target_duration_s * 2.2))
	user_prompt = (
		f"Topic: {prompt}\n"
		"Write a script for a vertical short video with:"
		"\n- A 1-sentence hook under 12 words"
		"\n- 4-6 concise points"
		"\n- Conversational tone"
		"\n- End with a motivating CTA"
		f"\nTarget length: {words_target} words (approx)."
	)

	completion = client.chat.completions.create(
		model="gpt-4o-mini",
		messages=[
			{"role": "system", "content": DEFAULT_SYSTEM},
			{"role": "user", "content": user_prompt},
		],
		temperature=0.8,
	)
	full_text = completion.choices[0].message.content.strip()
	# Simple sentence segmentation for captioning estimates
	sentences = [s.strip() for s in full_text.replace("\n", " ").split(".") if s.strip()]
	segments: List[ScriptSegment] = [
		ScriptSegment(text=s + ("." if not s.endswith("!") and not s.endswith("?") else ""), duration_s=max(1.0, len(s.split()) / 2.4))
		for s in sentences
	]
	return full_text, segments