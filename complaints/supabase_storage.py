import os
import uuid
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
from django.conf import settings
from supabase import create_client

supabase_url = os.getenv('SUPABASE_URL', '')
supabase_service_key = os.getenv('SUPABASE_SERVICE_KEY', '')

is_supabase_configured = (
    supabase_url and 
    supabase_service_key and 
    'your-project-ref' not in supabase_url and
    supabase_service_key != 'your-service-role-key'
)

if is_supabase_configured:
    try:
        supabase = create_client(supabase_url, supabase_service_key)
    except Exception:
        supabase = None
else:
    supabase = None

BUCKET = os.getenv('SUPABASE_STORAGE_BUCKET', 'complaint-images')

def upload_image_to_supabase(image_file, folder='complaints') -> str:
    """
    Upload an image to Supabase Storage if configured.
    Otherwise, fall back to Django local default storage.
    Returns the public/local URL string.
    """
    ext = image_file.name.rsplit('.', 1)[-1].lower()
    unique_name = f"{uuid.uuid4().hex}.{ext}"
    filename = f"{folder}/{unique_name}"

    if supabase:
        try:
            content = image_file.read()
            image_file.seek(0)
            
            supabase.storage.from_(BUCKET).upload(
                path=filename,
                file=content,
                file_options={"content-type": f"image/{ext}"}
            )
            return supabase.storage.from_(BUCKET).get_public_url(filename)
        except Exception:
            # Fallback to local storage on exception
            pass

    # Local fallback
    image_file.seek(0)
    saved_path = default_storage.save(filename, ContentFile(image_file.read()))
    return f"{settings.MEDIA_URL}{saved_path}"

def delete_image_from_supabase(image_url: str):
    """Delete an image by its URL (handles both Supabase and local media)."""
    if not image_url:
        return

    # If it is a local media URL
    if image_url.startswith(settings.MEDIA_URL):
        relative_path = image_url[len(settings.MEDIA_URL):]
        if default_storage.exists(relative_path):
            default_storage.delete(relative_path)
        return

    # Otherwise try Supabase delete
    if supabase:
        try:
            path = image_url.split(f"{BUCKET}/")[-1]
            supabase.storage.from_(BUCKET).remove([path])
        except Exception:
            pass
