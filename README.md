# Subtitle Decode Preview

Compare what the same subtitle bytes say under UTF-8 and legacy encodings, without converting or rewriting the subtitle. For example, the bytes for Czech `Příští vlak` in Windows-1250 also decode under Windows-1252 as the plausible-looking but wrong `Pøíští vlak`.

```sh
python subtitle_decode_preview.py clip.srt --encoding cp1250 --encoding cp1252
python -m unittest -v
```

Requires Python 3.10+, no dependencies or Internet. Reports strict success or invalid byte offset for each candidate, a BOM if present, and up to five differing lines as JSON. Without explicit candidates, tests UTF-8 (or the BOM codec), cp1250, cp1251, cp1252 and cp932. ASCII-compatible readings are not proof that any one code page is correct. The source is opened read-only; text snippets appear on standard output, so use a private terminal for sensitive subtitles.

Opens at most 2 MiB of SRT, ASS or SSA input; WebVTT is UTF-8 only. Exit 0 means a candidate decoded the whole file, not that it is the correct language or that subtitle syntax is valid. Exit 1 means none decoded; 2 means invalid invocation or unreadable input. This is a diagnostic, not a converter, subtitle parser or editor integration.
