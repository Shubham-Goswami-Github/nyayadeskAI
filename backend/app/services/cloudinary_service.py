
import cloudinary
import cloudinary.uploader
import cloudinary.api

from app.core.config import settings


cloudinary.config(
    cloud_name=settings.CLOUDINARY_CLOUD_NAME,
    api_key=settings.CLOUDINARY_API_KEY,
    api_secret=settings.CLOUDINARY_API_SECRET,
    secure=True
)


def test_cloudinary_connection():
    try:
        cloudinary.api.ping()
        print("Cloudinary connected successfully!")
        return True
    except Exception as e:
        print(f"Cloudinary connection failed: {e}")
        return False
