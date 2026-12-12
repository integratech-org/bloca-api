import random
from datetime import timedelta

from django.utils import timezone
from factory.declarations import LazyAttribute
from factory.declarations import LazyFunction
from factory.declarations import Sequence
from factory.django import DjangoModelFactory
from factory.faker import Faker
from factory.fuzzy import FuzzyChoice

from apps.machines.factories import MachineFactory
from apps.users.factories import UserFactory

from .models import Batch


class BatchFactory(DjangoModelFactory):
    class Meta:  # pyright: ignore[reportIncompatibleVariableOverride]
        model = Batch

    batch_id = Sequence(lambda n: f"BATCH-{n:08d}")
    machine = LazyAttribute(lambda o: MachineFactory())
    user = LazyAttribute(
        lambda o: UserFactory() if random.choice([True, False]) else None  # noqa: S311
    )
    status = FuzzyChoice([Batch.Status.ENDED, Batch.Status.ABORTED])
    started_at = LazyFunction(
        lambda: timezone.now() - timedelta(hours=random.randint(1, 72))  # noqa: S311
    )
    ended_at = LazyAttribute(
        lambda o: o.started_at + timedelta(minutes=random.randint(30, 180))  # noqa: S311
    )
    ldpe_pct = Faker("pyfloat", min_value=10.0, max_value=50.0, right_digits=2)
    strength_mpa = Faker("pyfloat", min_value=15.0, max_value=35.0, right_digits=2)
    strength_model_version = Faker("bothify", text="v#.#.#")
    surface_ok = Faker("boolean")
    surface_score = Faker("pyfloat", min_value=0.5, max_value=1.0, right_digits=2)
    surface_model_version = Faker("bothify", text="v#.#.#")
