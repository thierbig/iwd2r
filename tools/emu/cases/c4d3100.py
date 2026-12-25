"""0x4D3100 CUIPanel::Render(): the part of a panel to redraw is its own dirty
rectangle, the manager's and every control that asks; then the background, the
controls it touches and, for a disabled panel, the dither."""
import struct

import gfx_model as gm

STUBS = dict(gm.LOCK_STUBS, **{
    'Mosaic': (0x7B0C80, '?Render@CVidMosaic@@QAEHHHHABVCRect@@0IH@Z', 'thiscall', 7),
    'Dither': (0x4D3610, '?RenderDither@CUIPanel@@QAEXABVCRect@@@Z', 'thiscall', 1),
    'Ime': (0x7C3140, '?sub_7C3140@CImm@@QAEXABVCRect@@V2@PAVCVidFont@@H@Z', 'thiscall', 7),
    'Border': (None, '?RenderBorderMosaic@iwd2r@@YA_NAAVCVidMosaic@@HHABVCRect@@IH@Z', 'cdecl', 6),
})
CASE = gm.case(0x4D3100, '?Render@CUIPanel@@QAEXXZ', 'CUIPanel::Render', 'void', STUBS)
# controls: origin, size, asks to be drawn
C = [((5, 6), (20, 10), 1), ((60, 40), (30, 30), 0), ((90, 70), (30, 30), 1)]
_B = dict(active=1, inactive=0, enabled=1, count=1, dirty=(10, 10, 40, 30), screen=(0, 0, 0, 0), controls=C,
          origin=(100, 50), size=(110, 90), ime=(0, 0, 0, 0), norm=(0, 0))
SETS = {'dirty': {}, 'inactive': dict(active=0), 'inactive-drawn': dict(active=0, inactive=1), 'clean': dict(count=0, controls=()),
        'clean-asks': dict(count=0), 'screen': dict(count=0, screen=(150, 60, 400, 80), controls=C[1:2]),
        'screen-and-dirty': dict(screen=(150, 60, 400, 80)), 'screen-misses': dict(count=0, controls=C[1:2], screen=(0, 0, 99, 40)),
        'disabled': dict(enabled=0), 'disabled-clean': dict(enabled=0, count=0, controls=()), 'two-counts': dict(count=2),
        'negative-count': dict(count=-1), 'normalized': dict(norm=(-8, 4), count=0), 'ime': dict(ime=(150, 60, 400, 400)),
        'ime-clean': dict(ime=(150, 60, 160, 70), count=0, controls=()), 'ime-outside': dict(ime=(1, 0, 2, 0)),
        'ime-disabled': dict(ime=(150, 60, 160, 70), enabled=0), 'empty-control': dict(count=0, controls=[((5, 5), (0, 9), 1)])}
SETS = {k: dict(_B, **v) for k, v in SETS.items()}


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx, stubs=STUBS)
    off = lambda n: g.off('CUIPanel', n)
    p, man, warp = g.blob(b'', 0x200), g.blob(b'', 0x100), g.blob(b'', 0x10)
    font = g.blob(b'font')
    vt, wvt = g.blob(b'', 0x80), g.blob(b'', 0x80)       # both builds keep the exe's virtual slots
    controls, nodes = [], [g.blob(b'', 12) for _ in inp['controls']]
    for i, (at, size, asks) in enumerate(inp['controls']):
        c = g.blob(b'', 0x60)
        g.poke(c, 'I', vt)
        g.poke(c + 0x0E, '4i', *at, *size)
        controls.append(c)
        g.poke(nodes[i], '3I', nodes[i + 1] if i + 1 < len(nodes) else 0, nodes[i - 1] if i else 0, c)
    for n, fmt, v in (('m_nID', 'I', (7,)), ('m_ptOrigin', '2i', inp['origin']), ('m_size', '2i', inp['size']),
                      ('m_nRenderCount', 'h', (inp['count'],)), ('m_bActive', 'I', (inp['active'],)),
                      ('m_rDirty', '4i', inp['dirty']), ('m_bInactiveRender', 'I', (inp['inactive'],)),
                      ('m_bEnabled', 'I', (inp['enabled'],)), ('m_rImeSuggestionsFrame', '4i', inp['ime']),
                      ('m_pImeSuggestionsFont', 'I', (font,)), ('m_pManager', 'I', (man,))):
        g.poke(p + off(n), fmt, *v)
    g.poke(p + off('m_lControls') + 4, '3I', nodes[0] if nodes else 0, nodes[-1] if nodes else 0, len(nodes))
    g.poke(man + g.off('CUIManager', 'm_pWarp'), 'I', warp)
    g.poke(man + g.off('CUIManager', 'field_9A'), '4i', *inp['screen'])
    g.poke(warp, 'I', wvt)

    def norm(this, i, r):
        was = g.rd_rect(r)
        dx, dy = inp['norm']
        if dx or dy:
            g.write(r, '4i', was[0] + dx, was[1] + dy, was[2] + dx, was[3] + dy)
        return 0, [i, was]
    s32 = lambda v: v - (v >> 31 << 32)
    g.on('Mosaic', lambda this, surf, x, y, r, clip, fl, d: (1, [
        this == p + off('m_mosBackground'), surf, s32(x), s32(y), g.rd_rect(r), g.rd_rect(clip), fl, d]))
    g.on('Dither', lambda this, r: (0, [this == p, g.rd_rect(r)]))
    g.on('Ime', lambda this, r, a, b, c, d, f, dem: (0, [g.rd_rect(r), [s32(v) for v in (a, b, c, d)], f == font, dem]))
    g.on('Border', lambda *_: (0, None))
    m = g.start([], this=p)
    g.write(wvt + 0x10, 'I', g._model('NormalizePanelRect', 'thiscall', 2, lambda this, i, r: norm(this, i, r)))
    g.write(vt + 0x64, 'I', g._model('NeedRender', 'thiscall', 0, lambda this: (
        inp['controls'][controls.index(this)][2], ['asks', controls.index(this)])))
    g.write(vt + 0x58, 'I', g._model('Render', 'thiscall', 1, lambda this, f: (
        1, ['draws', controls.index(this), f, g.rd_rect(this + 0x22)])))
    return m
