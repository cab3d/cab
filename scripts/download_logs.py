"""Import the original v4.0 per-pair logs from a local ZIP after verifying its SHA-256."""
import argparse
import hashlib
from pathlib import Path
from zipfile import ZipFile

SHA256 = "cfa820fc950fc9a3145353657d1e2036b5e3d54f81acd06bf59c513c3de79324"
ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True, help="path to an authorized copy of logs-v4.0.zip")
    archive = parser.parse_args().archive
    with archive.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != SHA256:
            parser.exit(1, "Checksum mismatch. No logs were extracted.\n")
        stream.seek(0)
        with ZipFile(stream) as z:
            entries = [m for m in z.infolist() if m.filename.endswith(".jsonl")
                       and "/" not in m.filename and chr(92) not in m.filename]
            if not entries:
                parser.exit(1, "The archive contains no top-level JSONL files.\n")
            logs = ROOT / "logs"
            logs.mkdir(exist_ok=True)
            for member in entries:
                (logs / member.filename).write_bytes(z.read(member))
    print(f"Imported {len(entries)} logs into {logs}")


if __name__ == "__main__":
    main()
