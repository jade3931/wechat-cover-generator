#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""wechat-cover-generator: 微信公众号文章封面生成器。

程序化绘制封面图（900x383，公众号首图标准 2.35:1），中文文字 100% 精确渲染，
适合技术系列文章的统一视觉。单文件、零第三方依赖（仅 Pillow）。

用法：
    # 生成一张封面
    python wechat_cover_gen.py --title "文章主标题第一行" --title "第二行" \
        --subtitle "副标题一句话" --num 01 --total 04 \
        --accent "#e5534b" --out cover.png

    # 查看内置示例（系列模板演示）
    python wechat_cover_gen.py --demo

仅支持 macOS / Linux / Windows（自动探测系统可用中文字体）。
"""
import argparse
import os
import sys

try:
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
except ImportError:
    sys.exit("需要 Pillow：pip install Pillow")

W, H = 900, 383  # 公众号首图 2.35:1

# 各系统常见中文字体（按优先级探测）
FONT_CANDIDATES = [
    "/System/Library/Fonts/Hiragino Sans GB.ttc",   # macOS
    "/System/Library/Fonts/PingFang.ttc",            # macOS
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",  # Debian/Ubuntu
    "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc",       # Arch
    "C:/Windows/Fonts/msyhbd.ttc",                   # Windows 微软雅黑粗体
    "C:/Windows/Fonts/msyh.ttc",
]
# Hiragino ttc 内的字重索引（W1/W3/W6/W8）；其他字体一律用索引 0
HIRAGINO = "Hiragino"


def detect_font():
    for p in FONT_CANDIDATES:
        if os.path.exists(p):
            return p
    sys.exit(
        "未找到可用中文字体，请用 --font 指定 .ttc/.ttf 路径。\n"
        "Linux 可安装：sudo apt install fonts-noto-cjk"
    )


class Ctx:
    def __init__(self, font_path):
        self.font_path = font_path
        self.is_hiragino = HIRAGINO in font_path

    def font(self, size, weight=2):
        """weight: 0=细 1=中 2=粗 3=最粗（仅 Hiragino 支持多字重）"""
        idx = weight if self.is_hiragino else 0
        return ImageFont.truetype(self.font_path, size, index=min(idx, 3))


def hex_to_rgb(s):
    s = s.lstrip("#")
    if len(s) == 3:
        s = "".join(c * 2 for c in s)
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def gradient_bg(c1, c2):
    img = Image.new("RGB", (W, H))
    px = img.load()
    for y in range(H):
        for x in range(W):
            t = x / W * 0.45 + y / H * 0.55
            px[x, y] = tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))
    return img


def draw_cover(ctx, out_path, accent, title_lines, subtitle,
               series="WorkBuddy 实战系列", num="01", total="04", author=""):
    if not (1 <= len(title_lines) <= 2):
        sys.exit("--title 最多两行（每行一个 --title 参数）")

    accent = hex_to_rgb(accent) if isinstance(accent, str) else accent
    base = gradient_bg((13, 17, 23), (16, 22, 30))

    # 主题色氛围光斑
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([W - 320, -180, W + 200, 200], fill=accent)
    gd.ellipse([-160, H - 160, 180, H + 140], fill=tuple(c // 3 for c in accent))
    base = Image.blend(base, glow.filter(ImageFilter.GaussianBlur(120)), 0.30)

    # 幽灵期号
    ghost = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(ghost).text((W - 55, H - 35), num, font=ctx.font(250, 3),
                               fill=accent + (36,), anchor="rs")
    base = Image.alpha_composite(base.convert("RGBA"), ghost).convert("RGB")
    d = ImageDraw.Draw(base)

    # 终端窗口装饰
    tx0, ty0, tx1, ty1 = W - 295, 42, W - 55, 150
    win = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    wd = ImageDraw.Draw(win)
    wd.rounded_rectangle([tx0, ty0, tx1, ty1], 10,
                         fill=(22, 27, 34, 235), outline=accent + (120,), width=1)
    for i, c in enumerate([(255, 95, 86), (255, 189, 46), (57, 204, 83)]):
        wd.ellipse([tx0 + 14 + i * 18, ty0 + 11, tx0 + 24 + i * 18, ty0 + 21], fill=c)
    demo_lines = ["$ deploy --script job.py", "[OK] installed",
                  "$ test_flow --check", "[PASS] 4/4"]
    ly = ty0 + 32
    for i, ln in enumerate(demo_lines):
        wd.text((tx0 + 16, ly), ln, font=ctx.font(13, 0),
                fill=(accent if i % 2 else (139, 148, 158)) + (255,))
        ly += 19
    base = Image.alpha_composite(base.convert("RGBA"), win).convert("RGB")
    d = ImageDraw.Draw(base)

    # 系列标签
    label = f"{series} {num}/{total}"
    d.rounded_rectangle([48, 40, 48 + 244, 74], 17, fill=accent)
    d.text((48 + 122, 57), label, font=ctx.font(17, 2), fill=(255, 255, 255), anchor="mm")

    # 主标题
    ty = 118
    for line in title_lines:
        d.text((48, ty), line, font=ctx.font(52, 3), fill=(240, 243, 246))
        ty += 66
    ty += 16

    # 副标题
    d.rectangle([48, ty + 4, 54, ty + 30], fill=accent)
    d.text((66, ty + 17), subtitle, font=ctx.font(20, 1), fill=accent, anchor="lm")

    # 署名与装饰线
    if author:
        d.text((48, H - 34), author, font=ctx.font(15, 1), fill=(139, 148, 158), anchor="lm")
    d.line([W - 220, H - 40, W - 48, H - 40], fill=accent, width=3)

    base.save(out_path, "PNG")
    print("saved:", out_path)


def demo(ctx):
    here = os.path.dirname(os.path.abspath(__file__))
    out = os.path.join(here, "demo_output")
    os.makedirs(out, exist_ok=True)
    cases = [
        ("01-red", "#e5534b", ["WorkBuddy 自动签到：", "从部署到被驳回"],
         "一次完整的踩坑、上架与合规决策实录"),
        ("02-blue", "#58a6ff", ["macOS 定时任务部署助手：", "从设计到上架"],
         "把踩坑经验编译成一个干净的技能"),
        ("03-green", "#3fb950", ["拆解一个「没过审」", "的签到技能"],
         "三层架构 · 幂等设计 · 审核边界"),
        ("04-purple", "#bc8cff", ["过审之前，先把", "迭代机关装好"],
         "版本 · 反馈 · 故障预演的售后设计"),
    ]
    for name, accent, titles, sub in cases:
        draw_cover(ctx, os.path.join(out, f"demo-{name}.png"), accent, titles, sub)


def main():
    ap = argparse.ArgumentParser(
        description="微信公众号文章封面生成器（900x383，2.35:1）",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--title", action="append", default=[],
                    help="主标题，可传两次构成两行")
    ap.add_argument("--subtitle", default="副标题一句话", help="主题色副标题")
    ap.add_argument("--series", default="WorkBuddy 实战系列", help="系列名（左上角标签）")
    ap.add_argument("--num", default="01", help="期号，如 01")
    ap.add_argument("--total", default="04", help="系列总期数，如 04")
    ap.add_argument("--accent", default="#58a6ff", help="主题色，hex 格式，如 #e5534b")
    ap.add_argument("--author", default="", help="左下角署名，如 公众号名 · ID")
    ap.add_argument("--out", default="cover.png", help="输出 PNG 路径")
    ap.add_argument("--font", default=None, help="中文字体路径（默认自动探测）")
    ap.add_argument("--demo", action="store_true", help="生成 4 张内置示例到 demo_output/")
    args = ap.parse_args()

    ctx = Ctx(args.font or detect_font())
    if args.demo:
        demo(ctx)
        return
    if not args.title:
        args.title = ["在这里写下你的主标题"]
    draw_cover(ctx, args.out, args.accent, args.title, args.subtitle,
               series=args.series, num=args.num, total=args.total, author=args.author)


if __name__ == "__main__":
    main()
