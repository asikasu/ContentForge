"""Fail-closed local publishing boundary for Phase 1.

The JSON store is protected by an advisory exclusive lock and atomic replace on
one local filesystem. It prevents cooperating local processes from publishing
the same revision twice. It cannot prove a provider-timeout outcome; those
cases intentionally require human reconciliation rather than automatic retry.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import errno
import time
import uuid
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Protocol

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_STATE_DIR = BASE_DIR / "output" / "publishing"


class PublishingError(RuntimeError): pass
class ApprovalRequired(PublishingError): pass
class StaleApproval(PublishingError): pass
class DuplicatePublication(PublishingError): pass
class AmbiguousPublication(PublishingError): pass
class StorageError(PublishingError): pass
class ProviderAccessDenied(PublishingError): pass
class RetryableProviderFailure(PublishingError):
    """Only providers that know no publication occurred may raise this."""


def redact_secrets(value: object) -> str:
    return re.sub(r"(?i)(api[_-]?key|client[_-]?secret|refresh[_-]?token|access[_-]?token|password)\s*[=:]\s*[^\s,;]+", r"\1=[REDACTED]", str(value))


def _sha256_file(path: str | os.PathLike[str] | None) -> str | None:
    if not path:
        return None
    item = Path(path)
    if not item.is_file():
        raise PublishingError(f"Artifact not found: {item}")
    digest = hashlib.sha256()
    with item.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


@dataclass(frozen=True)
class PublicationMetadata:
    title: str
    description: str
    tags: tuple[str, ...] = ()
    category_id: str = "28"
    privacy_status: str = "private"
    default_language: str = "en"

    def __post_init__(self) -> None:
        if self.privacy_status not in {"private", "unlisted", "public"}:
            raise PublishingError("Unsupported privacy status.")

    def provider_payload(self) -> dict[str, Any]:
        return {"snippet": {"title": self.title[:100], "description": self.description[:5000], "tags": list(self.tags[:30]), "categoryId": self.category_id, "defaultLanguage": self.default_language}, "status": {"privacyStatus": self.privacy_status, "selfDeclaredMadeForKids": False, "madeForKids": False}}


@dataclass(frozen=True)
class PublicationRequest:
    target: str
    script_path: str
    video_path: str
    metadata: PublicationMetadata
    subtitle_path: str | None = None

    def fingerprint(self) -> str:
        payload = {"target": self.target, "script_sha256": _sha256_file(self.script_path), "subtitle_sha256": _sha256_file(self.subtitle_path), "video_sha256": _sha256_file(self.video_path), "metadata": asdict(self.metadata)}
        return hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class Approval:
    id: str
    target: str
    revision: str
    approved_by: str
    approved_at: str


@dataclass(frozen=True)
class PublicationPermit:
    target: str
    revision: str
    idempotency_key: str


class ApproverAuthorizer(Protocol):
    def is_authorized(self, approver_id: str, target: str) -> bool: ...


class DenyAllApproverAuthorizer:
    """Production default until a real authenticated authorizer is supplied."""
    def is_authorized(self, approver_id: str, target: str) -> bool:
        return False


class ApprovalStore:
    def __init__(self, state_dir: Path | str = DEFAULT_STATE_DIR, lock_timeout: float = 2.0, authorizer: ApproverAuthorizer | None = None):
        self.state_dir, self.lock_timeout, self.authorizer = Path(state_dir), lock_timeout, authorizer or DenyAllApproverAuthorizer()
        self.state_file, self.lock_file = self.state_dir / "state.json", self.state_dir / "state.lock"

    @contextmanager
    def _locked(self):
        try: self.state_dir.mkdir(parents=True, exist_ok=True)
        except OSError as error: raise StorageError(redact_secrets(error)) from error
        deadline, descriptor = time.monotonic() + self.lock_timeout, None
        while descriptor is None:
            try:
                descriptor = os.open(self.lock_file, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(descriptor, str(os.getpid()).encode("ascii"))
            except FileExistsError:
                try:
                    stale_pid = int(self.lock_file.read_text(encoding="ascii").strip())
                    try: os.kill(stale_pid, 0)
                    except OSError as error:
                        # Windows reports a nonexistent PID from ``os.kill(pid, 0)``
                        # as either ERROR_INVALID_PARAMETER (87) or its mapped
                        # errno, EINVAL.  Signal zero is always valid here, so EINVAL
                        # on Windows identifies a dead process rather than a bad
                        # signal.  Access denied still means another process may own
                        # the lock and must never be removed.
                        missing_process = (
                            error.errno == errno.ESRCH
                            or getattr(error, "winerror", None) == 87
                            or (os.name == "nt" and error.errno == errno.EINVAL)
                        )
                        if not isinstance(error, PermissionError) and missing_process:
                            self.lock_file.unlink(); continue
                except (OSError, ValueError):
                    pass
                if time.monotonic() >= deadline: raise StorageError("Timed out acquiring publication-state lock.")
                time.sleep(0.01)
            except OSError as error: raise StorageError(redact_secrets(error)) from error
        try: yield
        finally:
            os.close(descriptor)
            try: self.lock_file.unlink()
            except FileNotFoundError: pass

    def _read_state(self) -> dict[str, Any]:
        if not self.state_file.exists(): return {"approvals": [], "publications": {}}
        try:
            state = json.loads(self.state_file.read_text(encoding="utf-8"))
            if not isinstance(state.get("approvals"), list) or not isinstance(state.get("publications"), dict): raise ValueError("invalid state shape")
            return state
        except (OSError, ValueError, json.JSONDecodeError) as error:
            raise StorageError("Publication state is unreadable; refusing to publish.") from error

    def _write_state(self, state: dict[str, Any]) -> None:
        temporary = self.state_dir / f"state.{uuid.uuid4().hex}.tmp"
        try:
            temporary.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
            os.replace(temporary, self.state_file)
        except OSError as error:
            try: temporary.unlink(missing_ok=True)
            except OSError: pass
            raise StorageError(redact_secrets(error)) from error

    def approve(self, request: PublicationRequest, approver_id: str) -> Approval:
        if not self.authorizer.is_authorized(approver_id, request.target): raise ApprovalRequired("Approver is not authorized for this target.")
        approval = Approval(str(uuid.uuid4()), request.target, request.fingerprint(), approver_id, datetime.now(timezone.utc).isoformat())
        with self._locked():
            state = self._read_state(); state["approvals"].append(asdict(approval)); self._write_state(state)
        return approval

    def reserve(self, request: PublicationRequest, approval_id: str | None) -> PublicationPermit:
        revision = request.fingerprint()
        key = f"{request.target}:{revision}"
        with self._locked():
            state = self._read_state()
            approval = next((Approval(**item) for item in state["approvals"] if item.get("id") == approval_id), None)
            if not approval or approval.target != request.target: raise ApprovalRequired("Publication requires approval for this exact target.")
            if approval.revision != revision: raise StaleApproval("Approved content changed; new approval is required.")
            if key in state["publications"]: raise DuplicatePublication(f"Publication already reserved or completed: {state['publications'][key]['state']}")
            entry = {"target": request.target, "revision": revision, "approval_id": approval.id, "idempotency_key": str(uuid.uuid4()), "state": "publishing", "attempts": 0, "created_at": datetime.now(timezone.utc).isoformat()}
            state["publications"][key] = entry; self._write_state(state)
        return PublicationPermit(request.target, revision, entry["idempotency_key"])

    def verify_active_reservation(self, request: PublicationRequest, permit: PublicationPermit) -> None:
        """Validate persisted approval and reservation immediately before OAuth."""
        revision = request.fingerprint()
        key = f"{request.target}:{revision}"
        with self._locked():
            state = self._read_state(); entry = state["publications"].get(key)
            if not entry or entry.get("state") != "publishing" or entry.get("idempotency_key") != permit.idempotency_key:
                raise ProviderAccessDenied("Active publication reservation is required.")
            approval = next((Approval(**item) for item in state["approvals"] if item.get("id") == entry.get("approval_id")), None)
            if not approval or approval.target != request.target or approval.revision != revision:
                raise ProviderAccessDenied("Persisted approval does not match this publication request.")

    def transition(self, permit: PublicationPermit, state_name: str, **details: Any) -> None:
        key = f"{permit.target}:{permit.revision}"
        with self._locked():
            state = self._read_state(); entry = state["publications"].get(key)
            if not entry or entry.get("idempotency_key") != permit.idempotency_key: raise StorageError("Publication reservation is missing or changed.")
            entry.update(details, state=state_name, updated_at=datetime.now(timezone.utc).isoformat()); self._write_state(state)


class PublishingService:
    def __init__(self, store: ApprovalStore, sleep: Callable[[float], None] = time.sleep): self.store, self.sleep = store, sleep

    def publish(self, request: PublicationRequest, approval_id: str | None, provider_publish: Callable[[PublicationRequest, PublicationPermit], str], retries: int = 0) -> str:
        permit = self.store.reserve(request, approval_id)
        for attempt in range(retries + 1):
            try:
                provider_id = provider_publish(request, permit)
                try:
                    self.store.transition(permit, "published", provider_id=provider_id, attempts=attempt + 1)
                except StorageError as error:
                    raise AmbiguousPublication("Provider may have published but local persistence failed; reconciliation is required.") from error
                return provider_id
            except TimeoutError as error:
                try: self.store.transition(permit, "ambiguous", error=redact_secrets(error), attempts=attempt + 1)
                except StorageError as storage_error: raise AmbiguousPublication("Timeout outcome could not be persisted; reconciliation is required.") from storage_error
                raise AmbiguousPublication("Provider timeout may have created a publication; reconciliation is required.") from error
            except RetryableProviderFailure as error:
                if attempt < retries: self.sleep(2 ** attempt); continue
                self.store.transition(permit, "failed", error=redact_secrets(error), attempts=attempt + 1); raise
            except AmbiguousPublication:
                raise
            except Exception as error:
                try:
                    self.store.transition(permit, "failed", error=redact_secrets(error), attempts=attempt + 1)
                except StorageError as storage_error:
                    raise AmbiguousPublication("Provider failure could not be recorded; reconciliation is required.") from storage_error
                raise PublishingError(f"Provider failed without retry: {redact_secrets(error)}") from error
