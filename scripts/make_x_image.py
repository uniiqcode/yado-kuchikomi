"""X（旧 Twitter）に付ける縦長の画像（1080×1350）を作る。

X は本文が短いので、絞り込みの段を画像に入れ、本文とリンク（段ごとの URL）を添える。
楽天の宿の写真は使わない（SNS では使わない決まり）。数と文字だけの画像。

使い方:
    python scripts/make_x_image.py nara 2 out.jpg   # 候補を絞った時（○軒→10軒）
    python scripts/make_x_image.py nara 3 out.jpg   # 行きたい宿の3軒を決めた時
    python scripts/make_x_image.py nara 4 out.jpg   # 1軒を決めた時
段の番号は、投稿のリンクの s2/s3/s4 と同じ。
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_cards  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 1080, 1350
ORANGE, LIGHT = (216, 105, 26), (255, 190, 120)


def rows(p, stage):
    """画像に並べる段 [(数, 説明)]。県の funnel のあとに、3軒・1軒の段を足す。"""
    out = [(n, label) for n, label in p["funnel"]]
    three = [c["name"] for c in p["candidates"] if c.get("three")]
    picks = [c["name"] for c in p["candidates"] if c.get("pick")]
    if stage >= 3 and three:
        out.append((len(three), "行きたい宿: " + "、".join(three)))
    if stage >= 4 and picks:
        out.append((len(picks), "決めた宿: " + "、".join(picks)))
    return out


def title(p, stage):
    first, last = p["funnel"][0][0], rows(p, stage)[-1][0]
    if stage >= 4:
        return f"{p['pref']} {first}軒から1軒へ"
    return f"{p['pref']} {first}軒から{last}軒へ"


def _rgb(hexcolor):
    h = hexcolor.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def make(p, stage, out_path):
    from PIL import Image, ImageDraw
    f = make_cards._font
    serif, sans, sr = "NotoSerifCJK-Bold.ttc", "NotoSansCJK-Bold.ttc", "NotoSansCJK-Regular.ttc"
    bg = _rgb(p.get("color", "#4A5D23"))
    img = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(img)
    d.text((70, 70), "田舎の宿", font=f(serif, 44), fill="white")
    d.text((70, 130), title(p, stage), font=f(serif, 68), fill="white")
    y_, m_, d_ = (int(x) for x in p["checked"].split("-"))
    d.text((70, 235), f"どうやって探したか（{y_}年{m_}月{d_}日）", font=f(sr, 34), fill=(225, 235, 215))

    rs = rows(p, stage)
    top, bottom = 310, H - 140
    step = min(150, (bottom - top) // len(rs))
    box_h = step - 26
    f_label = f(sr, 32 if step >= 130 else 28)
    first = rs[0][0]
    y = top
    for i, (n, label) in enumerate(rs):
        last = i == len(rs) - 1
        bw = int(150 + 110 * n / first)
        d.rounded_rectangle((70, y, 70 + bw, y + box_h), radius=14, fill=LIGHT if last else ORANGE)
        d.text((70 + bw / 2, y + box_h / 2), str(n), font=f(sans, 60 if step >= 130 else 52),
               fill=(74, 60, 20) if last else "white", anchor="mm")
        lines = make_cards._wrap(d, label, f_label, W - 370 - 60)[:3]
        d.multiline_text((370, y + box_h / 2), "\n".join(lines), font=f_label, fill="white",
                         anchor="lm", spacing=6)
        y += step

    d.rectangle((0, H - 110, W, H), fill=ORANGE)
    d.text((70, H - 55), "宿の口コミ", font=f(serif, 44), fill="white", anchor="lm")
    d.text((340, H - 55), "uniiqcode.com/yado-kuchikomi", font=f(sr, 30), fill=(255, 235, 215), anchor="lm")
    img.save(out_path, quality=90)


def main():
    slug, stage, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    with open(os.path.join(ROOT, "data", "prefs", f"{slug}.json"), encoding="utf-8") as fh:
        p = json.load(fh)
    make(p, stage, out)
    print(out)


if __name__ == "__main__":
    main()
