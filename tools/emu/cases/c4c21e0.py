"""0x4C21E0 CPersistantEffect84C4C4::ApplyEffect(this, CGameSprite*,
int index) -- opcode 434's tick, __thiscall ret 8.  Evidence
docs/evidence/4C21E0.md; read from the vanilla disassembly
(0x4C21E0-0x4C243x).

Shape: GetShare(m_sourceID [+0x10]) through g_pBaldurChitin ->
m_pObjectGame -> m_cObjectArray (0x599A50); anything but SUCCESS returns
without a release.  Then, with index < 100, the body repeats index times:
the field_34 spell's effects at level 1 (IcewindMisc::
GetSpellResrefEffects 0x586220, returned BY VALUE; the resref is
field_34's char pointer, the image's empty literal 0x8485BC when the
string is empty), and each effect gets CResRef(field_29 [+0x29]) as its
source resref (+0x90, CResRef ctor 0x78A990 + operator= 0x78AC30), the
sprite's position as its target (+0x84/+0x88, GetPos vcall [+0x1C]) and
goes to the sprite with AddEffect [+0x78] (TIMED = byte [0x8485E8], FALSE,
TRUE).  With index >= 100 the same block runs once, guarded by
field_44.length() != 0.  ReleaseShare 0x599E70 and return.

Ours (src/CGameEffect.cpp:19173) is the same code: index < 100 loops, the
>= 100 arm is guarded by field_44.length(), the effect fields and the
AddEffect arguments are identical, CGameEffect is byte-identical on both
sides (0x48C310 measured).

Divergent member SHAPES, which this case plants per side: the exe's
field_34/field_44 are VC6 TStrings (16 bytes: head, m_pData at +4,
m_nLen at +8, m_nRes at +0xC), so field_34's chars pointer sits at +0x38
and field_44's length/pointer at +0x4C/+0x48; ours are transparent
std::strings at +0x34/+0x4C (MSVC2022 x86: buffer/pointer +0, _Mysize
+16, _Myres +20), so field_34's short string is stored inline and
field_44's length is _Mysize at +0x5C.  Both sides therefore hand the
same TEXT to GetSpellResrefEffects (compared by content, `arg_cstr`) --
the pointer token can never match across the two shapes.

The by-value list is why this row resisted: the caller walks the list the
callee copy-constructed into its own frame, end() being
`_Myhead->_Next == _Myhead`, so only a self-referential head works (see
machine.py's `list_init` action; the exe's VC6 list keeps _Myhead at +4
and the count at +8, ours _Myhead at +0 and _Mysize at +4).  The exe tears
it down through list::erase(first, last) 0x55BB40 (which itself calls
operator delete per node) and then deletes the sentinel; ours does the same
inline.  The scaffolding nodes live in the stack lane, so the two
implementations' teardown shapes stay out of the comparison while the
delete argument stream and everything the port does stay in it.

Fixture: the chitin seam of c572960/c55deb0 (the chitin pointer parked
just inside the game block; GetShare/ReleaseShare mask their receiver,
each side's own array address), a sprite block with a synthetic vtable
(+0x1C GetPos -> a planted CPoint, +0x78 AddEffect), and one planted
0x190 block per effect value the list stub links in.

Later sets, from the arm-for-arm re-read (2026-12-29): set6-index0 pins
the loop counter's `<= 0` short-circuit (exe `cmp eax,ebp / jle` at
0x4C2313/0x4C2315, ours `n > 0`) with a non-empty field_44 so an
`index <= 100` misjudge in ours would show as a record difference;
set7-res34empty runs a tick whose field_34 is the empty TEXT -- exe
m_pData non-NULL with m_nLen 0 (the 0x8485BC literal hop at 0x4C232A/je
not taken), ours a size-0 short string -- so "" reaches
GetSpellResrefEffects by content on both sides.

Honest gaps, unreachable on both sides from representable states: the
exe's NULL-m_pData fallbacks (arm A 0x4C2259, arm B 0x4C232A taken) need
m_nLen != 0 with m_pData == NULL, an inconsistent VC6 TString ours'
std::string cannot encode honestly; ours' own `c_str() != NULL`
ternary-false arms are equally dead (std::string::c_str is never NULL).
Both fallbacks hand "" either way, so no behavior hides behind them.

MEASURED (oracle emu, 2026-12-13, fresh x86 RelWithDebInfo link of
3773a3dde86c): all 5 sets EQUAL -- set1-miss and set5-index100-empty plain EQUAL,
the rest EQUAL(state) (store order again; values and calls agree).
"""

import struct

EF = {'m_target': 0x84, 'm_sourceRes': 0x90}

