"""Private resume storage with Cloudinary support and a local development fallback."""
import os
from pathlib import Path
import time
from urllib.request import urlopen

import cloudinary
import cloudinary.uploader
import cloudinary.utils
from flask import current_app


class ResumeStorageError(RuntimeError):
    pass


def _cloudinary_configured():
    values = (
        current_app.config.get("CLOUDINARY_CLOUD_NAME", ""),
        current_app.config.get("CLOUDINARY_API_KEY", ""),
        current_app.config.get("CLOUDINARY_API_SECRET", ""),
    )
    if any(values) and not all(values):
        raise ResumeStorageError("Cloudinary configuration is incomplete")
    if not all(values):
        return False
    cloudinary.config(cloud_name=values[0], api_key=values[1], api_secret=values[2], secure=True)
    return True


def save_resume(data, filename, stored_name):
    try:
        if _cloudinary_configured():
            result = cloudinary.uploader.upload(
                data,
                resource_type="raw",
                type="authenticated",
                folder="imedplacenex-flow/resumes",
                public_id=stored_name,
                use_filename=False,
                unique_filename=False,
            )
            return {
                "storage_provider": "cloudinary",
                "public_id": result["public_id"],
                "file_url": result.get("secure_url", ""),
            }

        root = Path(current_app.config["UPLOAD_FOLDER"]).resolve()
        root.mkdir(parents=True, exist_ok=True)
        safe_name = Path(stored_name).name
        destination = (root / safe_name).resolve()
        if destination.parent != root:
            raise ResumeStorageError("Invalid resume file name")
        destination.write_bytes(data)
        return {"storage_provider": "local", "public_id": safe_name, "file_url": ""}
    except ResumeStorageError:
        raise
    except Exception as exc:
        current_app.logger.exception("Resume upload failed")
        raise ResumeStorageError("Resume storage is unavailable") from exc


def load_resume(document):
    try:
        if document.get("storage_provider") == "cloudinary":
            if not _cloudinary_configured():
                raise ResumeStorageError("Cloudinary is not configured for resume downloads")
            signed_url = cloudinary.utils.private_download_url(
                document["public_id"],
                format=None,
                resource_type="raw",
                type="authenticated",
                expires_at=int(time.time()) + 300,
            )
            with urlopen(signed_url, timeout=20) as response:
                return response.read()

        root = Path(current_app.config["UPLOAD_FOLDER"]).resolve()
        path = (root / Path(document["public_id"]).name).resolve()
        if path.parent != root:
            raise ResumeStorageError("Invalid resume file reference")
        return path.read_bytes()
    except ResumeStorageError:
        raise
    except Exception as exc:
        current_app.logger.exception("Resume download failed")
        raise ResumeStorageError("Resume file is unavailable") from exc


def delete_resume(document):
    try:
        if document.get("storage_provider") == "cloudinary":
            if _cloudinary_configured():
                cloudinary.uploader.destroy(
                    document["public_id"], resource_type="raw", type="authenticated", invalidate=True
                )
            return
        root = Path(current_app.config["UPLOAD_FOLDER"]).resolve()
        path = (root / Path(document.get("public_id", "")).name).resolve()
        if path.parent == root:
            path.unlink(missing_ok=True)
    except Exception:
        current_app.logger.exception("Old resume cleanup failed")
