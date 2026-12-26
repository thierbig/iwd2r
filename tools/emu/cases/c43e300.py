"""CBaldurProjector::sub_43E300 (exe 0x43E300) - void thiscall(HBINK bnk), ret
4: one frame of a movie, with its subtitles.

  0x43E371  the movie is centred; one that is larger than the screen in either
            direction is not drawn at all (0x43E38D, 0x43E395, signed)
  0x43E3CE  the first frames clear the back buffer
  0x43E406  subtitles: one more frame; a line whose time has come is taken over,
            its band cleared (again while the surface is lost or busy,
            0x43E4C2, 0x43E4D0) and drawn
  0x43E4DD  the band goes onto the back buffer, four font heights above the
            bottom.  The font is asked twice for its height and the second
            answer counts, unless the band already sits higher (0x43E539)
  0x43E3B5  for the band's x the movie counts double in widescreen mode
  0x43E5A3  a lost back buffer is restored and locked until it works; when it
            cannot be restored the frame is skipped (0x43E5B3)
  0x43E61D  no next frame after the last

Everything the function calls is stubbed and compared by content: which surface,
which rectangle, which text.  The DirectDraw surface is a COM object in the exe
and platform/ddraw_shim.h's class in ours.

Not compared: the argument of Unlock.  The exe passes the address of the pointer
(0x43E5F5), ours the pointer; DirectDraw ignores it for a whole-surface lock.
"""
import struct

import lib_model

CASE = {
    'name': 'CBaldurProjector::sub_43E300',
    'short': 'CBaldurProjector::sub_43E300',
    'exe': 0x43E300,
    'ours': ('map', '?sub_43E300@CBaldurProjector@@QAEXPAUBINK@@@Z'),
    'convention': 'thiscall', 'this_class': 'CBaldurProjector', 'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'gchitin_orig': 0x8CF6D8, 'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbaldur_orig': 0x8CF6DC, 'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'subs_orig': 0x8CFF30,
        'subs_ours': ('map', '?pProjectorSubtitles@CBaldurProjector@@2PAVCProjectorSubtitles@@A'),
        'sw_orig': 0x8BA31C, 'sw_ours': ('map', '?SCREENWIDTH@CVideo@@2GA'),
        'sh_orig': 0x8BA31E, 'sh_ours': ('map', '?SCREENHEIGHT@CVideo@@2GA'),
        'fontheight_orig': 0x793050,
        'fontheight_ours': ('map', '?GetFontHeight@CVidFont@@QAEFE@Z'),
        'torgb_orig': 0x795D50, 'torgb_ours': ('map', '?ConvertToSurfaceRGB@CVidMode@@QAEII@Z'),
        'check_orig': 0x799F40, 'check_ours': ('map', '?CheckResults@CVidMode@@QAEHH@Z'),
        'blt_orig': 0x7B6840,
        'blt_ours': ('map', '?Blt@CVidBlitter@@QAEHPAVIDirectDrawSurface@@PAURECT@@01IPAUDDBLTFX@@@Z'),
        'render_orig': 0x43F9B0, 'render_ours': ('map', '?Render@CProjectorSubtitles@@QAEXXZ'),
        'vt_mode_ours': ('map', '??_7CVidMode@@6B@'),
        'erase_ours': ('map', '?EraseScreen@CVidMode@@UAEHII@Z'),
        'flip_ours': ('map', '?Flip@CVidMode@@UAEHH@Z'),
        'vt_surface_ours': ('map', '??_7Surface@?A0x00000000@@6B@'),
        'bltfast_ours': ('map', '?BltFast@Surface@?A0x00000000@@UAEHIIPAVIDirectDrawSurface@@PAURECT@@I@Z'),
        'lock_ours': ('map', '?Lock@Surface@?A0x00000000@@UAEHPAURECT@@PAUDDSURFACEDESC@@IPAX@Z'),
        'unlock_ours': ('map', '?Unlock@Surface@?A0x00000000@@UAEHPAX@Z'),
        'restore_ours': ('map', '?Restore@Surface@?A0x00000000@@UAEHXZ'),
        # the HD pack's movie hooks: no pack movie is open here
        'subframe_ours': ('map', '?SubtitleFrame@movie@platform@@YAHH@Z'),
        'setband_ours': ('map', '?SetBand@movie@platform@@YAXHHHH@Z'),
        **lib_model.extra('cstring', 'mem_ours'),
    },
    'returns': 'void',
}

