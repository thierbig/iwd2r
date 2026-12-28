"""Differential emu case: 0x56BF30 CGameObject84F0DC::CGameObject84F0DC.

9-arg ctor (retn 0x24): three const CProjectileAreaExplosion{,2,3}& payload
blocks, CGameArea*, const CPoint&, short radius, uchar speed, uchar wallFlag,
ushort duration.  Both sides run their real body; the seams are stubbed at
the callees (base ctors, CVidCell/CSound/Explosion2/3/IcewindCVisualEffect
ctors, SequenceSet/FrameSet, operator new[], CGameObjectArray::Add,
CGameObject::AddToArea, the vtable slot-0 deleting dtor, and the exe-only
TString PrepareAssign/Tidy CoW helpers).  operator new[] is scripted to hand
out pre-bumped deterministic blocks so grid/particles/states writes land at
identical addresses on both sides; null returns are scripted per set to
drive the three delete-this arms (grid/particles/states new == 0) and Add's
return drives the AddToArea-vs-delete tail.

The exe reaches CVidMode::GetEllipseArcPixelList through the real chain
[*0x8CF6DC +0x3C4] -> [+4] -> vtable slot 0xC0; the chain objects are
planted and slot 0xC0 points at a STUB_PAGE pocket stub on both sides.
Ours calls g_pBaldurChitin->GetCurrentVideoMode() (stubbed inline_ok) to
land on the same pocket.  Dest TStrings (m_explosion2/3 sub-strings) and the
MFC-CString field_20C go through the strings lane (content compare, live
ours offsets); payload-arg blocks are read through each side's own layout
(asserted equal to the exe's pack(2) layout at build time).
"""

