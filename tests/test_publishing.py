import threading
from pathlib import Path
import pytest
from scripts.publishing import (AmbiguousPublication, ApprovalRequired, ApprovalStore, DuplicatePublication, PublicationMetadata, PublicationPermit, PublicationRequest, PublishingService, ProviderAccessDenied, RetryableProviderFailure, StaleApproval, StorageError)

TARGET = "youtube:channel-1"

class AllowlistedAuthorizer:
    def __init__(self, permissions): self.permissions = permissions
    def is_authorized(self, approver_id, target): return (approver_id, target) in self.permissions

def request(tmp_path: Path, metadata=None, target=TARGET):
    script, subtitle, video = tmp_path / "script.txt", tmp_path / "subtitle.srt", tmp_path / "video.mp4"
    script.write_text("Сайн байна уу, Монгол контент.", encoding="utf-8")
    subtitle.write_text("1\n00:00:00,000 --> 00:00:01,000\nСайн байна уу\n", encoding="utf-8")
    video.write_bytes(b"safe-test-video")
    return PublicationRequest(target, str(script), str(video), metadata or PublicationMetadata("Title", "Description", ("tag",)), str(subtitle))

def approved(tmp_path, item=None):
    item = item or request(tmp_path); store = ApprovalStore(tmp_path / "state", authorizer=AllowlistedAuthorizer({("editor-1", item.target)}))
    approval = store.approve(item, "editor-1")
    return store, item, approval

def test_production_default_denies_arbitrary_approver(tmp_path):
    with pytest.raises(ApprovalRequired): ApprovalStore(tmp_path / "state").approve(request(tmp_path), "attacker")

def test_unapproved_and_wrong_target_never_call_provider(tmp_path):
    store, item, approval = approved(tmp_path); calls = []
    service = PublishingService(store, sleep=lambda _: None)
    with pytest.raises(ApprovalRequired): service.publish(item, None, lambda *_: calls.append(True))
    wrong = PublicationRequest("youtube:other", item.script_path, item.video_path, item.metadata, item.subtitle_path)
    with pytest.raises(ApprovalRequired): service.publish(wrong, approval.id, lambda *_: calls.append(True))
    assert calls == []

@pytest.mark.parametrize("change", ["script", "subtitle", "video", "metadata", "target"])
def test_every_approved_input_is_bound_to_revision(tmp_path, change):
    store, item, approval = approved(tmp_path)
    if change == "metadata": changed = PublicationRequest(item.target, item.script_path, item.video_path, PublicationMetadata("Changed", "Description"), item.subtitle_path)
    elif change == "target": changed = PublicationRequest("youtube:other", item.script_path, item.video_path, item.metadata, item.subtitle_path)
    else:
        path = Path(getattr(item, f"{change}_path")); path.write_bytes(path.read_bytes() + b" changed"); changed = item
    with pytest.raises(ApprovalRequired if change == "target" else StaleApproval): PublishingService(store).publish(changed, approval.id, lambda *_: "must-not-run")

def test_provider_receives_exact_approved_payload(tmp_path):
    metadata = PublicationMetadata("Exact title", "Exact description", ("one", "two"), "22", "unlisted", "mn-MN")
    store, item, approval = approved(tmp_path, request(tmp_path, metadata)); received = []
    assert PublishingService(store).publish(item, approval.id, lambda request, _: received.append(request.metadata.provider_payload()) or "id-1") == "id-1"
    assert received == [metadata.provider_payload()]

def test_direct_youtube_provider_call_cannot_access_oauth(tmp_path, monkeypatch):
    from scripts.upload_youtube import YouTubeProvider, upload_video
    store, item, approval = approved(tmp_path); accessed = []
    monkeypatch.setattr(YouTubeProvider, "_authenticated_service", lambda _: accessed.append(True))
    invalid = PublicationPermit(item.target, item.fingerprint(), "forged-key")
    with pytest.raises(ProviderAccessDenied): YouTubeProvider(store).publish(item, invalid)
    with pytest.raises(ProviderAccessDenied): upload_video()
    assert accessed == []