CASE = {
    'name': 'CPersistantEffect84C4C4::ApplyEffect',
    'short': 'CPersistantEffect84C4C4::ApplyEffect',
    'exe': 0x4C21E0,
    'ours': ('map', '?ApplyEffect@CPersistantEffect84C4C4@@UAEXPAVCGameSprite@@H@Z'),
    'convention': 'thiscall',
    'this_class': None,          # CGameEffect-identical tail, offset literals
    'this_size': 0x190,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'gs_orig': 0x599A50,
        'gs_ours': ('map', '?GetShare@CGameObjectArray@@'
                    'QAEEHEPAPAVCGameObject@@I@Z'),
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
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

    this = blk_alloc(0x190)
    spr = blk_alloc(0x200)
    sprvt = blk_alloc(0x100)
    posblk = blk_alloc(0x10)
    src = blk_alloc(0x100)
    strblk = blk_alloc(0x100)    # the exe's TString characters live here
    game = blk_alloc(0x3740)
    area = blk_alloc(0x10)
    effs = [blk_alloc(0x190) for _ in range(inp['nEffects'])]

    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        gap = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        arr = layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
        go = layout.our_offsets(pdb, 'CGameObject')
        area_rel, id_rel = go['m_pArea'][0], go['m_id'][0]
        off = layout.our_offsets(pdb, 'CPersistantEffect84C4C4')
        f34, f44 = off['field_34'][0], off['field_44'][0]
    else:
        gap, arr = 0x1C54, 0x372C
        area_rel, id_rel = 0x12, 0x5C
        f34, f44 = 0x34, 0x44           # VC6 TStrings
    chitin = game + 8 - gap

    idxblk = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x190,
                [('sprite', spr, 0, 'ref'), ('index', idxblk, 4, 'val')])
    m.uc.mem_write(idxblk, pack('<i', inp['index']))

    m.set_this(0x10, pack('<i', inp['sourceID']))
    m.set_this(EF['m_target'], pack('<ii', inp['tx'], inp['ty']))
    m.set_this(0x29, inp['field29'].ljust(10, b'\0')[:10])

    s34 = strblk
    s44 = strblk + 0x20
    m.uc.mem_write(s34, inp['res34'])
    m.uc.mem_write(s44, inp['res44'])
    if side == 'ours':
        # std::string, short-string form: chars inline, _Mysize, _Myres
        m.set_this(f34, inp['res34'].ljust(16, b'\0')[:16])
        m.set_this(f34 + 16, pack('<II', len(inp['res34']) if inp['res34'] else 0, 15))
        m.set_this(f44, inp['res44'].ljust(16, b'\0')[:16])
        m.set_this(f44 + 16, pack('<II', len(inp['res44']) if inp['res44'] else 0, 15))
    else:
        # VC6 TString: head, m_pData, m_nLen, m_nRes
        m.set_this(f34, pack('<IIII', 0, s34, len(inp['res34']), 31))
        m.set_this(f44, pack('<IIII', 0, s44, len(inp['res44']), 31))

    m.uc.mem_write(spr, pack('<I', sprvt))
    m.uc.mem_write(sprvt + 0x1C, pack('<I', POSV))
    m.uc.mem_write(sprvt + 0x78, pack('<I', AEV))
    m.uc.mem_write(spr + area_rel, pack('<I', area))
    m.uc.mem_write(spr + id_rel, pack('<i', inp['spriteId']))
    m.uc.mem_write(posblk, pack('<ii', inp['x'], inp['y']))
    m.uc.mem_write(src + id_rel, pack('<i', inp['sourceId']))

    m.uc.mem_write(game + 8, pack('<I', game))
    m.uc.mem_write(game + arr, pack('<I', game))
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))

    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['gs_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16, 'arg_masks': [0, None, 0xFF, None, None]}
    if inp.get('share') == 'miss':
        gs['default'] = {'ret': 2}
    else:
        gs['default'] = {'writes': [(2, [src])], 'ret': 0}
    m.add_stub(gs)

    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'arg_masks': [0, None, None, None],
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
    return m


SETS = {
    # the share misses: return without a release
    'set1-miss':   dict(share='miss', sourceID=0x11, index=2,
                        res34=b'PROJ', res44=b'', field29=b'ABC',
                        spriteId=0x77, sourceId=0x21, tx=1, ty=2,
                        x=10, y=20, nEffects=0),
    # one tick with one effect: the live loop
    'set2-loop1':  dict(share='ok', sourceID=0x12, index=1,
                        res34=b'FIREBALL', res44=b'', field29=b'XY',
                        spriteId=0x78, sourceId=0x22, tx=-7, ty=300,
                        x=-1, y=0x1234, nEffects=1),
    # three ticks: three GetSpellResrefEffects calls in a row
    'set3-loop3':  dict(share='ok', sourceID=0x13, index=3,
                        res34=b'SPELL', res44=b'', field29=b'',
                        spriteId=0x79, sourceId=0x23, tx=0, ty=0,
                        x=7, y=-7, nEffects=2),
    # index 100 with a non-empty field_44: the second arm, once
    'set4-index100': dict(share='ok', sourceID=0x14, index=100,
                          res34=b'', res44=b'LATEEFFECT', field29=b'AB',
                          spriteId=0x7A, sourceId=0x24, tx=5, ty=6,
                          x=32767, y=-32768, nEffects=1),
    # index 100 with an empty field_44: no list at all, just the release
    'set5-index100-empty': dict(share='ok', sourceID=0x15, index=100,
                                res34=b'', res44=b'', field29=b'Z',
                                spriteId=0, sourceId=0, tx=0, ty=0,
                                x=0, y=0, nEffects=0),
    # index 0: the loop counter short-circuits (exe `cmp eax,ebp / jle`,
    # ours `n > 0`) -- no tick at all, straight to the release.  res44 is
    # non-empty on purpose: an `index <= 100` bug in ours would take the
    # >= 100 arm here and call GetSpellResrefEffects with field_44, which
    # the record stream would show.
    'set6-index0':  dict(share='ok', sourceID=0x16, index=0,
                         res34=b'', res44=b'LATE', field29=b'Q',
                         spriteId=0x7B, sourceId=0x25, tx=1, ty=-1,
                         x=-32768, y=32767, nEffects=0),
    # a tick whose field_34 is the empty TEXT: exe hands the planted
    # non-NULL pointer to zero-length bytes (no 0x8485BC literal hop),
    # ours hands c_str() of a size-0 short string -- arg_cstr compares
    # "" against "".  One effect through the full real CResRef copy of an
    # 8-char field_29 (max resref width).
    'set7-res34empty': dict(share='ok', sourceID=0x17, index=1,
                            res34=b'', res44=b'', field29=b'ABCDEFGH',
                            spriteId=0x7C, sourceId=0x26, tx=9, ty=-9,
                            x=100, y=-100, nEffects=1),
}