CASE = {
    'name': 'CGameObject84F0DC::CGameObject84F0DC',
    'short': 'CGameObject84F0DC ctor',
    'exe': 0x56BF30,
    'ours': ('map', '??0CGameObject84F0DC@@QAE@ABVCProjectileAreaExplosion@@'
                    'ABVCProjectileAreaExplosion2@@ABVCProjectileAreaExplosion3@@'
                    'PAVCGameArea@@ABVCPoint@@FEEG@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameObject84F0DC',
    'this_size': 0x2A4,
    'members': (),
    'field_mapped': False,
    # dest TStrings named by their m_pData offset (exe literals; ours
    # rewritten LIVE in build via layout.nested_offset + 4).  field_20C is a
    # 4-byte MFC CString (explicit spans; the exe stores the empty-singleton
    # 0x8c1758 pointer, ours stores its own empty-data pointer).
    'strings': [{'orig': 0x214, 'ours': 0},
                {'orig': 0x224, 'ours': 0},
                {'orig': 0x246, 'ours': 0},
                {'orig': 0x256, 'ours': 0},
                {'orig': 0x20C, 'ours': 0}],
    'extra': {
        'base_ours': ('map', '??0CGameObject@@QAE@XZ'),
        'vidcell_ours': ('map', '??0CVidCell@@QAE@XZ'),
        'palette_ours': ('map', '??0CVidPalette@@QAE@G@Z'),
        'sound_ours': ('map', '??0CSound@@QAE@XZ'),
        'expl2_ours': ('map', '??0CProjectileAreaExplosion2@@QAE@XZ'),
        'expl3_ours': ('map', '??0CProjectileAreaExplosion3@@QAE@XZ'),
        'vfx_ours': ('map', '??0IcewindCVisualEffect@@QAE@XZ'),
        'seqset_ours': ('map', '?SequenceSet@CVidCell@@QAEHF@Z'),
        'frameset_ours': ('map', '?FrameSet@CVidCell@@QAEHF@Z'),
        'newarray_ours': ('map', '??_U@YAPAXI@Z'),
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'mset_ours': ('import', 'memset'),
        'mcpy_ours': ('import', 'memcpy'),
        'add_ours': ('map', '?Add@CGameObjectArray@@QAEEPAHPAVCGameObject@@I@Z'),
        'addtoarea_ours': ('map',
                           '?AddToArea@CGameObject@@UAEXPAVCGameArea@@ABVCPoint@@HE@Z'),
        'dtor_ours': ('map', '??_GCGameObject84F0DC@@UAEPAXI@Z'),
        'gvm_ours': ('map', '?GetCurrentVideoMode@CChitin@@QAEPAVCVidMode@@XZ'),
        'chitinb_orig': 0x8CF6DC,
        'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'vptr_norm': True,
    'returns': 'ptr',
}

# TString internals (PrepareAssign 0x44BC20 / Tidy 0x448D50) run REAL on the
# exe side and ours runs its real TString code — same rule as c56da10. With
# empty sources the inline operator= emission takes the fresh-dest path, where
# real PrepareAssign zeroes the three members and returns FALSE, so the copy
# is skipped; no allocator call is made on either side.


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)

    # deterministic payload blocks (same addresses both sides)
    half = (inp['r'] - 1) // 16
    gsz = max((half + 2 + half + 1) ** 2, 1)
    ntot = (inp['a1'] + 1) + (inp['a2'] + 1)
    partb = blk_alloc(max(ntot * 0x40, 1))
    stateb = blk_alloc(max(ntot * 4, 1))
    ex1 = blk_alloc(0x50)
    ex2 = blk_alloc(0x50)
    ex3 = blk_alloc(0x60)
    area = blk_alloc(0x10)
    pos = blk_alloc(8)
    rb = blk_alloc(4)
    spb = blk_alloc(4)
    wmb = blk_alloc(4)
    db = blk_alloc(4)
    chb = blk_alloc(0x400)
    eng = blk_alloc(8)
    pvid = blk_alloc(0x100)
    fakevt = blk_alloc(0x100)
    empty = blk_alloc(8)

    news = [blk_alloc(gsz), partb, stateb]
    if inp['null']:
        news[inp['null'] - 1] = 0

    arc_pkt = STUB_PAGE + 0x300

    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [
        ('explosion1', ex1, 0x50, 'ref'),
        ('explosion2', ex2, 0x50, 'ref'),
        ('explosion3', ex3, 0x60, 'ref'),
        ('area', area, 0x10, 'ref'),
        ('pos', pos, 8, 'ref'),
        ('radius', rb, 4, 'val'),
        ('speed', spb, 4, 'val'),
        ('wall', wmb, 4, 'val'),
        ('duration', db, 4, 'val'),
    ])

    def w(addr, data):
        m.uc.mem_write(addr, data)

    import struct as _s
    w(empty, b'\x00' * 8)
    if news[0]:
        w(news[0], b'\x00' * gsz)
    if news[1]:
        w(news[1], b'\x00' * max(ntot * 0x40, 1))
    if news[2]:
        w(news[2], b'\x00' * max(ntot * 4, 1))
    # payload blocks: deterministic nonzero fill, then the two TStrings of
    # each block zeroed (m_pData +4, m_nLen +8, m_nRes +0xC / +0x14..+0x1C)
    for base, n in ((ex1, 0x50), (ex2, 0x50), (ex3, 0x60)):
        w(base, bytes((i * 0x11 + 0x13) & 0xFF for i in range(n)))
        for off in (4, 8, 0xC, 0x14, 0x18, 0x1C):
            w(base + off, b'\x00\x00\x00\x00')
    # No lingering points: ours counts itself as a user of them.
    w(ex3 + 0x2C, b'\x00' * 4)
    w(area, b'\x00' * 0x10)
    w(pos, _s.pack('<ii', inp['x'], inp['y']))
    w(rb, _s.pack('<i', inp['r']))
    w(spb, _s.pack('<I', inp['sp']))
    w(wmb, _s.pack('<I', inp['wm']))
    w(db, _s.pack('<I', inp['dur']))
    # exe chitin chain: [*0x8CF6DC] -> [+0x3C4] engine -> [+4] pVidMode;
    # planted before the run so the exe's real deref chain lands on fakevt
    w(chb + 0x3C4, _s.pack('<I', eng))
    w(eng + 4, _s.pack('<I', pvid))
    w(pvid, _s.pack('<I', fakevt))
    w(fakevt + 0xC0, _s.pack('<I', arc_pkt))
    w(addrs['chitinb_' + side], _s.pack('<I', chb))

    if side == 'ours':
        from pathlib import Path
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        cls = CASE['this_class']
        # payload-arg reads go through our own layout: assert it matches the
        # exe's pack(2) view so the shared blocks decode identically
        assert layout.nested_offset(pdb, 'CProjectileAreaExplosion',
                                    ('m_animation',)) == 0
        assert layout.nested_offset(pdb, 'CProjectileAreaExplosion',
                                    ('m_visualEffect',)) == 0x20
        assert layout.nested_offset(pdb, 'CProjectileAreaExplosion3',
                                    ('m_animation',)) == 0
        _paths = {0x214: ('m_explosion2', 'm_animation'),
                  0x224: ('m_explosion2', 'm_sound'),
                  0x246: ('m_explosion3', 'm_animation'),
                  0x256: ('m_explosion3', 'm_sound')}
        for entry in CASE['strings']:
            if entry['orig'] in _paths:
                entry['ours'] = (layout.nested_offset(pdb, cls,
                                 _paths[entry['orig']]) + 4)  # names m_pData
                entry['ours_shape'] = 'tstring'
            else:  # 0x20C MFC-CString field_20C, one 4-byte m_pchData slot
                entry['ours'] = layout.our_offsets(pdb, cls)['field_20C'][0]
                entry['orig_span'] = (0x20C, 0x210)
                entry['ours_span'] = (entry['ours'], entry['ours'] + 4)

    # ---- stub table ----------------------------------------------------
    # pop = stack bytes the CALLEE pops (ret N): 'this' rides in ECX, so a
    # plain ctor is nargs 0 / pop 0; cdecl callees pop nothing (pop 0).
    m.add_stub({'name': 'CGameObject::CGameObject', 'kind': 'code',
                'addr': addrs['base_' + side] if side == 'ours' else 0x4C7B30,
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'ret': 'ecx'})
    m.add_stub({'name': 'CVidCell::CVidCell', 'kind': 'code',
                'addr': addrs['vidcell_ours'] if side == 'ours' else 0x7ACD70,
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'ret': 'ecx'})
    m.add_stub({'name': 'CVidPalette::CVidPalette', 'kind': 'code',
                'addr': addrs['palette_ours'] if side == 'ours' else 0x7BEEA0,
                'conv': 'thiscall', 'nargs': 1, 'pop': 4, 'ret': 'ecx'})
    m.add_stub({'name': 'CSound::CSound', 'kind': 'code',
                'addr': addrs['sound_ours'] if side == 'ours' else 0x7A8BB0,
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'ret': 'ecx'})
    m.add_stub({'name': 'CProjectileAreaExplosion2::CProjectileAreaExplosion2',
                'kind': 'code',
                'addr': addrs['expl2_ours'] if side == 'ours' else 0x56FDC0,
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'ret': 'ecx'})
    m.add_stub({'name': 'CProjectileAreaExplosion3::CProjectileAreaExplosion3',
                'kind': 'code',
                'addr': addrs['expl3_ours'] if side == 'ours' else 0x56FE30,
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'ret': 'ecx'})
    m.add_stub({'name': 'IcewindCVisualEffect::IcewindCVisualEffect',
                'kind': 'code',
                'addr': addrs['vfx_ours'] if side == 'ours' else 0x586A40,
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'ret': 'ecx'})
    m.add_stub({'name': 'CVidCell::SequenceSet', 'kind': 'code',
                'addr': addrs['seqset_ours'] if side == 'ours' else 0x7AE290,
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CVidCell::FrameSet', 'kind': 'code',
                'addr': addrs['frameset_ours'] if side == 'ours' else 0x7ADFF0,
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 0}})
    m.add_stub({'name': 'operator new[]', 'kind': 'code',
                'addr': (addrs['newarray_ours'] if side == 'ours'
                         else 0x7FC95B),
                'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'rets': news})
    # ours' TString growth (if any arm ever allocates) goes through scalar
    # operator new; hide it and hand out deterministic bump blocks
    # (representation writes are dropped by the strings lane)
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new_ours'], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': 'bump_new',
                'inline_ok': True})
    if side == 'ours':
        # ours' zero-fills (grid/states) and struct/table copies go through
        # the CRT IAT; the exe runs its own CRT memset/memcpy as in-image
        # code.  Same seam as c42f750/c435040: iat stubs with the real
        # write actions, inline_ok so the call logs stay symmetric.
        m.add_stub({'name': 'memset', 'kind': 'iat',
                    'addr': addrs['mset_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'fill',
                    'inline_ok': True})
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['mcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    m.add_stub({'name': 'CGameObjectArray::Add', 'kind': 'code',
                'addr': addrs['add_' + side] if side == 'ours' else 0x59A0F0,
                'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'rets': [inp['add']]})
    m.add_stub({'name': 'CGameObject::AddToArea', 'kind': 'code',
                'addr': (addrs['addtoarea_ours'] if side == 'ours'
                         else 0x4C7BE0),
                'conv': 'thiscall', 'nargs': 4, 'pop': 16,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObject84F0DC::scalar deleting dtor',
                'kind': 'code',
                'addr': addrs['dtor_ours'] if side == 'ours' else 0x56CEE0,
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 0}})
    # both arc calls go through pVidMode vtable slot 0xC0 -> the pocket;
    # scripted in call order (arc1 then arc2)
    m.add_stub({'name': 'CVidMode::GetEllipseArcPixelList', 'kind': 'code',
                'addr': arc_pkt, 'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'rets': [inp['a1'], inp['a2']]})
    if side == 'ours':
        m.add_stub({'name': 'CChitin::GetCurrentVideoMode', 'kind': 'code',
                    'addr': addrs['gvm_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': pvid}})
    return m


def _w(**kw):
    base = dict(r=3, sp=2, wm=0, dur=30, x=100, y=60, a1=1, a2=1,
                add=0, null=0)
    base.update(kw)
    return base


SETS = {
    'ok':           _w(),
    'add-fail':     _w(add=1),
    'grid-null':    _w(null=1),
    'particles-null': _w(null=2),
    'states-null':  _w(null=3),
    'r1':           _w(r=1, a1=0, a2=0),
    'r17-fast':     _w(r=17, sp=1, a1=2, a2=3),
    'pos-neg':      _w(x=-500, y=-300),
    'wall-dur-max': _w(wm=3, dur=0xFFFF),
    'arc-big':      _w(a1=5, a2=7),
}
