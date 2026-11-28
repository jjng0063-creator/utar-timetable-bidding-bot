import os
import pathlib
import zipfile

BASE_DIR = pathlib.Path(__file__).resolve().parent
DIST_DIR = BASE_DIR / "dist"

COMMON_FILES = [
    "bid_timetable_bot_V2.py",
    "requirements.txt",
    "config.example.json",
    "Manuals/User Manual.html",
    "Manuals/User Manual (中文).pdf",
    "Manuals/User Manual (English).pdf",
]

PACKAGES = {
    "Windows": {
        "archive_name": "UTAR-Timetable-Bot-Windows.zip",
        "root_dir": "UTAR-Timetable-Bot-Windows",
        "extra_files": [
            "Windows Install/Install UTAR Bot.bat",
            "Windows Install/Run UTAR Bot.bat",
        ],
    },
    "macOS": {
        "archive_name": "UTAR-Timetable-Bot-macOS.zip",
        "root_dir": "UTAR-Timetable-Bot-macOS",
        "extra_files": [
            "Mac Install/Install UTAR Bot.command",
            "Mac Install/Run UTAR Bot.command",
        ],
    },
}


def _normalize_payload(filename: str, raw_bytes: bytes) -> tuple[bytes, int]:
    """Normalize line endings and return (payload, unix_mode) for ZIP entries."""
    if filename.endswith(".command"):
        return raw_bytes.replace(b"\r\n", b"\n"), 0o100755
    if filename.endswith(".bat"):
        normalized = raw_bytes.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        return normalized, 0o100644
    return raw_bytes, 0o100644


def build_package(
    base_dir: os.PathLike | str,
    output_dir: os.PathLike | str,
    spec: dict,
) -> pathlib.Path:
    """Build a single OS distribution ZIP archive."""
    base_path = pathlib.Path(base_dir)
    out_path = pathlib.Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    archive_path = out_path / spec["archive_name"]
    root_dir = spec["root_dir"]
    files_to_pack = COMMON_FILES + spec["extra_files"]

    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for rel_name in files_to_pack:
            src_file = base_path / rel_name
            if not src_file.is_file():
                raise FileNotFoundError(f"Missing required package file: {src_file}")

            payload, unix_mode = _normalize_payload(rel_name, src_file.read_bytes())
            arcname = f"{root_dir}/{rel_name}"

            info = zipfile.ZipInfo(arcname)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3  # Unix permissions preserved on macOS/Linux
            info.external_attr = unix_mode << 16
            zf.writestr(info, payload)

    return archive_path


def build_all_packages(
    base_dir: os.PathLike | str = BASE_DIR,
    output_dir: os.PathLike | str | None = None,
) -> dict[str, pathlib.Path]:
    """Build both Windows and macOS installation ZIP packages."""
    target_out = pathlib.Path(output_dir) if output_dir is not None else pathlib.Path(base_dir) / "dist"
    results = {}
    for os_name, spec in PACKAGES.items():
        results[os_name] = build_package(base_dir, target_out, spec)
    return results


def main():
    archives = build_all_packages()
    for os_name, path in archives.items():
        with zipfile.ZipFile(path, "r") as zf:
            count = len(zf.namelist())
        size_kb = path.stat().st_size / 1024
        print(f"[{os_name}] {path} ({count} files, {size_kb:.1f} KB)")


if __name__ == "__main__":
    main()
