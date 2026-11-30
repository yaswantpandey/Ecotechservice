"""Optional: copy an output folder to Google Drive (OAuth, runs on your own computer).

One-time setup: create an OAuth client of type 'Desktop app' in Google Cloud Console, enable the Drive API,
download it as credentials.json into this folder. The first run opens a browser to approve access.
"""
from pathlib import Path

SCOPES = ["https://www.googleapis.com/auth/drive.file"]


def _service():
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
    creds = Credentials.from_authorized_user_file("token.json", SCOPES) if Path("token.json").exists() else None
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            creds = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES).run_local_server(port=0)
        Path("token.json").write_text(creds.to_json())
    return build("drive", "v3", credentials=creds)


def upload_folder(folder, parent_id):
    from googleapiclient.http import MediaFileUpload
    svc = _service()
    folder = Path(folder)
    meta = {"name": folder.name, "mimeType": "application/vnd.google-apps.folder"}
    if parent_id:
        meta["parents"] = [parent_id]
    fid = svc.files().create(body=meta, fields="id").execute()["id"]
    for f in sorted(folder.iterdir()):
        if f.is_file():
            svc.files().create(body={"name": f.name, "parents": [fid]},
                               media_body=MediaFileUpload(str(f), resumable=True), fields="id").execute()
    return f"https://drive.google.com/drive/folders/{fid}"
