"""0x7930F0 CVidFont::SetColor(foreground, background, bForce): a changed colour
rebuilds the palette, or in 3D only marks it as changed."""
import gfx_model as gm

STUBS = {'Realize': (0x793570, '?RealizePalette@CVidFont@@QAEXII@Z', 'thiscall', 2)}
CASE = gm.case(0x7930F0, '?SetColor@CVidFont@@QAEXIIH@Z', 'CVidFont::SetColor', 'void', STUBS)
SETS = {f'fg{f}-bg{b}-force{k}-3d{d}': dict(f=f, b=b, k=k, d=d) for f in (0, 1) for b in (0, 1) for k in (0, 1) for d in (0, 1)}


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx, is3d=inp['d'], stubs=STUBS)
    v = g.vid_image('CVidFont', 0x520)
    g.poke(v + g.off('CVidFont', 'm_rgbForegroundColor'), 'I', 0x112233)
    g.poke(v + g.off('CVidFont', 'm_rgbBackgroundColor'), 'I', 0x445566)
    g.on('Realize', lambda this, f, b: (0, [this == v, f, b]))
    return g.start([0x112233 + inp['f'], 0x445566 + inp['b'], inp['k']], this=v)
