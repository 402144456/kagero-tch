# -*- coding: utf-8 -*-
"""把授權水印「烙」到貼圖角上（半透明白字 + 深色描邊，局部區域，不影響其它像素）"""
from PIL import Image, ImageDraw, ImageFont
import _ui_render as R


def stamp(rows, w, h, text, xy, size=30, color=(255, 255, 255), alpha=170,
          outline=(0, 0, 0), stroke=2, path=R.FONT_BOLD):
    """rows: RGBA 行優先列表；xy = 文字左下角（texture 座標）"""
    f = R._font(size, path)
    probe = ImageDraw.Draw(Image.new('L', (4, 4)))
    x0, y0, x1, y1 = probe.textbbox((0, 0), text, font=f, stroke_width=stroke)
    tw, th = x1 - x0 + 2, y1 - y0 + 2
    x = int(xy[0] - (x1 - x0))
    y = int(xy[1] - (y1 - y0)) - stroke
    canvas = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)
    d.text((x - x0, y - y0), text, font=f, fill=color + (255,),
           stroke_width=stroke, stroke_fill=outline + (220,))
    # 整体透明度
    a = canvas.getchannel('A').point(lambda v: v * alpha // 255)
    canvas.putalpha(a)
    base = Image.new('RGBA', (w, h))
    base.putdata(rows)
    base.alpha_composite(canvas)
    return list(base.getdata())
