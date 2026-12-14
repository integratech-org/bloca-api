from io import BytesIO

from allauth.account.models import EmailAddress
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import UploadedFile  # noqa: TC002
from django.db import IntegrityError
from django.db import transaction
from django.shortcuts import get_object_or_404
from ninja.errors import HttpError
from PIL import Image
from rolepermissions.roles import assign_role

from .filters import UserFilterSchema  # noqa: TC001
from .models import User
from .schemas import UserCreateIn  # noqa: TC001
from .tasks import send_verification_email


class UsersService:
    def list_users(self, filters: UserFilterSchema | None):
        users = User.objects.all_with_deleted()  # pyright: ignore[reportAttributeAccessIssue]
        if filters:
            return filters.filter(users)
        return users.filter(deleted_at__isnull=True)

    def get_user(self, user_id: int) -> User:
        return get_object_or_404(User, id=user_id)

    def disable_user(self, user_id: int) -> None:
        user = get_object_or_404(User, id=user_id)
        user.is_active = False
        user.save(update_fields=["is_active", "updated_at"])

    def enable_user(self, user_id: int) -> None:
        user = get_object_or_404(User, id=user_id)
        user.is_active = True
        user.save(update_fields=["is_active", "updated_at"])

    def delete_user(self, user_id: int) -> None:
        get_object_or_404(User, id=user_id).delete()

    def restore_user(self, user_id: int) -> None:
        user = get_object_or_404(User.objects.deleted_set(), id=user_id)  # pyright: ignore[reportAttributeAccessIssue]
        try:
            with transaction.atomic():
                user.undelete()
        except IntegrityError:
            raise HttpError(409, "User email already in use") from None

    @transaction.atomic
    def create_user(self, payload: UserCreateIn) -> User:
        if User.objects.all_with_deleted().filter(email__iexact=payload.email).exists():  # pyright: ignore[reportAttributeAccessIssue]
            raise HttpError(409, "User with this email already exists.")

        user = User.objects.create_user(
            username=payload.email,
            email=payload.email,
            first_name=payload.first_name,
            last_name=payload.last_name,
            password=payload.last_name,
        )

        email_address = EmailAddress.objects.create(
            user=user,
            email=payload.email,
            verified=False,
            primary=True,
        )

        assign_role(user, payload.role)

        transaction.on_commit(lambda: send_verification_email.delay(email_address.pk))

        return user

    def upload_avatar(self, user_id: int, file: UploadedFile) -> User:
        user = get_object_or_404(User, id=user_id)

        allowed_types = ["image/jpeg", "image/jpg", "image/png", "image/webp"]
        if file.content_type not in allowed_types:
            raise HttpError(
                400, "Invalid file type. Only JPEG, PNG, and WebP are allowed."
            )

        max_size = 5 * 1024 * 1024
        if file.size and file.size > max_size:
            raise HttpError(400, "File size exceeds 5MB limit.")

        # Store old avatar for cleanup
        old_avatar = user.avatar

        # Process and save avatar
        processed_file = self._process_avatar_image(file, user.id)
        user.avatar.save(f"{user.id}.webp", processed_file, save=False)
        user.save(update_fields=["avatar", "updated_at"])

        # Clean up old avatar
        if old_avatar:
            old_avatar.delete(save=False)

        return user

    def delete_avatar(self, user_id: int) -> User:
        user = get_object_or_404(User, id=user_id)

        if user.avatar:
            user.avatar.delete(save=True)

        return user

    def _process_avatar_image(self, file: UploadedFile, user_id: int) -> ContentFile:
        img = Image.open(file)

        # Convert to RGB if needed
        if img.mode in ("RGBA", "LA", "P"):
            background = Image.new("RGB", img.size, (255, 255, 255))
            if img.mode == "RGBA":
                background.paste(img, mask=img.split()[-1])
            else:
                background.paste(img)
            img = background  # type: ignore[assignment]

        # Resize
        max_size = (512, 512)
        img.thumbnail(max_size, Image.Resampling.LANCZOS)

        # Convert to WebP
        output = BytesIO()
        img.save(output, format="WEBP", quality=85, optimize=True)
        output.seek(0)

        return ContentFile(output.read())
