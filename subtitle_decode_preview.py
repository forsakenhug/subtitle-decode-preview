"""Compare strict decodings of a subtitle without rewriting the source."""
import argparse
import codecs
import json
from pathlib import Path

MAX_BYTES = 2 * 1024 * 1024
LEGACY = ["cp1250", "cp1251", "cp1252", "cp932"]
BOMS = [(codecs.BOM_UTF32_LE, "utf-32"), (codecs.BOM_UTF32_BE, "utf-32"),
        (codecs.BOM_UTF8, "utf-8-sig"), (codecs.BOM_UTF16_LE, "utf-16"),
        (codecs.BOM_UTF16_BE, "utf-16")]


def compare(path, selected):
    extension = path.suffix.lower()
    if extension not in {".srt", ".ass", ".ssa", ".vtt"}:
        raise ValueError("expected SRT, ASS, SSA or WebVTT")
    with path.open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("input exceeds 2 MiB")
    bom = next((name for signature, name in BOMS if data.startswith(signature)), None)
    if extension == ".vtt":
        if any(codec != "utf-8" for codec in selected) or (bom and bom != "utf-8-sig"):
            raise ValueError("WebVTT requires UTF-8")
        candidates = ["utf-8-sig" if bom else "utf-8"]
    else:
        candidates = [bom or "utf-8", *selected] if selected else [bom or "utf-8", *LEGACY]
    outcomes, decoded = {}, {}
    for candidate in dict.fromkeys(candidates):
        try:
            data_text = data.decode(candidate)
        except UnicodeDecodeError as error:
            outcomes[candidate] = {"status": "invalid", "byte_offset": error.start}
            continue
        outcomes[candidate] = {"status": "decoded"}
        decoded[candidate] = data_text.split("\n")
    differences = []
    for index in range(max(map(len, decoded.values()), default=0)):
        samples = {key: lines[index].removesuffix("\r") if index < len(lines) else None
                   for key, lines in decoded.items()}
        if len(set(samples.values())) > 1:
            differences.append({"line": index + 1, "readings": {
                key: (value[:160] + "…" if len(value) > 160 else value) if value is not None else None
                for key, value in samples.items()}})
        if len(differences) == 5:
            break
    return {"bom": bom, "candidates": outcomes, "differences": differences}, bool(decoded)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("subtitle", type=Path)
    cli.add_argument("--encoding", choices=["utf-8", *LEGACY], action="append", default=[])
    args = cli.parse_args()
    try:
        result, ok = compare(args.subtitle, args.encoding)
    except (ValueError, OSError) as error:
        cli.exit(2, f"{error}\n")
    print(json.dumps(result, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
