"""YouTube provider adapter. PublishingService is the mandatory gate."""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
from dataclasses import replace
from dotenv import load_dotenv

try:
    from .publishing import ApprovalStore, ProviderAccessDenied, PublicationPermit, PublicationRequest
except ImportError:  # direct script execution
    from publishing import ApprovalStore, ProviderAccessDenied, PublicationPermit, PublicationRequest

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(BASE_DIR, ".env"))
TOKEN_FILE = os.path.join(BASE_DIR, ".yt_token.json")
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


class YouTubeProvider:
    """Provider adapter that accepts only a service-issued publication permit."""
    def __init__(self, approval_store: ApprovalStore):
        self.approval_store = approval_store

    def _authenticated_service(self):
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build
        if not os.path.exists(TOKEN_FILE): raise ProviderAccessDenied("OAuth token is unavailable; provider access is denied.")
        with open(TOKEN_FILE, encoding="utf-8") as token_file: credentials = Credentials.from_authorized_user_info(json.load(token_file), SCOPES)
        if credentials.expired and credentials.refresh_token: credentials.refresh(Request())
        if not credentials.valid: raise ProviderAccessDenied("OAuth credentials are invalid.")
        return build("youtube", "v3", credentials=credentials)

    def publish(self, request: PublicationRequest, permit: PublicationPermit) -> str:
        # Snapshot the rendered bytes first: the provider uploads this verified
        # copy, never a source path that may change during the upload.
        with tempfile.TemporaryDirectory(prefix="contentforge-publish-") as directory:
            snapshot_path = os.path.join(directory, "approved-video.mp4")
            shutil.copyfile(request.video_path, snapshot_path)
            snapshot_request = replace(request, video_path=snapshot_path)
            if snapshot_request.fingerprint() != permit.revision:
                raise ProviderAccessDenied("Artifact changed after approval; new approval is required.")
            self.approval_store.verify_active_reservation(snapshot_request, permit)
            youtube = self._authenticated_service()
            from googleapiclient.http import MediaFileUpload
            media = MediaFileUpload(snapshot_path, mimetype="video/mp4", resumable=True)
            operation = youtube.videos().insert(part="snippet,status", body=snapshot_request.metadata.provider_payload(), media_body=media)
            response = None
            while response is None: _, response = operation.next_chunk()
            return str(response["id"])


def upload_video(*args, **kwargs):
    """Removed unsafe legacy API; callers must use PublishingService."""
    raise ProviderAccessDenied("Direct YouTube publishing is disabled; use PublishingService with approval.")


if __name__ == "__main__":
    print("Шууд YouTube upload хаалттай. PublishingService approval шаардлагатай.")
    sys.exit(2)
