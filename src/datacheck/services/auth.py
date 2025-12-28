"""Google OAuth helper service."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from hashlib import sha256
import hmac
from secrets import token_urlsafe

from google.auth.transport.requests import Request
from google.oauth2 import id_token
from google_auth_oauthlib.flow import Flow

from config.settings import Settings
from datacheck.models.session_state import AuthenticatedUser

LOGGER = logging.getLogger(__name__)

SCOPES = [
    "openid",
    "https://www.googleapis.com/auth/userinfo.email",
    "https://www.googleapis.com/auth/userinfo.profile",
]


class AuthError(Exception):
    """Generic auth error."""


class DomainNotAllowedError(AuthError):
    """Raised when the email domain is not allowed."""


@dataclass
class AuthRequest:
    url: str
    state: str


class AuthService:
    """Encapsulates Google OAuth 2.0 logic."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def _state_signing_key(self) -> bytes:
        # Reuse google client secret as an HMAC key for stateless OAuth state validation.
        # This avoids relying on Streamlit session_state, which can be lost across redirects.
        return self.settings.google_client_secret.get_secret_value().encode("utf-8")

    def _sign_state(self, payload: str) -> str:
        sig = hmac.new(self._state_signing_key(), payload.encode("utf-8"), sha256).hexdigest()
        return sig

    def _make_state(self) -> str:
        ts = str(int(time.time()))
        nonce = token_urlsafe(16)
        payload = f"{ts}.{nonce}"
        return f"{payload}.{self._sign_state(payload)}"

    def _verify_state(self, state: str) -> bool:
        # Format: "{ts}.{nonce}.{hex_hmac_sha256(ts.nonce)}"
        parts = state.split(".")
        if len(parts) != 3:
            return False
        ts_s, nonce, sig = parts
        if not ts_s.isdigit() or not nonce or not sig:
            return False
        try:
            ts = int(ts_s)
        except ValueError:
            return False
        # 10 minutes validity window
        if abs(int(time.time()) - ts) > 600:
            return False
        payload = f"{ts_s}.{nonce}"
        expected = self._sign_state(payload)
        return hmac.compare_digest(expected, sig)

    def _client_config(self) -> dict:
        return {
            "web": {
                "client_id": self.settings.google_client_id,
                "client_secret": self.settings.google_client_secret.get_secret_value(),
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "redirect_uris": [self.settings.google_redirect_uri],
            }
        }

    def build_flow(self, state: str | None = None) -> Flow:
        return Flow.from_client_config(
            self._client_config(),
            scopes=SCOPES,
            redirect_uri=self.settings.google_redirect_uri,
            state=state,
        )

    def create_login_request(self) -> AuthRequest:
        signed_state = self._make_state()
        flow = self.build_flow(state=signed_state)
        auth_url, state = flow.authorization_url(
            access_type="offline",
            include_granted_scopes="true",
            prompt="consent",
        )
        LOGGER.debug("생성된 OAuth state=%s", state)
        return AuthRequest(url=auth_url, state=state)

    def fetch_user(self, code: str, state: str) -> AuthenticatedUser:
        if not self._verify_state(state):
            raise AuthError("OAuth state 검증에 실패했습니다.")

        flow = self.build_flow(state=state)
        flow.fetch_token(code=code)
        credentials = flow.credentials
        if not credentials or not credentials.id_token:
            raise AuthError("ID Token을 찾을 수 없습니다.")

        request = Request()
        token_info = id_token.verify_oauth2_token(
            credentials.id_token, request, self.settings.google_client_id
        )
        email = token_info["email"]
        if "@" not in email:
            raise AuthError("유효한 이메일 형식이 아닙니다.")

        allowed_domain_raw = self.settings.allowed_domain
        if allowed_domain_raw:
            allowed_domain = allowed_domain_raw.strip().lower().lstrip("@")
            if not allowed_domain:
                raise AuthError("ALLOWED_DOMAIN 환경 변수가 비어 있습니다.")

            email_domain = email.rsplit("@", 1)[-1].strip().lower()
            if email_domain != allowed_domain:
                raise DomainNotAllowedError(
                    f"@{allowed_domain} 도메인 사용자만 접근 가능합니다."
                )

        LOGGER.info("인증 성공: %s", email)
        return AuthenticatedUser(
            email=email,
            name=token_info.get("name"),
            picture=token_info.get("picture"),
        )

