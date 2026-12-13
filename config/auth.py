from allauth.headless.contrib.ninja.security import XSessionTokenAuth


class SessionTokenAuth(XSessionTokenAuth):
    openapi_in = "header"
    openapi_name = "X-Session-Token"


x_session_token_auth = SessionTokenAuth()