OK, LOST, BUSY, FAIL = 0, 0x887601C2, 0x8876021C, 0x80004005
LINES = [(10, b'first'), (20, b'second'), (0, b'')]
SUBS = dict(lines=LINES, frame=3, line=0)
SETS = {
    'plain': dict(),
    'last-frame': dict(frame_num=100),
    'exact-size': dict(movie=(800, 600)),
    'odd-size': dict(movie=(641, 479)),
    'one-too-wide': dict(movie=(801, 480)),
    'one-too-high': dict(movie=(640, 601)),
    'too-wide': dict(movie=(1024, 480)),
    'too-high': dict(movie=(640, 768)),
    'erase': dict(erase=4), 'erase-last': dict(erase=1), 'erase-negative': dict(erase=-1),
    # subtitles
    'subs-waiting': dict(subs=SUBS),
    'subs-due': dict(subs=dict(SUBS, frame=9)),
    'subs-late': dict(subs=dict(SUBS, frame=30)),
    'subs-second': dict(subs=dict(SUBS, frame=19, line=1)),
    'subs-at-end': dict(subs=dict(SUBS, frame=50, line=2)),
    'subs-negative-time': dict(subs=dict(lines=[(-5, b'x')], frame=50, line=0)),
    'subs-no-lines': dict(subs=dict(lines=None, frame=3, line=0)),
    'subs-lost': dict(subs=dict(SUBS, frame=9), blt=[LOST, BUSY, OK]),
    'subs-blt-fails': dict(subs=dict(SUBS, frame=9), blt=[FAIL]),
    'subs-wide': dict(subs=SUBS, wide=1),
    'subs-wide-large': dict(subs=SUBS, wide=1, screen=(1600, 1200)),
    'subs-wide-odd': dict(subs=SUBS, wide=1, movie=(641, 480), screen=(1025, 768)),
    'subs-font-shrinks': dict(subs=SUBS, font=[14, 12, 13]),
    'subs-font-grows': dict(subs=SUBS, font=[14, 16, 17]),
    'subs-font-negative': dict(subs=SUBS, font=[-3, -3, -2]),
    'subs-too-wide': dict(subs=SUBS, movie=(1024, 480)),
    'subs-erase': dict(subs=dict(SUBS, frame=9), erase=2),
    # the back buffer
    'lock-lost': dict(lock=[LOST, OK]),
    'lock-lost-twice': dict(lock=[LOST, LOST, OK]),
    'lock-lost-for-good': dict(lock=[LOST], restore=[FAIL]),
    'lock-lost-then-gone': dict(lock=[LOST, LOST], restore=[OK, LOST]),
    'lock-other-error': dict(lock=[FAIL]),
    'lock-lost-then-error': dict(lock=[LOST, FAIL]),
}


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc
    pack = struct.pack

    off = {'chitin.engine': 0x3C4, 'chitin.blitter': 0x7F2, 'baldur.projector': 0x1C5C,
           'baldur.wide': 0x4A28, 'engine.mode': 4, 'mode.surfaces': 0xA0, 'p.font': 0x14A,
           'p.erase': 0x65A, 'p.type': 0x662, 'p.do': 0x666, 'p.next': 0x66E, 'p.copy': 0x67A,
           's.text': 0, 's.frame': 4, 's.lines': 8, 's.line': 0xC, 's.rect': 0x14,
           'l.time': 0, 'l.text': 4, 'desc.pitch': 0x10, 'desc.ptr': 0x24, 'fx.color': 0x50}
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        at = lambda cls, name: layout.our_offsets(pdb, cls)[name][0]
        off = {'chitin.engine': at('CChitin', 'pActiveEngine'),
               'chitin.blitter': at('CChitin', 'cVideo') + at('CVideo', 'cVidBlitter'),
               'baldur.projector': at('CBaldurChitin', 'm_pEngineProjector'),
               'baldur.wide': at('CBaldurChitin', 'field_4A28'),
               'engine.mode': at('CWarp', 'pVidMode'), 'mode.surfaces': at('CVidMode', 'pSurfaces'),
               'p.font': at('CBaldurProjector', 'field_14A'),
               'p.erase': at('CBaldurProjector', 'field_65A'),
               'p.type': at('CBaldurProjector', 'm_pfnBinkDDSurfaceType'),
               'p.do': at('CBaldurProjector', 'm_pfnBinkDoFrame'),
               'p.next': at('CBaldurProjector', 'm_pfnBinkNextFrame'),
               'p.copy': at('CBaldurProjector', 'm_pfnBinkCopyToBuffer'),
               's.text': at('CProjectorSubtitles', 'm_sText'),
               's.frame': at('CProjectorSubtitles', 'field_4'),
               's.lines': at('CProjectorSubtitles', 'm_pLines'),
               's.line': at('CProjectorSubtitles', 'field_C'),
               's.rect': at('CProjectorSubtitles', 'rcRect'),
               'l.time': at('CProjectorSubtitlesLine', 'field_0'),
               'l.text': at('CProjectorSubtitlesLine', 'm_sText'),
               'desc.pitch': at('DDSURFACEDESC', 'lPitch'), 'desc.ptr': at('DDSURFACEDESC', 'lpSurface'),
               'fx.color': at('DDBLTFX', 'dwFillColor')}

    arg = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', blk_alloc(0x10), 0x10, [('bnk', arg, 4, 'val')])
    lib = lib_model.Lib(m, side, addrs)
    w32 = lambda a, v: m.uc.mem_write(a, pack('<I', v & 0xFFFFFFFF))
    s32 = lambda a: lib_model._signed(lib.u32(a))

    this = lib.big_block(0x6C0)
    m.this_addr = this
    chitin, engine, mode, surfaces = (lib.big_block(n) for n in (0x4A60, 0x10, 0x100, 0x40))
    back, band, bnk = lib.big_block(0x10), lib.big_block(0x10), blk_alloc(0x10)
    names = {back: 'back', band: 'band', 0: None}
    for g in ('gchitin_', 'gbaldur_'):
        w32(addrs[g + side], chitin)
    w32(chitin + off['chitin.engine'], engine)
    w32(chitin + off['baldur.projector'], this)
    w32(chitin + off['baldur.wide'], inp.get('wide', 0))
    w32(engine + off['engine.mode'], mode)
    w32(mode + off['mode.surfaces'], surfaces)
    w32(surfaces, back)
    w32(surfaces + 4 * 8, band)
    sw, sh = inp.get('screen', (800, 600))
    m.uc.mem_write(addrs['sw_' + side], pack('<H', sw))
    m.uc.mem_write(addrs['sh_' + side], pack('<H', sh))
    w32(this + off['p.erase'], inp.get('erase', 0))
    w32(arg, bnk)
    width, height = inp.get('movie', (640, 480))
    m.uc.mem_write(bnk, pack('<4I', width, height, 100, inp.get('frame_num', 7)))   # BINK header

    sub = inp.get('subs')
    subs = lib.big_block(0x30) if sub else 0
    w32(addrs['subs_' + side], subs)
    if sub:
        w32(subs + off['s.text'], lib.new_chars(b'before'))
        w32(subs + off['s.frame'], sub['frame'])
        w32(subs + off['s.line'], sub['line'])
        m.uc.mem_write(subs + off['s.rect'], pack('<4i', 0, 0, 640, 56))
        if sub['lines'] is not None:
            lines = lib.big_block(8 * len(sub['lines']))
            w32(subs + off['s.lines'], lines)
            for i, (when, text) in enumerate(sub['lines']):
                w32(lines + 8 * i + off['l.time'], when)
                w32(lines + 8 * i + off['l.text'], lib.new_chars(text))

    fonts, blts = list(inp.get('font', [14, 14, 14])), list(inp.get('blt', []))
    locks, restores = list(inp.get('lock', [])), list(inp.get('restore', []))
    rect = lambda a: list(struct.unpack('<4i', m.uc.mem_read(a, 16))) if a else None

    def lock(_m, a):
        w32(a[2] + off['desc.pitch'], 0x640)
        w32(a[2] + off['desc.ptr'], 0x12340000)
        ret = locks.pop(0) if locks else OK
        return ret, [names[a[0]], a[1], a[3], a[4], hex(ret)]

    def stub(name, key, nargs, action, conv='thiscall'):
        m.add_stub({'name': name, 'kind': 'code', 'addr': addrs[f'{key}_{side}'], 'conv': conv,
                    'nargs': nargs, 'pop': 4 * nargs, 'action': action})

    def virtual(name, key, slot, nargs, action, vt, com):
        """A virtual call.  com: the exe passes the object on the stack."""
        spec = {'name': name, 'action': action}
        if side == 'orig':
            n = nargs + (1 if com else 0)
            m.add_stub(dict(spec, kind='iat', addr=vt + slot, conv='stdcall' if com else 'thiscall',
                            nargs=n, pop=4 * n))
        else:
            m.add_stub(dict(spec, kind='code', addr=addrs[key + '_ours'], conv='thiscall',
                            nargs=nargs, pop=4 * nargs))

    vt_mode, vt_surface = lib.big_block(0x100), lib.big_block(0x100)
    w32(mode, vt_mode if side == 'orig' else addrs['vt_mode_ours'])
    for s in (back, band):
        w32(s, vt_surface if side == 'orig' else addrs['vt_surface_ours'])
    virtual('EraseScreen', 'erase', 0xB4, 2, lambda _m, a: (1, [a[0] == mode, a[1], a[2]]), vt_mode, False)
    virtual('Flip', 'flip', 0xB8, 1, lambda _m, a: (1, [a[0] == mode, a[1]]), vt_mode, False)
    virtual('BltFast', 'bltfast', 0x1C, 5, lambda _m, a: (
        0, [names[a[0]], lib_model._signed(a[1]), lib_model._signed(a[2]), names[a[3]], rect(a[4]), a[5]]),
        vt_surface, True)
    virtual('Lock', 'lock', 0x64, 4, lock, vt_surface, True)
    virtual('Restore', 'restore', 0x6C, 0, lambda _m, a: (restores.pop(0) if restores else OK, [names[a[0]]]),
            vt_surface, True)
    virtual('Unlock', 'unlock', 0x80, 1, lambda _m, a: (0, [names[a[0]]]), vt_surface, True)

    stub('GetFontHeight', 'fontheight', 1, lambda _m, a: (
        0x7F0000 | (fonts.pop(0) & 0xFFFF), [hex(a[0] - this - off['p.font']), a[1] & 0xFF]))
    stub('ConvertToSurfaceRGB', 'torgb', 1, lambda _m, a: (0x5A5A, [a[0] == mode, a[1]]))
    stub('CheckResults', 'check', 1, lambda _m, a: (1, [a[0] == mode, hex(a[1])]))
    stub('Blt', 'blt', 6, lambda _m, a: (
        blts.pop(0) if blts else OK,
        [a[0] == chitin + off['chitin.blitter'], names[a[1]], rect(a[2]), names[a[3]], rect(a[4]), hex(a[5]),
         hex(lib.u32(a[6] + off['fx.color']))]))
    stub('Render', 'render', 0, lambda _m, a: (0, [a[0] == subs, lib.get(a[0] + off['s.text']),
                                                   s32(a[0] + off['s.line'])]))

    if side == 'ours':
        for name, key, nargs, action in (('SubtitleFrame', 'subframe', 1, lambda _m, a: (a[0], None)),
                                         ('SetBand', 'setband', 4, lambda _m, a: (0, None))):
            m.add_stub({'name': name, 'kind': 'code', 'addr': addrs[key + '_ours'], 'conv': 'cdecl',
                        'nargs': nargs, 'pop': 0, 'action': action})

    def bink(name, field, nargs, action):
        m.add_stub({'name': name, 'kind': 'iat', 'addr': this + off[field], 'conv': 'stdcall',
                    'nargs': nargs, 'pop': 4 * nargs, 'action': action})

    bink('BinkDDSurfaceType', 'p.type', 1, lambda _m, a: (3, [names[a[0]]]))
    bink('BinkDoFrame', 'p.do', 1, lambda _m, a: (0, [a[0] == bnk]))
    bink('BinkNextFrame', 'p.next', 1, lambda _m, a: (0, [a[0] == bnk]))
    bink('BinkCopyToBuffer', 'p.copy', 7, lambda _m, a: (0, [a[0] == bnk] + [hex(x) for x in a[1:]]))

    m.at_end.append(lambda: ['after', [s32(this + off['p.erase'])] + (
        [lib.get(subs + off['s.text']), s32(subs + off['s.frame']), s32(subs + off['s.line'])] if sub else [])])
    return m
