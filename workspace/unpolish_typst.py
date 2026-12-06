"""Deterministic Typst prose extractor, inline syntax masker, local Ollama washer, and lossless restorer.

Zero cloud LLM involvement: all prose rewriting is performed strictly by local Ollama (`my-purifier-typst`).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

# 1-based line numbers of Chinese prose paragraphs/list items in manuscript/paper.typ
TARGET_LINES: list[int] = [
    83,  # 中文摘要
    123, 125, 127, 129,  # 第1节 引言
    135, 137, 139, 141,  # 第2.1节
    158, 160,            # 第2.2节
    187, 189, 192,       # 第3.1节
    207, 209, 211, 213, 214, 215, 216,  # 第3.2节
    237, 239, 242,       # 第4.1节
    268, 270, 271, 272, 273,  # 第4.2节
    300, 301, 302,       # 第5.1节
    318, 320, 321, 322, 324,  # 第5.2节
    346, 347, 348, 349, 350,  # 第6节 结论
    393,                 # 附录第2条
]

PILOT_LINES: list[int] = [123, 268, 347]

PAPER_PATH = Path("manuscript/paper.typ")
CACHE_DIR = Path("workspace/unpolish_cache")
MANIFEST_PATH = CACHE_DIR / "manifest.json"
WASHED_PATH = CACHE_DIR / "washed.json"
DIFF_PREVIEW_PATH = CACHE_DIR / "diff_preview.md"
UNPOLISHED_TYP_PATH = Path("manuscript/paper_unpolished.typ")

TOKEN_RE = re.compile(r"\[T\d+\]")
BARE_NUM_RE = re.compile(r"(?<![A-Za-z0-9_])[-+−]?\d+(?:\.\d+)?(?:\s*(?:%|°C|℃|nm|μm|mm|ppm|m|K|h|dB|px|RH))?")


def consume_balanced_brackets(s: str, start: int, open_ch: str, close_ch: str) -> int:
    """Given s[start] == open_ch, return index right after matching close_ch."""
    depth = 0
    i = start
    n = len(s)
    while i < n:
        ch = s[i]
        if ch == "\\":
            i += 2
            continue
        if ch == open_ch:
            depth += 1
        elif ch == close_ch:
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    raise ValueError(f"Unbalanced {open_ch}{close_ch} starting at {start} in: {s[start:start+40]!r}")


def split_prefix(line: str) -> tuple[str, str, str]:
    """Return (leading_ws, structural_prefix, body)."""
    ws_match = re.match(r"^([ \t]*)", line)
    leading_ws = ws_match.group(1) if ws_match else ""
    rest = line[len(leading_ws):]

    # Numbered item with bold lead-in: e.g. "1. **瑞利分辨下限**："
    m_num_bold = re.match(r"^(\d+\.\s+\*\*[^*]+\*\*：)", rest)
    if m_num_bold:
        return leading_ws, m_num_bold.group(1), rest[m_num_bold.end():]

    # Bullet item: "- "
    m_bullet = re.match(r"^(-\s+)", rest)
    if m_bullet:
        return leading_ws, m_bullet.group(1), rest[m_bullet.end():]

    return leading_ws, "", rest


def mask_inline_typst(body: str) -> tuple[str, dict[str, str]]:
    """Replace all inline Typst markup with [T1], [T2], ... then coalesce dense runs."""
    out: list[str] = []
    raw_map: dict[str, str] = {}
    idx = 0
    n = len(body)
    counter = 0

    def add_token(raw: str) -> None:
        nonlocal counter
        counter += 1
        tok = f"[T{counter}]"
        raw_map[tok] = raw
        out.append(tok)

    while idx < n:
        ch = body[idx]

        # 1. #text(...)[...]
        if body.startswith("#text(", idx):
            p_end = consume_balanced_brackets(body, idx + 5, "(", ")")
            if p_end < n and body[p_end] == "[":
                b_end = consume_balanced_brackets(body, p_end, "[", "]")
                add_token(body[idx:b_end])
                idx = b_end
                continue

        # 2. #super[...] or #sub[...]
        for cmd in ("#super[", "#sub["):
            if body.startswith(cmd, idx):
                b_end = consume_balanced_brackets(body, idx + len(cmd) - 1, "[", "]")
                add_token(body[idx:b_end])
                idx = b_end
                break
        else:
            # 3. Inline math $...$
            if ch == "$":
                j = idx + 1
                while j < n:
                    if body[j] == "\\" and j + 1 < n:
                        j += 2
                        continue
                    if body[j] == "$":
                        j += 1
                        break
                    j += 1
                else:
                    raise ValueError(f"Unclosed $ in: {body[idx:idx+40]!r}")
                add_token(body[idx:j])
                idx = j
                continue

            # 4. Cross-references @fig1(a)–(b), @eq:grating, @tab1 (include optional leading space)
            if ch == "@":
                m_ref = re.match(r"@[A-Za-z0-9_:]+(?:\([a-zA-Z0-9]+\)(?:[–-]\([a-zA-Z0-9]+\))?)?", body[idx:])
                if m_ref:
                    add_token(m_ref.group(0))
                    idx += m_ref.end()
                    continue

            # 5. Bold **...**
            if body.startswith("**", idx):
                end_b = body.find("**", idx + 2)
                if end_b != -1:
                    add_token(body[idx:end_b + 2])
                    idx = end_b + 2
                    continue

            # 6. Inline code `...`
            if ch == "`":
                end_c = body.find("`", idx + 1)
                if end_c != -1:
                    add_token(body[idx:end_c + 1])
                    idx = end_c + 1
                    continue

            out.append(ch)
            idx += 1

    masked = "".join(out)

    # Coalesce pass 1: parenthetical notes containing at least one [T...] token
    # e.g. （[T1]）、（图 [T2]）、（利用率 [T6]，中心色散 [T7]）
    def expand_raw(seg: str) -> str:
        return TOKEN_RE.sub(lambda m: raw_map[m.group(0)], seg)

    def coalesce_pattern(text: str, pattern: re.Pattern[str]) -> str:
        def repl(m: re.Match[str]) -> str:
            nonlocal counter
            seg = m.group(0)
            if not TOKEN_RE.search(seg):
                return seg
            counter += 1
            tok = f"[T{counter}]"
            raw_map[tok] = expand_raw(seg)
            return tok

        return pattern.sub(repl, text)

    # Merge full-width parentheticals containing [T...] (up to 65 chars)
    masked = coalesce_pattern(masked, re.compile(r"（[^（）]{1,65}）"))
    # Merge adjacent/list-enumerated tokens: [T1]、[T2]、[T3] 与 [T4] / [T1]（[T2]） / [T1] 和 [T2]
    masked = coalesce_pattern(
        masked,
        re.compile(r"\[T\d+\](?:(?:\s*[、，,/与和及]\s*|\s*)\[T\d+\])+"),
    )

    # Renumber sequentially from [T1]..[Tk] for cleanliness
    final_map: dict[str, str] = {}
    seq = 0

    def renum(m: re.Match[str]) -> str:
        nonlocal seq
        seq += 1
        new_tok = f"[T{seq}]"
        final_map[new_tok] = raw_map[m.group(0)]
        return new_tok

    masked = TOKEN_RE.sub(renum, masked)
    return masked, final_map


def unmask_inline_typst(text: str, token_map: dict[str, str]) -> str:
    """Restore [T1] placeholders back to exact Typst markup."""
    def repl(m: re.Match[str]) -> str:
        tok = m.group(0)
        if tok not in token_map:
            raise KeyError(f"Unexpected token {tok}")
        return token_map[tok]

    return TOKEN_RE.sub(repl, text)


def split_chunks(masked: str, max_tokens: int = 4) -> list[str]:
    """Split masked paragraph into sentences at '。'/'；', and further at '，' if a sentence has > max_tokens."""
    sents = [p for p in re.split(r"(?<=[。；])", masked) if p]
    chunks: list[str] = []
    for s in sents:
        if len(TOKEN_RE.findall(s)) <= max_tokens and len(s) <= 130:
            chunks.append(s)
            continue
        # Sub-split by Chinese comma while grouping adjacent small clauses up to max_tokens
        subparts = [p for p in re.split(r"(?<=，)", s) if p]
        buf = ""
        for sp in subparts:
            cand = buf + sp
            if buf and (len(TOKEN_RE.findall(cand)) > max_tokens or len(cand) > 110):
                chunks.append(buf)
                buf = sp
            else:
                buf = cand
        if buf:
            chunks.append(buf)
    return chunks if chunks else [masked]


def check_tokens(expected_tokens: list[str], candidate: str) -> tuple[bool, str]:
    found = TOKEN_RE.findall(candidate)
    if found != expected_tokens:
        return False, f"exp={expected_tokens}, got={found}"
    return True, "ok"


def call_ollama(text: str, model: str, url: str, timeout: int = 240) -> str:
    payload = json.dumps(
        {
            "model": model,
            "stream": False,
            "messages": [{"role": "user", "content": text}],
        },
        ensure_ascii=False,
    ).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    out = data["message"]["content"].strip()
    out = re.sub(r"\s*\n+\s*", "", out)
    return out


def wash_chunk_local_renum(chunk: str, model: str, url: str, max_retries: int = 2) -> tuple[str, bool, int]:
    """Renumber chunk tokens to [T1]..[Tm] locally before calling Ollama, then map back."""
    orig_tokens = TOKEN_RE.findall(chunk)
    zh_chars = len(re.findall(r"[\u4e00-\u9fff]", chunk))
    if zh_chars < 6:
        return chunk, True, 0

    local_to_global: dict[str, str] = {}
    global_to_local: dict[str, str] = {}
    for i, gt in enumerate(orig_tokens, 1):
        lt = f"[T{i}]"
        local_to_global[lt] = gt
        global_to_local[gt] = lt

    local_chunk = TOKEN_RE.sub(lambda m: global_to_local[m.group(0)], chunk)
    local_expected = [f"[T{i}]" for i in range(1, len(orig_tokens) + 1)]
    orig_trail = chunk[-1] if chunk and chunk[-1] in "。；，：" else ""

    for attempt in range(1, max_retries + 1):
        cand = call_ollama(local_chunk, model, url)
        # Normalize accidental full-width brackets 【T1】 -> [T1]
        cand = re.sub(r"【(T\d+)】", r"[\1]", cand)
        # Preserve original trailing punctuation cleanly without doubling
        if orig_trail in ("，", "；", "：") and cand and cand[-1] != orig_trail:
            cand = cand.rstrip("。；，：,.") + orig_trail
        ok, _ = check_tokens(local_expected, cand)
        if ok and len(cand) >= max(4, int(len(local_chunk) * 0.45)):
            restored_global = TOKEN_RE.sub(lambda m: local_to_global[m.group(0)], cand)
            return restored_global, True, attempt

    return chunk, False, max_retries


def wash_unit(masked: str, model: str, url: str, max_retries: int = 2) -> tuple[str, dict[str, Any]]:
    expected = TOKEN_RE.findall(masked)
    ends_with_colon = masked.rstrip().endswith("：")
    chunks = split_chunks(masked, max_tokens=3)

    washed_chunks: list[str] = []
    failed_chunks = 0
    total_attempts = 0
    for c in chunks:
        wc, ok, att = wash_chunk_local_renum(c, model, url, max_retries=max_retries)
        total_attempts += att
        if not ok:
            failed_chunks += 1
        washed_chunks.append(wc)

    joined = "".join(washed_chunks)
    if ends_with_colon and not joined.rstrip().endswith("："):
        joined = joined.rstrip("。；，：,;.") + "："

    ok_all, reason_all = check_tokens(expected, joined)
    if not ok_all:
        return masked, {"chunks": len(chunks), "attempts": total_attempts, "status": f"failed: {reason_all}"}
    return joined, {
        "chunks": len(chunks),
        "failed_chunks": failed_chunks,
        "attempts": total_attempts,
        "status": "ok" if failed_chunks == 0 else f"partial_fallback({failed_chunks}/{len(chunks)})",
    }


def cmd_extract(_args: argparse.Namespace) -> None:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    lines = PAPER_PATH.read_text(encoding="utf-8").splitlines()
    entries: list[dict[str, Any]] = []
    total_tokens = 0
    total_chars = 0

    for lineno in TARGET_LINES:
        raw_line = lines[lineno - 1]
        leading_ws, prefix, body = split_prefix(raw_line)
        masked, token_map = mask_inline_typst(body)
        restored = leading_ws + prefix + unmask_inline_typst(masked, token_map)
        if restored != raw_line:
            raise AssertionError(f"Round-trip mismatch on line {lineno}!")
        total_tokens += len(token_map)
        total_chars += len(re.findall(r"[\u4e00-\u9fff]", masked))
        entries.append(
            {
                "lineno": lineno,
                "leading_ws": leading_ws,
                "prefix": prefix,
                "original_body": body,
                "masked": masked,
                "token_map": token_map,
            }
        )

    MANIFEST_PATH.write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[extract] Extracted {len(entries)} lines, coalesced to {total_tokens} tokens (was 439), ~{total_chars} Chinese chars.", flush=True)
    print(f"[extract] Lossless round-trip self-test PASSED 100% -> {MANIFEST_PATH}", flush=True)


def cmd_wash(args: argparse.Namespace) -> None:
    if not MANIFEST_PATH.exists():
        cmd_extract(args)

    entries = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    washed_db: dict[str, Any] = {}
    if WASHED_PATH.exists() and not args.force:
        washed_db = json.loads(WASHED_PATH.read_text(encoding="utf-8"))

    target_set = set(PILOT_LINES) if args.pilot else {e["lineno"] for e in entries}
    selected = [e for e in entries if e["lineno"] in target_set]
    print(f"[wash] Model={args.model} | Mode={'PILOT' if args.pilot else 'FULL'} | Targets={len(selected)} lines", flush=True)

    t0 = time.time()
    for i, entry in enumerate(selected, 1):
        key = str(entry["lineno"])
        if key in washed_db and not args.force:
            print(f"[{i}/{len(selected)}] Line {key}: cached ({washed_db[key]['meta']['status']})", flush=True)
            continue
        ts = time.time()
        washed_text, meta = wash_unit(entry["masked"], args.model, args.url, max_retries=args.retries)
        dt = time.time() - ts
        meta["elapsed_s"] = round(dt, 1)
        washed_db[key] = {
            "lineno": entry["lineno"],
            "washed_masked": washed_text,
            "meta": meta,
        }
        WASHED_PATH.write_text(json.dumps(washed_db, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[{i}/{len(selected)}] Line {key}: {meta['status']} (chunks={meta['chunks']}, att={meta['attempts']}, {dt:.1f}s)", flush=True)

    md_lines = [f"# Unpolish 洗稿前后对照（模型：`{args.model}`）\n"]
    for entry in entries:
        key = str(entry["lineno"])
        if key not in washed_db:
            continue
        rec = washed_db[key]
        md_lines.append(f"## Line {key} (`{rec['meta']['status']}`, {rec['meta'].get('elapsed_s', 0)}s)\n")
        if entry["prefix"]:
            md_lines.append(f"- **固定前缀**：`{entry['prefix']}`\n")
        md_lines.append(f"**原文（掩码态）**：\n> {entry['masked']}\n")
        md_lines.append(f"**洗后（掩码态）**：\n> {rec['washed_masked']}\n")
        md_lines.append("---\n")
    DIFF_PREVIEW_PATH.write_text("\n".join(md_lines), encoding="utf-8")
    print(f"[wash] Done in {time.time() - t0:.1f}s. Preview saved -> {DIFF_PREVIEW_PATH}", flush=True)


def cmd_restore(args: argparse.Namespace) -> None:
    entries = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    washed_db = json.loads(WASHED_PATH.read_text(encoding="utf-8"))
    orig_lines = PAPER_PATH.read_text(encoding="utf-8").splitlines()
    new_lines = list(orig_lines)

    missing_lines = []
    bare_num_diffs = []
    for entry in entries:
        key = str(entry["lineno"])
        if key not in washed_db:
            missing_lines.append(entry["lineno"])
            continue
        washed_masked = washed_db[key]["washed_masked"]
        expected = list(entry["token_map"].keys())
        ok, reason = check_tokens(expected, washed_masked)
        if not ok:
            raise RuntimeError(f"Line {key} failed token check: {reason}")

        orig_nums = BARE_NUM_RE.findall(TOKEN_RE.sub("", entry["masked"]))
        new_nums = BARE_NUM_RE.findall(TOKEN_RE.sub("", washed_masked))
        if orig_nums != new_nums:
            bare_num_diffs.append((entry["lineno"], orig_nums, new_nums))

        restored_body = unmask_inline_typst(washed_masked, entry["token_map"])
        # Typst requires whitespace or punctuation after @label so CJK chars aren't absorbed into the label name
        restored_body = re.sub(r"(@[A-Za-z0-9_:]+)(?=[\u4e00-\u9fff])", r"\1 ", restored_body)
        # Also normalize accidental spaces inside (#super[[...]]) or around Typst tags if needed
        if TOKEN_RE.search(restored_body):
            raise RuntimeError(f"Leftover placeholder on line {key}!")
        new_lines[entry["lineno"] - 1] = entry["leading_ws"] + entry["prefix"] + restored_body

    out_text = "\n".join(new_lines) + "\n"
    out_path = PAPER_PATH if args.inplace else UNPOLISHED_TYP_PATH
    out_path.write_text(out_text, encoding="utf-8")

    orig_full = "\n".join(orig_lines) + "\n"
    orig_cites = re.findall(r"#super\[\[[^\]]+\]\]", orig_full)
    new_cites = re.findall(r"#super\[\[[^\]]+\]\]", out_text)
    orig_refs = re.findall(r"@[A-Za-z0-9_:]+", orig_full)
    new_refs = re.findall(r"@[A-Za-z0-9_:]+", out_text)
    orig_dollars = orig_full.count("$")
    new_dollars = out_text.count("$")

    print(f"[restore] Written -> {out_path}", flush=True)
    print(f"[audit] Missing washed lines: {len(missing_lines)} {missing_lines if missing_lines else ''}", flush=True)
    print(f"[audit] Citations (#super[[...]]): orig={len(orig_cites)}, new={len(new_cites)}, match={sorted(orig_cites) == sorted(new_cites)}", flush=True)
    print(f"[audit] Cross-refs (@...): orig={len(orig_refs)}, new={len(new_refs)}, match={sorted(orig_refs) == sorted(new_refs)}", flush=True)
    print(f"[audit] Math '$' count: orig={orig_dollars}, new={new_dollars}, match={orig_dollars == new_dollars}", flush=True)
    print(f"[audit] Bare-number diffs ({len(bare_num_diffs)} lines):", flush=True)
    for ln, o_n, n_n in bare_num_diffs:
        print(f"  - Line {ln}: orig={o_n} -> new={n_n}", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Lossless Typst unpolish pipeline via local Ollama.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("extract", help="Extract prose lines and run lossless mask round-trip self-test")

    p_wash = sub.add_parser("wash", help="Wash masked paragraphs via local Ollama")
    p_wash.add_argument("--pilot", action="store_true", help="Wash only 3 pilot lines")
    p_wash.add_argument("--force", action="store_true", help="Ignore cache and re-wash")
    p_wash.add_argument("--model", default="my-purifier-typst", help="Local Ollama model name")
    p_wash.add_argument("--url", default="http://localhost:11434/api/chat", help="Ollama chat API URL")
    p_wash.add_argument("--retries", type=int, default=2, help="Max retries per chunk")

    p_rest = sub.add_parser("restore", help="Restore masked Typst and run structural/numerical audit")
    p_rest.add_argument("--inplace", action="store_true", help="Overwrite manuscript/paper.typ directly")

    args = parser.parse_args()
    if args.cmd == "extract":
        cmd_extract(args)
    elif args.cmd == "wash":
        cmd_wash(args)
    elif args.cmd == "restore":
        cmd_restore(args)


if __name__ == "__main__":
    main()