def test_video_mutation_after_reservation_cannot_reach_oauth(tmp_path, monkeypatch):
    from scripts.upload_youtube import YouTubeProvider
    store, item, approval = approved(tmp_path); permit = store.reserve(item, approval.id); accessed = []
    Path(item.video_path).write_bytes(b"changed-after-reservation")
    monkeypatch.setattr(YouTubeProvider, "_authenticated_service", lambda _: accessed.append(True))
    with pytest.raises(ProviderAccessDenied): YouTubeProvider(store).publish(item, permit)
    assert accessed == []

def test_persisted_approval_tampering_cannot_reach_oauth(tmp_path, monkeypatch):
    from scripts.upload_youtube import YouTubeProvider
    store, item, approval = approved(tmp_path); permit = store.reserve(item, approval.id); accessed = []
    state = store._read_state(); state["approvals"][0]["revision"] = "tampered"; store._write_state(state)
    monkeypatch.setattr(YouTubeProvider, "_authenticated_service", lambda _: accessed.append(True))
    with pytest.raises(ProviderAccessDenied): YouTubeProvider(store).publish(item, permit)
    assert accessed == []

def test_concurrent_requests_publish_once(tmp_path):
    store, item, approval = approved(tmp_path); barrier, calls, errors = threading.Barrier(2), [], []
    def worker():
        try: barrier.wait(); PublishingService(store).publish(item, approval.id, lambda *_: calls.append(True) or "id")
        except Exception as error: errors.append(error)
    threads = [threading.Thread(target=worker), threading.Thread(target=worker)]
    [thread.start() for thread in threads]; [thread.join() for thread in threads]
    assert calls == [True] and any(isinstance(error, DuplicatePublication) for error in errors)

def test_timeout_is_ambiguous_and_never_retried(tmp_path):
    store, item, approval = approved(tmp_path); calls = []
    def timeout(*_): calls.append(True); raise TimeoutError("network timeout")
    with pytest.raises(AmbiguousPublication): PublishingService(store).publish(item, approval.id, timeout, retries=2)
    assert calls == [True]

def test_confirmed_retryable_failure_retries(tmp_path):
    store, item, approval = approved(tmp_path); calls = []
    def flaky(*_):
        calls.append(True)
        if len(calls) == 1: raise RetryableProviderFailure("not submitted")
        return "id"
    assert PublishingService(store, sleep=lambda _: None).publish(item, approval.id, flaky, retries=1) == "id" and len(calls) == 2

def test_provider_success_then_local_persistence_failure_is_ambiguous(tmp_path, monkeypatch):
    store, item, approval = approved(tmp_path); original = store.transition
    def fail_published(permit, state_name, **details):
        if state_name == "published": raise StorageError("disk full")
        return original(permit, state_name, **details)
    monkeypatch.setattr(store, "transition", fail_published)
    with pytest.raises(AmbiguousPublication): PublishingService(store).publish(item, approval.id, lambda *_: "provider-id")

def test_corrupt_json_and_storage_error_fail_closed(tmp_path, monkeypatch):
    store, item, approval = approved(tmp_path); store.state_file.write_text("not-json", encoding="utf-8")
    with pytest.raises(StorageError): PublishingService(store).publish(item, approval.id, lambda *_: "must-not-run")
    clean_store = ApprovalStore(tmp_path / "permission-state", authorizer=AllowlistedAuthorizer({("editor-1", item.target)}))
    monkeypatch.setattr(clean_store, "_write_state", lambda _: (_ for _ in ()).throw(StorageError("permission denied")))
    with pytest.raises(StorageError): clean_store.approve(item, "editor-1")

def test_stale_lock_from_dead_process_is_recovered(tmp_path):
    state_dir = tmp_path / "state"; state_dir.mkdir(); (state_dir / "state.lock").write_text("99999999", encoding="ascii")
    store = ApprovalStore(state_dir, authorizer=AllowlistedAuthorizer({("editor-1", TARGET)}))
    approval = store.approve(request(tmp_path), "editor-1")
    assert approval.target == TARGET
