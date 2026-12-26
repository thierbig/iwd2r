"""0x7BEEE0 CVidPalette::~CVidPalette(): frees the colours of a range palette
that owns them, and only those."""
import gfx_model as gm

CASE = gm.case(0x7BEEE0, '??1CVidPalette@@QAE@XZ', 'CVidPalette::~CVidPalette', 'void')
SETS = {f'type{t}-owner{o}-colours{p}': dict(t=t, o=o, p=p) for t in (0, 1, 2) for o in (0, 1) for p in (0, 1)}


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx)
    p = g.blob(b'', 0x24)
    colours = g.blob(b'c' * 1024) if inp['p'] else 0
    g.poke(p + g.off('CVidPalette', 'm_pPalette'), 'I', colours)
    g.poke(p + g.off('CVidPalette', 'm_nType'), 'H', inp['t'])
    g.poke(p + g.off('CVidPalette', 'm_bPaletteOwner'), 'B', inp['o'])
    g.freed({colours: 'colours'})
    return g.start([], this=p)
