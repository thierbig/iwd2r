"""0x56A730 IcewindCGameEffectProjectile::ApplyEffect(this, CGameSprite*)
-- opcode 430's arrival, __thiscall ret 4.  Evidence
docs/evidence/56A730.md; read from the vanilla disassembly
(0x56A730-0x56A90x).

Shape: GetShare(m_sourceID [+0x10C]) through g_pBaldurChitin ->
m_pObjectGame -> m_cObjectArray (0x599A50); anything but SUCCESS sets
m_done (+0x110) and returns TRUE without a release.  Otherwise
CProjectile::DecodeProjectile(m_dwFlags + 1 [+0x1C], sprite, 0)
(0x51EAF0), then the spell in m_res (+0x2C, the resref handed over by
CResRef's conversion at 0x78AA20) at level 1 through
IcewindMisc::GetSpellResrefEffects (0x586220) -- returned BY VALUE -- and
each effect is given this effect's m_res as source resref (+0x90,
CResRef::operator= 0x78AC30), m_target (+0x84/+0x88) and m_casterLevel
(+0xC4), and goes into the projectile with the direct
CProjectile::AddEffect 0x51EA90.  Then Fire [projvt+0x6C] (sprite area,
source id, sprite id, sprite pos, 0, 0), ReleaseShare 0x599E70, m_done =
TRUE, TRUE.

Ours (src/IcewindCGameEffects.cpp:5079) is the same arm for arm through
the CGameObject accessors GetArea()/GetId()/GetPos() (each side reads its
own pack(2)/PDB offsets).  CGameEffect is byte-identical on both sides
(0x48C310 measured: m_res +0x2C, m_target +0x84, m_sourceRes +0x90,
m_casterLevel +0xC4, m_sourceID +0x10C, m_done +0x110).

The by-value list is the reason this row resisted: the caller walks the
list the callee copy-constructed into its own frame and its end() test is
`_Myhead->_Next == _Myhead`, so only a self-referential head works (see
machine.py's `list_init` action, which builds the sentinel plus one node
per planted effect value at each side's list layout: VC6 _Myhead +4 /
count +8, ours _Myhead +0 / _Mysize +4).

Fixture: the object array reached through the c55deb0/c572960 chitin seam
(the chitin pointer parked just inside the game block so the only
dereference lands in it; GetShare/ReleaseShare mask their receiver, which
is each side's own array); a planted source block carrying m_id at each
side's CGameObject offset; a sprite block with a synthetic vtable (+0x1C
GetPos -> a planted CPoint, +0x78 AddEffect); a planted projectile block
with a synthetic vtable (+0x6C Fire) handed back by the DecodeProjectile
stub; and one planted 0x190 block per effect value the list stub links in.
Compared surface: the share/release calls, the decode argument
(m_dwFlags + 1), the GetSpellResrefEffects resref (compared by content:
both sides hand over their own m_res bytes), every per-effect field store
and AddEffect argument, the Fire argument list, and m_done.

MEASURED (oracle emu, 2026-12-13, fresh x86 RelWithDebInfo link of
3773a3dde86c): all 5 sets EQUAL -- set1-miss plain EQUAL, the rest EQUAL(state)
(the per-effect field stores replay in a different order than the exe's
inline stores; values, calls and the return agree).
"""

import struct

EF = {'m_res': 0x2C, 'm_target': 0x84, 'm_sourceRes': 0x90,
      'm_casterLevel': 0xC4, 'm_sourceID': 0x10C, 'm_done': 0x110,
      'm_dwFlags': 0x1C}

