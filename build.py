"""Build an allowlisted, uncompressed source ZIP with fixed metadata."""
import hashlib
import io
from pathlib import Path
import zipfile

from winwing import VERSION

root = Path(__file__).resolve().parent
name = "winwing-temperature-" + VERSION
files = (".gitattributes", "LICENSE", "NOTICE.md", "README.en.md", "README.md",
         "SKILL.md", "build.py", "curves.py", "engineering.py", "notes.json",
         "test_winwing.py", "thermal.py", "winwing.py", "field.py", "FIELD.md",
         "examples.json", "test_field.py", "references/diagnosis.md",
         "references/field.md", "references/selection.md", "references/topics.md",
         "references/wake.md")


def build():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for filename in files:
            source = root / filename
            if source.is_symlink() or not source.is_file():
                raise ValueError(filename)
            info = zipfile.ZipInfo(name + "/" + filename)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, source.read_text(encoding="utf-8").encode("utf-8"))
    return buffer.getvalue()


if __name__ == "__main__":
    data = build()
    target = Path(name + ".zip")
    if not target.exists():
        with target.open("xb") as stream:
            stream.write(data)
    if target.read_bytes() != data:
        raise SystemExit("Different archive exists. Choose an empty output directory.")
    print(hashlib.sha256(data).hexdigest(), target.name)
