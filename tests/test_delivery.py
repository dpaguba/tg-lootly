from pathlib import Path

from lootly.delivery import MB, Batch, plan_delivery


def make(tmp_path: Path, name: str, size: int = 1000) -> Path:
    path = tmp_path / name
    with path.open("wb") as f:
        f.truncate(size)
    return path


def test_single_video_goes_alone(tmp_path):
    video = make(tmp_path, "a.mp4")
    plan = plan_delivery([video])
    assert plan.batches == [Batch("media", [video])]
    assert plan.too_big == []


def test_photos_and_videos_share_an_album(tmp_path):
    files = [make(tmp_path, "1.jpg"), make(tmp_path, "2.mp4"), make(tmp_path, "3.webp")]
    assert plan_delivery(files).batches == [Batch("media", files)]


def test_albums_are_split_by_ten(tmp_path):
    files = [make(tmp_path, f"{i:02}.jpg") for i in range(12)]
    plan = plan_delivery(files)
    assert [len(b.files) for b in plan.batches] == [10, 2]


def test_unknown_types_are_sent_as_documents_separately(tmp_path):
    photo = make(tmp_path, "1.jpg")
    other = make(tmp_path, "2.webm")
    assert plan_delivery([photo, other]).batches == [Batch("media", [photo]), Batch("document", [other])]


def test_photo_over_10_mb_becomes_document(tmp_path):
    big_photo = make(tmp_path, "big.png", 11 * MB)
    assert plan_delivery([big_photo]).batches == [Batch("document", [big_photo])]


def test_files_over_50_mb_are_skipped_and_reported(tmp_path):
    small = make(tmp_path, "a.mp4")
    huge = make(tmp_path, "b.mp4", 51 * MB)
    plan = plan_delivery([small, huge])
    assert plan.batches == [Batch("media", [small])]
    assert plan.too_big == [huge]


def test_nothing_to_send(tmp_path):
    plan = plan_delivery([])
    assert plan.batches == [] and plan.too_big == []
