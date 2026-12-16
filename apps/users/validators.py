from typing import Annotated

from ninja import UploadedFile
from ninja.errors import HttpError
from PIL import Image
from PIL import UnidentifiedImageError
from pydantic import AfterValidator


def validate_avatar(file: UploadedFile) -> UploadedFile:

    if file.size is None or file.size > 5 * 1024 * 1024:
        raise HttpError(
            413,
            "File size exceeds the maximum allowed limit of 5 MB.",
        )

    try:
        with Image.open(file, formats=("JPEG", "PNG", "WEBP")) as img:
            img.verify()
    except UnidentifiedImageError:
        raise HttpError(
            415,
            "Unsupported file format. Allowed formats are JPEG, PNG, and WEBP.",
        ) from None
    except Image.DecompressionBombError:
        raise HttpError(
            413,
            "Image dimensions exceed the maximum allowed limit.",
        ) from None
    except OSError, SyntaxError:
        raise HttpError(
            422,
            "The uploaded file is corrupted or is not a valid image.",
        ) from None

    file.seek(0)  # Reset file pointer after validation

    return file


AvatarUpload = Annotated[UploadedFile, AfterValidator(validate_avatar)]
