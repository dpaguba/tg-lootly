from lootly.download.files import media_files


def folder_with(tmp_path, *names):
    for name in names:
        (tmp_path / name).write_bytes(b"x")
    return tmp_path


def test_carousel_keeps_its_order_past_nine_items(tmp_path):
    names = [f"{index:02}_item.jpg" for index in range(1, 11)]
    assert [f.name for f in media_files(folder_with(tmp_path, *reversed(names)))] == names


def test_numbers_inside_names_sort_naturally(tmp_path):
    folder = folder_with(tmp_path, "post_10.jpg", "post_2.jpg", "post_1.jpg")
    assert [f.name for f in media_files(folder)] == ["post_1.jpg", "post_2.jpg", "post_10.jpg"]


def test_drops_cover_image_of_a_video(tmp_path):
    folder = folder_with(tmp_path, "01_A.mp4", "01_A.jpg", "02_B.jpg")
    assert [f.name for f in media_files(folder)] == ["01_A.mp4", "02_B.jpg"]


def test_skips_leftovers_metadata_and_audio(tmp_path):
    folder = folder_with(tmp_path, "clip.mp4", "clip.mp4.part", "info.json", ".hidden", "track.mp3")
    assert [f.name for f in media_files(folder)] == ["clip.mp4"]
