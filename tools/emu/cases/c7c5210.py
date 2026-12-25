"""0x7C5210 CVidCell::FXRender3d(x, y, rect, flags, transparency, alpha): as Render3d
for the effect texture; it too releases the resource once."""
import gfx_model as gm

FX = True
STUBS = dict(gm.LOCK_STUBS, **{
    'SetPalette': (0x7BF390, '?SetPalette@CVidPalette@@QAEXPAURGBQUAD@@HG@Z', 'thiscall', 3),
    'Realize': (0x7BF150, '?Realize@CVidPalette@@QAEXPAIHIPAUCVIDIMG_PALETTEAFFECT@@I@Z', 'thiscall', 5),
    'Release': (0x77F820, '?Release@CResCell@@QAEHXZ', 'thiscall', 0),
    'Draw': (0x7C5330, '?FXRender3d@CVidCell@@QAEHHHABVCRect@@0EIH@Z', 'thiscall', 7),
})
CASE = gm.case(0x7C5210, '?FXRender3d@CVidCell@@QAEHHHABVCRect@@IHH@Z', 'CVidCell::FXRender3d', 'u32', STUBS,
               data={'pal': (0x9064F8, '?rgbTempPal@CVidImage@@2PAIA'),
                     'w': (0x8BA31C, '?SCREENWIDTH@CVideo@@2GA'), 'h': (0x8BA31E, '?SCREENHEIGHT@CVideo@@2GA')})
SETS = {f'f{f}-p{p}-s{s}-t{t}-a{a}': dict(frame=f, changed=p, shadow=s, trans=t, alpha=a, ok=1, flags=0x41)
        for f in (0, 1) for p in (0, 1) for s in (0, 1) for t in (-1, 0, 200) for a in (0, 1)}
SETS['draw-fails'] = dict(frame=0, changed=0, shadow=1, trans=-1, alpha=0, ok=0, flags=0)


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx, stubs=STUBS)
    this = g.blob(b'', 0x100)
    vt, frame, header = g.blob(b'', 0x40), g.blob(b'frame'), g.blob(b'palette')
    res = g.blob(b'', 0xA0)
    clip = g.blob(b'\1\0\0\0\2\0\0\0\3\0\0\0\4\0\0\0')
    g.poke(res + (0x6A if side == 'orig' else g.off('CResCell', 'm_pPalette')), 'I', header)
    co = lambda n: g.off('CVidCell', n)
    g.poke(this, 'I', vt)
    g.poke(this + co('pRes'), 'I', res)
    g.poke(this + co('m_pFrame'), 'I', frame if inp['frame'] else 0)
    g.poke(this + co('m_bPaletteChanged'), 'I', inp['changed'])
    g.poke(this + co('m_bShadowOn'), 'B', inp['shadow'])

    def draw(this_, *a):
        a = list(a)
        i = 3 if FX else 2                          # the clip lives on the caller's stack
        a[i] = g.rd_rect(a[i])
        if FX:
            a[2] = a[2] == clip
        a[i + 1] &= 0xFF
        return inp['ok'], a
    g.on('SetPalette', lambda t, p, n, k: (0, [t - this, p == header, n, k & 0xFFFF]))
    g.on('Realize', lambda t, d, bpp, fl, aff, tr: (0, [t - this, d == g.a('pal'), bpp, fl, aff - this, tr]))
    g.on('Release', lambda t: (0, [t == res]))
    g.on('Draw', draw)
    m = g.start([11, -7, clip, inp['flags'], inp['trans'], inp['alpha']], this=this)
    g.write(vt + 0x18, 'I', g._model('GetFrame', 'thiscall', 1, lambda t, d: (
        g.write(this + co('m_pFrame'), 'I', frame) or 1, [d])))
    g.write(g.a('pal'), '256I', *range(100, 356))
    g.write(g.a('w'), 'H', 800)
    g.write(g.a('h'), 'H', 600)
    m.at_end.append(lambda: ['palette', list(g.read(g.a('pal'), '256I'))])
    return m
