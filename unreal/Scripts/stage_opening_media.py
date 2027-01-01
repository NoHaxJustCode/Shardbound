"""Stage original opening exports into a specific Unreal checkout.

Copies only the expected MP4s. Structural MP4 validation and SHA-256 are
not substitutes for verifying narration, codecs, picture and audio in UE.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import tempfile

CLIPS = ("opening-animatic.mp4", "hero-mira.mp4", "hero-cael.mp4")


def file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def validate_mp4(path):
    """Check the ISO BMFF top-level boxes without reading media into memory."""
    size = path.stat().st_size
    seen = set()
    with path.open("rb") as stream:
        while stream.tell() < size:
            start = stream.tell()
            header = stream.read(8)
            if len(header) != 8:
                raise ValueError(f"{path.name}: truncated box header")
            length, kind = struct.unpack(">I4s", header)
            header_size = 8
            if length == 1:
                extended = stream.read(8)
                if len(extended) != 8:
                    raise ValueError(f"{path.name}: truncated extended box")
                length = struct.unpack(">Q", extended)[0]
                header_size = 16
            elif length == 0:
                length = size - start
            if length < header_size or start + length > size:
                raise ValueError(f"{path.name}: invalid box length")
            if kind in (b"ftyp", b"moov", b"mdat") and length > header_size:
                seen.add(kind)
            stream.seek(start + length)
    if not {b"ftyp", b"moov", b"mdat"} <= seen:
        raise ValueError(f"{path.name}: missing MP4 metadata or media")
    return size


def stage(source, project, *, check=False):
    """Validate all sources and existing targets before creating any output.

    Never overwrite. If the same content exists already, reuse it. On
    interruption a partial set of complete files is safe to stage again.
    Run only in an isolated checkout or with that checkout owner's approval.
    """
    source, project = source.resolve(strict=True), project.resolve(strict=True)
    if not (project / "Shardbound.uproject").is_file():
        raise ValueError("Provide the directory containing Shardbound.uproject")
    target = project / "Content" / "Movies"
    # A junction/symlink must not redirect writes outside the project.
    if not target.resolve().is_relative_to(project):
        raise ValueError("Movies directory resolves outside the project")
    entries = []
    for name in CLIPS:
        origin = source / name
        if not origin.is_file() or not origin.resolve().is_relative_to(source):
            raise ValueError(f"Missing or redirected clip: {name}")
        size = validate_mp4(origin)
        digest = file_hash(origin)
        output = target / name
        if output.is_symlink() or (output.exists() and (
            not output.is_file() or file_hash(output) != digest
        )):
            raise ValueError(f"Will not overwrite existing clip: {name}")
        entries.append((origin, output, {"file": name, "bytes": size, "sha256": digest}))
    if not check:
        target.mkdir(parents=True, exist_ok=True)
        for origin, output, info in entries:
            if output.exists():
                continue
            # Use same-directory temporary file + hardlink to publish complete
            # content without replacing a file created by another writer.
            temp = None
            try:
                with tempfile.NamedTemporaryFile(dir=target, delete=False) as stream:
                    temp = Path(stream.name)
                    with origin.open("rb") as incoming:
                        shutil.copyfileobj(incoming, stream)
                if file_hash(temp) != info["sha256"]:
                    raise ValueError(f"Source changed during staging: {origin.name}")
                try:
                    if os.name == "nt":
                        temp.rename(output)  # Windows refuses to replace an existing file.
                    else:
                        output.hardlink_to(temp)
                except FileExistsError:
                    if output.is_symlink() or file_hash(output) != info["sha256"]:
                        raise
            finally:
                if temp is not None:
                    temp.unlink(missing_ok=True)
    return [info for _, _, info in entries]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="Directory of approved local exports")
    parser.add_argument("--project", type=Path, required=True, help="Directory containing Shardbound.uproject")
    parser.add_argument("--check", action="store_true", help="Validate without writing")
    args = parser.parse_args()
    try:
        print(json.dumps({"mode": "check" if args.check else "stage",
                          "clips": stage(args.source, args.project, check=args.check)}, indent=2))
    except (OSError, ValueError) as error:
        parser.exit(1, f"Opening media staging failed: {error}\n")


if __name__ == "__main__":
    main()
