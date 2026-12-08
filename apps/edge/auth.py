from ninja.security import HttpBearer

from apps.common.utils import hash_token
from apps.machines.models import Machine


class MachineTokenAuth(HttpBearer):
    def authenticate(self, request, token):
        return Machine.objects.filter(token_hash=hash_token(token)).first()


machine_auth = MachineTokenAuth()
