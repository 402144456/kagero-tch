# -*- coding: utf-8 -*-
"""把渲染风格改回 v1.4（照原图核心色 + 柔光），保留这次的区域/不透明底处理"""
p = r"D:\金手指\_ui_render.py"
s = open(p, encoding='utf-8').read()

ADD = '''

def classic_colors(px):
    """v1.4 的取色：核心取 alpha>=240 的平均，柔光取 24..96 的平均"""
    cr = cg = cb = cn = 0
    gr = gg = gb = gn = 0
    for (r, g, b, a) in px:
        if a >= 240:
            cr += r; cg += g; cb += b; cn += 1
        elif 24 <= a < 96:
            gr += r; gg += g; gb += b; gn += 1
    core = (cr // cn, cg // cn, cb // cn) if cn else (247, 247, 247)
    glow = (gr // gn, gg // gn, gb // gn) if gn else (122, 122, 122)
    return core, glow

'''
if 'def classic_colors' not in s:
    s = s.replace('def _mode_bg(rows):', ADD.strip('\n') + '\n\n\ndef _mode_bg(rows):', 1)

s = s.replace('''    top, bottom, outline = engrave_colors(rows)
    canvas = render_engraved(text, w, h, target_bbox=bb, top_rgb=top,
                             bottom_rgb=bottom, outline_rgb=outline, path=path)''',
'''    core, glow = classic_colors(rows)
    canvas = render_label(text, w, h, target_bbox=bb, core_rgb=core, glow_rgb=glow,
                          glow_alpha=0.7, glow_blur=3, glow_offset=(0, 2), path=path)''')

s = s.replace('''    top, bottom, outline = engrave_colors(old)
    if opaque:
        base = fill_box_from_left(rows, w, h, (x0, y0, x1, y1), cols)
    else:
        base = fill_box_from_blur(rows, w, h, (x0, y0, x1, y1))
    canvas = render_engraved(text, bw, bh, target_bbox=local_bb, top_rgb=top,
                             bottom_rgb=bottom, outline_rgb=outline, path=path)''',
'''    core, glow = classic_colors(old)
    if opaque:
        base = fill_box_from_left(rows, w, h, (x0, y0, x1, y1), cols)
    else:
        base = fill_box_from_blur(rows, w, h, (x0, y0, x1, y1))
    canvas = render_label(text, bw, bh, target_bbox=local_bb, core_rgb=core, glow_rgb=glow,
                          glow_alpha=0.7, glow_blur=3, glow_offset=(0, 2), path=path)''')

s = s.replace('''    if size <= 34:
        # 小字号笔画偏细，做一次 3x3 最大值膨胀，贴近原图字重
        img = img.filter(ImageFilter.MaxFilter(3))
''', '')

open(p, 'w', encoding='utf-8').write(s)
print('classic_colors 已加:', 'def classic_colors' in s)
print('render_whole 用 classic:', 'core, glow = classic_colors(rows)' in s)
print('draw_box 用 classic:', 'core, glow = classic_colors(old)' in s)
print('膨胀已移除:', 'MaxFilter(3)' not in s)
