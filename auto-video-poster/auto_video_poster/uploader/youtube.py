from __future__ import annotations
from pathlib import Path
from typing import List, Optional
import json
import os

from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload


SCOPES = [
	"https://www.googleapis.com/auth/youtube.upload",
]


def ensure_youtube_auth(client_secret_file: Path, tokens_file: Path) -> Credentials:
	creds = None
	if tokens_file.exists():
		creds = Credentials.from_authorized_user_file(str(tokens_file), SCOPES)
	if creds and creds.valid:
		return creds
	if creds and creds.expired and creds.refresh_token:
		creds.refresh(Request())
		with tokens_file.open("w") as f:
			f.write(creds.to_json())
		return creds

	flow = InstalledAppFlow.from_client_secrets_file(str(client_secret_file), SCOPES)
	creds = flow.run_console()
	with tokens_file.open("w") as f:
		f.write(creds.to_json())
	return creds


def upload_to_youtube(
	video_path: Path,
	title: str,
	description: str = "",
	tags: Optional[List[str]] = None,
	category_id: str = "26",
	privacy_status: str = "public",
	client_secret_file: Optional[Path] = None,
	tokens_file: Optional[Path] = None,
):
	if client_secret_file is None or tokens_file is None:
		raise RuntimeError("YouTube client secret file and tokens file must be provided")
	creds = ensure_youtube_auth(client_secret_file, tokens_file)
	youtube = build("youtube", "v3", credentials=creds)

	body = {
		"snippet": {
			"title": title,
			"description": description,
			"categoryId": category_id,
			"tags": tags or [],
		},
		"status": {"privacyStatus": privacy_status, "selfDeclaredMadeForKids": False},
	}
	media = MediaFileUpload(str(video_path), chunksize=-1, resumable=True, mimetype="video/*")
	request = youtube.videos().insert(part=",".join(body.keys()), body=body, media_body=media)
	response = None
	while response is None:
		status, response = request.next_chunk()
		if status:
			print(f"Upload progress: {int(status.progress()*100)}%")
	print("Upload complete.")
	return response