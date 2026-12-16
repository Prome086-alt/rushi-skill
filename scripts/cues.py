"""逐字核对实读文稿和起音标注，按需输出逐行 SRT 草稿。"""
import argparse
import json
import math
import sys
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path


def spoken(c):
    return not (c.isspace() or unicodedata.category(c).startswith("P"))


def stamp(ms):
    seconds, ms = divmod(ms, 1000)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02}:{minutes:02}:{seconds:02},{ms:03}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("text", type=Path, help="UTF-8 文稿，每行一句，保留先导和重复句")
    parser.add_argument("times", type=Path, help='逐字 JSON 数组，如 [{"char":"山","t":0.34}]')
    parser.add_argument("--duration", type=float, required=True, help="片长，单位为秒")
    parser.add_argument("--fps", type=float, required=True, help="帧率，显示最接近的帧号，从 0 起")
    parser.add_argument("--srt", type=Path, help="写入新文件，保留文稿原字和标点")
    args = parser.parse_args()
    if not all(math.isfinite(v) and v > 0 for v in (args.duration, args.fps)):
        parser.error("片长和帧率均须为有限正数")
    if not math.isfinite(args.duration * args.fps) or args.duration * args.fps == 0:
        parser.error("片长与帧率相乘超出可计算范围")

    def at(t):
        frame = min(round(t * args.fps), math.ceil(args.duration * args.fps) - 1)
        return f"{t:.3f}s（帧 {frame}）"

    lines, positions, words = [], [], []
    for row, text in enumerate(args.text.read_text(encoding="utf-8-sig").splitlines(), 1):
        start = len(words)
        for col, char in enumerate(text, 1):
            if spoken(char):
                positions.append(f"文稿第 {row} 行第 {col} 列")
                words.append(char)
        if len(words) > start:
            lines.append((start, text.strip()))
    if not words:
        raise ValueError("文稿无可核对的文字")
    positions.append("文稿末尾")

    data = json.loads(args.times.read_text(encoding="utf-8-sig"))
    if not isinstance(data, list):
        raise ValueError("时码顶层应为数组")
    chars, times, ids = [], [], []
    for i, item in enumerate(data, 1):
        c = item.get("char") if isinstance(item, dict) else None
        if not isinstance(c, str) or len(c) != 1:
            raise ValueError(f"时码第 {i} 项需要单字 char")
        t = item.get("t")
        where = f"时码第 {i} 项「{c}」"
        if type(t) not in (int, float) or not math.isfinite(t):
            raise ValueError(f"{where} 的 t 须为有限数，实际为 {t!r}")
        if not 0 <= t < args.duration:
            raise ValueError(f"{where} 起音 {t}s 越界，应在 [0, {args.duration:g}) 秒内")
        if not spoken(c):
            continue
        if times and t <= times[-1]:
            raise ValueError(f"{where} 起音 {at(t)} 倒序或重复，上一字「{chars[-1]}」{at(times[-1])}")
        chars.append(c)
        times.append(t)
        ids.append(i)

    # 先固定已匹配的前缀，避免把重复句缺字归到前一次朗诵。
    if words != chars:
        j = next((i for i, (x, y) in enumerate(zip(words, chars)) if x != y), min(len(words), len(chars)))
        op, _, b, _, k = SequenceMatcher(None, words[j:], chars[j:], autojunk=False).get_opcodes()[0]
        where = f"时码第 {ids[j]} 项 {at(times[j])}" if j < len(times) else "时码末尾"
        expected, actual = "".join(words[j:j+b]), "".join(chars[j:j+k])
        message = {"delete": f"漏标「{expected}」", "insert": f"多标「{actual}」",
                   "replace": f"应为「{expected}」，标成「{actual}」"}[op]
        raise ValueError(f"{positions[j]}，{where}，{message}")

    if args.srt:
        bounds = [round(times[i]*1000) for i, _ in lines] + [round(args.duration*1000)]
        blocks = []
        for n, (_, text) in enumerate(lines, 1):
            start, end = bounds[n-1:n+1]
            if end <= start:
                raise ValueError(f"字幕第 {n} 行取整到毫秒后时长为零，请检查行首起音和片长")
            blocks.append(f"{n}\n{stamp(start)} --> {stamp(end)}\n{text}\n\n")
        with args.srt.open("x", encoding="utf-8", newline="\n") as f:
            f.writelines(blocks)
        print(f"已写入字幕草稿 {args.srt}")
    print(f"核对通过，共 {len(words)} 字 {len(lines)} 行，首字「{words[0]}」{at(times[0])}，"
          f"末字「{words[-1]}」{at(times[-1])}，帧号从 0 起")


if __name__ == "__main__":
    try:
        main()
    except FileExistsError as exc:
        sys.exit(f"文件已存在，未覆盖 {exc.filename}")
    except (ValueError, OSError, OverflowError) as exc:
        sys.exit(f"核对未通过，{exc}")
