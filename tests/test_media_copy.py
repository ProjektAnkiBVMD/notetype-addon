"""Profile open copies the add-on's resource files into the media folder; folders must be skipped."""
from pathlib import Path

import src.projekt_anki_notetypes as addon


class _Media:
    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.added: list[str] = []

    def dir(self) -> str:
        return str(self.folder)

    def add_file(self, path: str) -> None:
        self.added.append(Path(path).name)

    def trash_files(self, names) -> None:
        pass


def test_copies_files_and_skips_folders(tmp_path, monkeypatch):
    resources = tmp_path / "resources"
    (resources / "ui").mkdir(parents=True)
    (resources / "ankizin.png").write_bytes(b"png")
    (resources / "ui" / "check.svg").write_text("<svg/>")
    media = _Media(tmp_path)

    class _Col:
        pass

    col = _Col()
    col.media = media
    monkeypatch.setattr(addon, "RESOURCES_PATH", resources)
    monkeypatch.setattr(addon, "mw", type("MW", (), {"col": col})())

    addon.copy_resources_into_media_folder()

    assert media.added == ["ankizin.png"]