CASE = {
    'name': 'IcewindCGameEffectProjectile::ApplyEffect',
    'short': 'IcewindCGameEffectProjectile::ApplyEffect',
    'exe': 0x56A730,
    'ours': ('map', '?ApplyEffect@IcewindCGameEffectProjectile@@'
             'UAEHPAVCGameSprite@@@Z'),
    'convention': 'thiscall',
    'this_class': None,          # identical layout both sides (0x48C310)
    'this_size': 0x190,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'gs_orig': 0x599A50,
        'gs_ours': ('map', '?GetShare@CGameObjectArray@@'
                    'QAEEHEPAPAVCGameObject@@I@Z'),
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'dp_orig': 0x51EAF0,
        'dp_ours': ('map', '?DecodeProjectile@CProjectile@@SAPAV1@'
                    'GPAVCGameAIBase@@E@Z'),
        'ae_orig': 0x51EA90,
        'ae_ours': ('map', '?AddEffect@CProjectile@@QAEXPAVCGameEffect@@@Z'),
        'gsr_orig': 0x586220,
        'gsr_ours': ('map', '?GetSpellResrefEffects@IcewindMisc@@SA?AV?$list'
                     '@PAVCGameEffect@@V?$allocator@PAVCGameEffect@@@std@@@std@@'
                     'PAVCGameObject@@PBEH@Z'),
        'od_orig': 0x7FC984,
        'od_ours': ('map', '??3@YAXPAXI@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    POSV = STUB_PAGE + 0x700
    AEV = STUB_PAGE + 0x720
    FIREV = STUB_PAGE + 0x740

    this = blk_alloc(0x190)
    spr = blk_alloc(0x200)
    sprvt = blk_alloc(0x100)
    posblk = blk_alloc(0x10)
    src = blk_alloc(0x100)
    proj = blk_alloc(0x700)
    projvt = blk_alloc(0x100)
    effs = [blk_alloc(0x190) for _ in range(inp['nEffects'])]
    game = blk_alloc(0x3740)
    area = blk_alloc(0x10)

    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        gap = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        arr = layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
        go = layout.our_offsets(pdb, 'CGameObject')
        area_rel, id_rel = go['m_pArea'][0], go['m_id'][0]
    else:
        gap, arr = 0x1C54, 0x372C
        area_rel, id_rel = 0x12, 0x5C
    # chitin pointer parked so that [chitin + m_pObjectGame] is game+8
    chitin = game + 8 - gap

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x190,
                [('sprite', spr, 0, 'ref')])

    m.set_this(EF['m_dwFlags'], pack('<I', inp['flags']))
    m.set_this(EF['m_sourceID'], pack('<i', inp['sourceID']))
    m.set_this(EF['m_done'], pack('<I', inp['done']))
    m.set_this(EF['m_target'], pack('<ii', inp['tx'], inp['ty']))
    m.set_this(EF['m_casterLevel'], pack('<I', inp['casterLevel']))
    m.set_this(EF['m_res'], inp['resref'].ljust(8, b'\0')[:8])

    m.uc.mem_write(spr, pack('<I', sprvt))
    m.uc.mem_write(sprvt + 0x1C, pack('<I', POSV))
    m.uc.mem_write(sprvt + 0x78, pack('<I', AEV))
    m.uc.mem_write(spr + area_rel, pack('<I', area))
    m.uc.mem_write(spr + id_rel, pack('<i', inp['spriteId']))
    m.uc.mem_write(posblk, pack('<ii', inp['x'], inp['y']))
    m.uc.mem_write(src + id_rel, pack('<i', inp['sourceId']))

    m.uc.mem_write(proj, pack('<I', projvt))
    m.uc.mem_write(projvt + 0x6C, pack('<I', FIREV))

    m.uc.mem_write(game + 8, pack('<I', game))
    m.uc.mem_write(game + arr, pack('<I', game))
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))

    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['gs_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16, 'arg_masks': [0, None, 0xFF, None, None]}
    if inp.get('share') == 'miss':
        gs['default'] = {'ret': 2}       # non-SUCCESS: done, no release
    else:
        gs['default'] = {'writes': [(2, [src])], 'ret': 0}
    m.add_stub(gs)

    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'arg_masks': [0, None, None, None],
                'default': {'ret': 0}})

    m.add_stub({'name': 'CProjectile::DecodeProjectile', 'kind': 'code',
                'addr': addrs['dp_' + side], 'conv': 'cdecl',
                'nargs': 3, 'pop': 0, 'arg_masks': [0xFFFF, 0, 0xFF],
                'default': {'ret': proj}})

    m.add_stub({'name': 'CProjectile::AddEffect', 'kind': 'code',
                'addr': addrs['ae_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': 0}})

    m.add_stub({'name': 'IcewindMisc::GetSpellResrefEffects', 'kind': 'code',
                'addr': addrs['gsr_' + side], 'conv': 'cdecl', 'nargs': 4,
                'pop': 0, 'action': 'list_init',
                'head_off': 4 if side == 'orig' else 0,
                'size_off': 8 if side == 'orig' else 4,
                'values': effs,
                'arg_cstr': [None, None, True, None],
                'arg_masks': [None, None, None, 0xFF]})

    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['od_' + side], 'conv': 'cdecl', 'nargs': 1,
                'pop': 0, 'default': {'ret': 0}})

    m.add_stub({'name': 'CGameObject::GetPos', 'kind': 'code',
                'addr': POSV, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': posblk}})

    m.add_stub({'name': 'CGameAIBase::AddEffect', 'kind': 'code',
                'addr': AEV, 'conv': 'thiscall', 'nargs': 4, 'pop': 16,
                'arg_masks': [0, None, 0xFF, None, None],
                'default': {'ret': 0}})

    m.add_stub({'name': 'CProjectile::Fire', 'kind': 'code',
                'addr': FIREV, 'conv': 'thiscall', 'nargs': 7, 'pop': 28,
                'arg_masks': [0, None, None, None, None, None, None, None],
                'default': {'ret': 0}})
    return m


SETS = {
    # the share misses: done, TRUE, nothing else happens
    'set1-miss':   dict(share='miss', flags=0x00, sourceID=0x11,
                        casterLevel=5, resref=b'PROJ', done=0,
                        spriteId=0x77, sourceId=0x21, tx=1, ty=2,
                        x=10, y=20, nEffects=0),
    # success with no effects: decode, empty list, fire, release
    'set2-empty':  dict(share='ok', flags=0x00, sourceID=0x11,
                        casterLevel=5, resref=b'PROJ', done=0,
                        spriteId=0x77, sourceId=0x21, tx=1, ty=2,
                        x=10, y=20, nEffects=0),
    # two effects: the live loop
    'set3-two':    dict(share='ok', flags=0x01, sourceID=0x32,
                        casterLevel=9, resref=b'FIREBALL', done=0,
                        spriteId=0x78, sourceId=0x22, tx=-7, ty=300,
                        x=-1, y=0x1234, nEffects=2),
    # a high flag word: the decoder sees m_dwFlags + 1
    'set4-flags':  dict(share='ok', flags=0x10FF, sourceID=-1,
                        casterLevel=0xAB, resref=b'ABCDEFGH', done=1,
                        spriteId=-1, sourceId=-1, tx=0, ty=0,
                        x=32767, y=-32768, nEffects=1),
    # an empty resref and a zero caster level
    'set5-zero':   dict(share='ok', flags=0x7FFFFFFF, sourceID=0,
                        casterLevel=0, resref=b'', done=0,
                        spriteId=0, sourceId=0, tx=0, ty=0,
                        x=0, y=0, nEffects=1),
}
