"""0x5A69B0 ComputeCreatureFileV21ToV22Delta -- differential emu case.

V2.1 -> V2.2 CRE delta computer (src/CInfGame.cpp, called only from
CGameSprite::Unmarshal's "CRE V2.1" arm).  cdecl free function, one
pointer argument, returns LONG: the byte count the V2.2 spell layout
ADDS (0x258 when all known-spell pools are empty).  It walks the CRE's
known-spell area twice, re-homing every spell into the game's live
spell lists:

- loop 1 (V2.1 flat pool: offset u32 @0x3BA, count u32 @0x3BE, 12-byte
  entries {resref[8], level u16 @+8, type u16 @+0xA}): +0x1C/entry.
  Type 2 entries cascade over pGame->m_songs / m_shapeshifts /
  m_innateSpells (exe walks the lists inline; ours goes through
  CSpellResRefList::Find), hit -> <list>.Add(nID, 1, 1, 0).  Any other
  type cascades over pGame->m_spells, hit ->
  spells.Get(nClassIndex)->Add(nID, nLevel, 1, 1, 0) -- the exe asserts
  the class index in-line at 0x5A6E17, ours asserts in-tree inside
  Get().  A spell the game does not know builds only an "OBSOLETE SPELL
  FILE" CString (one ctor + one dtor per miss; exe arm 1 jmps to the
  shared dtor at 0x5A6EA3, verified in-image).
- loop 2 (V2.1 known headers: count u32 @0x3C2, offset u32 @0x3C6,
  16-byte headers {level u16 @0, type u16 @+6, start u32 @+8, count
  u32 @+0xC}; pool @0x3CA, 12-byte entries {resref[8], flags u8 @+8}):
  +0x10 + count*0xC per header.  Entry j reads pool[start + j] with
  nFlags = flags & 1.  Type 2 cascades as above but is then gated by
  the local target list -> Add(nID, 1, nFlags, 0); other types cascade
  over m_spells and gate on BOTH the class and the domain grouped list
  (the domain lookup runs unconditionally; domainSpells can never hit
  here, ported as written) -> Add(nID, nLevel, 1, nFlags, 0) per hit.
- after both loops a sizing walk (7x9 grouped + 9 domain + 3 singles,
  each size*12+8) computes the blank 0x258.

Modeling notes:

- pGame: exe reads g_pBaldurChitin (0x8CF6DC) then +0x1C54 inline; ours
  calls CBaldurChitin::GetObjectGame twice through a thunk.  That stub
  (inline_ok, ours-only) hands back ONE SHARED game block, allocated in
  the identical block sequence on both sides, so every compared record
  carrying pGame normalizes to the same blk+0x... .  Ours' un-planted
  chitin global is never read (the stub intercepts before [ecx+off]).
- exe game-list layout: {begin, count} dword pairs at m_spells +0x4BF8/
  0x4BFC, m_innateSpells +0x4C00/0x4C04, m_songs +0x4C08/0x4C0C,
  m_shapeshifts +0x4C10/0x4C14 (confirmed in-image: count at X+4, begin
  at X).  Ours keeps the same pairs +0x504 away but never reads them:
  every Find on those lists is an ours-only inline_ok stub whose rets
  script the exe's answer (hit list + walk index per cascade position).
  The exe-side answer is produced by planting real {begin,count} pairs
  over one shared 8-byte ELM entry, so the exe runs its REAL in-line
  cascade walk.
- The exe's unified Find (0x725E70, 2 stack args) serves the cascade
  gate AND the loop-2 class/domain gates; ours has two overloads (2-arg
  CGameSpriteSpellList::Find, 3-arg CGameSpriteGroupedSpellList::Find),
  so Find arg lists can never match -> all Finds inline_ok on both
  sides.  The COMPARED Add/AddGrp records carry every gate outcome.
- The exe cascade writes nID = walk index; ours receives nID through
  the stub's rets_writes (stack slot 1 = the UINT& out-param <- 0).
  nID's VALUE is not observable in the records (Add takes const
  unsigned&, recorded as a STACK* address); the by-value arguments
  (nLevel, nFlags) pin everything the records can see.  The write is
  still performed so ours' downstream reads see the exe's value.
- CGameSpriteSpellList::Add / CGameSpriteGroupedSpellList::Add are
  stubbed and COMPARED (arg lists pin arm, level, flags).
- Obsolete-spell arms: one CString per miss; the Format calls are
  inline_ok (exe 0x7FAEE8 vs ours CString::FormatPrintf differ in
  stack pop), the Ctor/Dtor records are compared and carry the arm.
- CUtil::UtilAssert is a noreturn stub pair (exe 0x780C00 / ours
  0x814ED0, all four args masked): the null entry ends both sides at
  the 0x5A69EC assert, the bad-version entry at the version assert
  (exe 0x5A6A28), and an unexpected assert anywhere else terminates
  both sides identically instead of diverging into unverified paths.
  The release-only "assert returns, then ret 0" tail is NOT compared:
  in-image the release UtilAssert returns and the version arm continues
  xor eax/jmp 0x5A7716 -> ret 0, but ours' build treats UtilAssert as
  terminal (its version-assert block falls straight into the null
  block at 0x638A3F -- no post-assert return code exists), so that
  tail cannot be driven on ours; ours' source-level `return 0` is
  dead code in the compiled flow.  Level >= 9 asserts stay noreturn
  (exe asserts in-line at 0x5A6B9C;
  the loop-2 equivalents sit inside GetSpellsAtLevel, which would run
  REAL under emu) -- the level edge is pinned loop-1 only.
- The eh array ctor/dtor helpers (exe 0x7E79D2/0x7E78DE, ours' ??_L/
  ??_M) are inline_ok stubs, so the local spell-list arrays stay
  zeroed and the sizing walk computes the blank 0x258 on both sides;
  Add is stubbed so hits cannot inflate it.  CResRef ctors, the list
  ctors, Get()/GetSpellsAtLevel() and the EDel(NULL) releases run REAL
  against zeroed state.
- The class byte at raw 0x387 is normalized in pOld (0/0xFF -> 5) and
  written back by both sides: covered by the arg-block snapshot.
- Type-2 gate byte: exe compares against the in-image byte at 0x85BB63
  (= 2); ours compares the literal 2.
- final_state compares only this / arg blocks / heap; the exe-only
  plants (g_pBaldurChitin, chitin+0x1C54, the game-list pairs) live in
  the BLK region and are excluded from the comparison.
- Dropped on purpose: a loop-2 level-9 set (assert would run the REAL
  GetSpellsAtLevel -- see above); a fully-sized set (Adds are stubbed,
  so every set's return already pins the blank 0x258); caster indices
  >= 7 (the caster switch reaches GSI only for the seven in-image
  classes, and the scripted GSI covers all seven indices).
"""

import struct

CASE = {
    'name': 'ComputeCreatureFileV21ToV22Delta',
    'short': 'CCFV2122',
    'exe': 0x5A69B0,
    'ours': 'ComputeCreatureFileV21ToV22Delta',
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 8,
    'members': (),
    'field_mapped': False,
    'extra': {
        'assert_orig': 0x780C00,
        'assert_ours': ('map', 'CUtil::UtilAssert'),
        'add_orig': 0x725950,
        'add_ours': ('map', 'CGameSpriteSpellList::Add'),
        'addgrp_orig': 0x725F20,
        'addgrp_ours': ('map', 'CGameSpriteGroupedSpellList::Add'),
        'strctor_orig': 0x7FCC88,
        'strctor_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'strdtor_orig': 0x7FCC1A,
        'strdtor_ours': ('map', 'CString::~CString'),
        'gsi_orig': 0x5CA5D0,
        'gsi_ours': ('map', 'CInfGame::GetSpellcasterIndex'),
        'format_orig': 0x7FAEE8,
        'format_ours': ('map', 'CString::FormatPrintf'),
        'lfind_orig': 0x725E70,
        'lfind_ours': ('map', 'CGameSpriteSpellList::Find'),
        'gfind_ours': ('map', 'CGameSpriteGroupedSpellList::Find'),
        'ofind_ours': ('map', 'CSpellResRefList::Find'),
        'ogame_ours': ('map', 'CBaldurChitin::GetObjectGame'),
        'oehctor_ours': ('map', '??_L@YGXPAXIIP6EX0@Z1@Z'),
        'oehdtor_ours': ('map', '??_M@YGXPAXIIP6EX0@Z@Z'),
        'ector_orig': 0x7E79D2,
        'edtor_orig': 0x7E78DE,
    },
    'returns': 'u32',
}

RR = b'SP000000'                 # the one resref every entry carries
CHITIN_SLOT = 0x8CF6DC           # exe g_pBaldurChitin (stable in-image)
GAME_LISTS = (('m_spells', 0x4BF8), ('innate', 0x4C00),
              ('songs', 0x4C08), ('shapes', 0x4C10))

# ours' CSpellResRefList::Find answers per cascade position: hit at the
# list the entry targets; each hit also writes nID = 0 (the exe's walk
# index) through the UINT& out-param (stack slot 1 of the 2-arg Find).
_PATS = {
    'songs': ([1], [[(1, [0])]]),
    'shapes': ([0, 1], [[], [(1, [0])]]),
    'innate': ([0, 0, 1], [[], [], [(1, [0])]]),
    'none': ([0, 0, 0], [[], [], []]),
    'm_spells': ([1], [[(1, [0])]]),
}


def _pad(seq, fill):
    return list(seq) + [fill] * (8 - len(seq))


def _s(**kw):
    kw.setdefault('ver', b'CRE V2.1')
    kw.setdefault('cls', 0)
    kw.setdefault('gsi', 0)
    kw.setdefault('flat', [])          # [(level, type, target)]
    kw.setdefault('hdrs', [])          # [(level, type, start, count, target)]
    kw.setdefault('pool', [])          # [(flags,)] aligned with hdrs
    kw.setdefault('xgate', [])         # exe unified-Find gate rets, in order
    kw.setdefault('olgate', [])        # ours singles-list gate rets
    kw.setdefault('oggate', [])        # ours grouped class+domain gate rets
    return kw


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    # -- the CRE body (identical bytes both sides) ---------------------
    flat, hdrs, pool = inp['flat'], inp['hdrs'], inp['pool']
    poff = 0x3EE
    hoff = poff + len(flat) * 12
    soff = hoff + len(hdrs) * 16
    psize = max(0x480, soff + len(pool) * 12 + 0x20)
    buf = bytearray(psize)
    buf[0:8] = inp['ver']
    buf[0x387] = inp['cls']
    struct.pack_into('<IIIII', buf, 0x3BA, poff, len(flat), hoff,
                     len(hdrs), soff)
    for i, (lvl, typ, _tgt) in enumerate(flat):
        o = poff + i * 12
        buf[o:o + 8] = RR
        struct.pack_into('<HH', buf, o + 8, lvl, typ)
    for i, (lvl, typ, start, cnt, _tgt) in enumerate(hdrs):
        o = hoff + i * 16
        struct.pack_into('<HHHII', buf, o, lvl, 0, 0, start, cnt)
    for j, (flags,) in enumerate(pool):
        buf[soff + j * 12 + 8] = flags

    # -- shared blocks, identical order both sides ---------------------
    anchor = blk_alloc(8)
    bold = blk_alloc(psize)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x4C18)
    elm = blk_alloc(8)
    m = Machine(side, pe, addrs[side], 'cdecl', anchor, 8,
                [('pOldCreature', bold, psize,
                  'val' if inp.get('null') else 'ref')])
    if inp.get('null'):
        m.set_arg('pOldCreature', 0, struct.pack('<I', 0))
    else:
        m.set_arg('pOldCreature', 0, bytes(buf))
    m.uc.mem_write(elm, RR)
    if side == 'orig':
        # exe-only plants: chitin global, pGame, and the {begin, count}
        # list pairs the in-line cascade walks.  Ours answers the same
        # walks through the scripted Find stubs.
        m.uc.mem_write(CHITIN_SLOT, struct.pack('<I', chitin))
        m.uc.mem_write(chitin + 0x1C54, struct.pack('<I', game))
        marks = {t for *_r, t in hdrs} | {t for _l, _t, t in flat}
        marks.discard('none')
        for name, off in GAME_LISTS:
            m.uc.mem_write(game + off, struct.pack(
                '<II', *((elm, 1) if name in marks else (0, 0))))

    # ours' cascade answers: loop-1 flat entries then loop-2 pool entries
    orets, owrites = [], []
    for _l, _t, tgt in flat:
        r, w = _PATS[tgt]
        orets += r
        owrites += w
    for (_l, _t, _st, _c, tgt), _f in zip(hdrs, pool):
        r, w = _PATS[tgt]
        orets += r
        owrites += w

    stubs = [
        {'name': 'CUtil::UtilAssert', 'kind': 'code',
         'addr': addrs['assert_' + side], 'conv': 'cdecl', 'nargs': 4,
         'pop': 0, 'arg_masks': [0, 0, 0, 0],
         'noreturn': not inp.get('assert_ret')},
        {'name': 'CGameSpriteSpellList::Add', 'kind': 'code',
         'addr': addrs['add_' + side], 'conv': 'thiscall', 'nargs': 4,
         'pop': 16},
        {'name': 'CGameSpriteGroupedSpellList::Add', 'kind': 'code',
         'addr': addrs['addgrp_' + side], 'conv': 'thiscall', 'nargs': 5,
         'pop': 20},
        {'name': 'CString::CString', 'kind': 'code',
         'addr': addrs['strctor_' + side], 'conv': 'thiscall', 'nargs': 1,
         'pop': 4, 'arg_masks': [None, 0]},
        {'name': 'CString::~CString', 'kind': 'code',
         'addr': addrs['strdtor_' + side], 'conv': 'thiscall', 'nargs': 0,
         'pop': 0},
        {'name': 'CInfGame::GetSpellcasterIndex', 'kind': 'code',
         'addr': addrs['gsi_' + side], 'conv': 'thiscall', 'nargs': 1,
         'pop': 4, 'rets': [inp.get('gsi', 0)] * 8},
        {'name': 'CString::Format', 'kind': 'code',
         'addr': addrs['format_' + side], 'conv': 'thiscall', 'nargs': 2,
         'pop': 0, 'inline_ok': True},
        {'name': 'CGameSpriteSpellList::Find', 'kind': 'code',
         'addr': addrs['lfind_' + side], 'conv': 'thiscall', 'nargs': 2,
         'pop': 8, 'inline_ok': True,
         'rets': _pad(inp.get('xgate', []) if side == 'orig'
                      else inp.get('olgate', []), 0)},
    ]
    if side == 'ours':
        stubs += [
            {'name': 'CGameSpriteGroupedSpellList::Find', 'kind': 'code',
             'addr': addrs['gfind_ours'], 'conv': 'thiscall', 'nargs': 3,
             'pop': 12, 'inline_ok': True,
             'rets': _pad(inp.get('oggate', []), 0)},
            {'name': 'CSpellResRefList::Find', 'kind': 'code',
             'addr': addrs['ofind_ours'], 'conv': 'thiscall', 'nargs': 2,
             'pop': 8, 'inline_ok': True,
             'rets': _pad(orets, 0), 'rets_writes': _pad(owrites, [])},
            {'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
             'addr': addrs['ogame_ours'], 'conv': 'thiscall', 'nargs': 0,
             'pop': 0, 'rets': [game] * 8, 'inline_ok': True},
            {'name': 'ehvec_ctor', 'kind': 'code',
             'addr': addrs['oehctor_ours'], 'conv': 'cdecl', 'nargs': 5,
             'pop': 20, 'inline_ok': True},
            {'name': 'ehvec_dtor', 'kind': 'code',
             'addr': addrs['oehdtor_ours'], 'conv': 'cdecl', 'nargs': 4,
             'pop': 16, 'inline_ok': True},
        ]
    else:
        stubs += [
            {'name': 'ehvec_ctor', 'kind': 'code',
             'addr': addrs['ector_orig'], 'conv': 'cdecl', 'nargs': 5,
             'pop': 20, 'inline_ok': True},
            {'name': 'ehvec_dtor', 'kind': 'code',
             'addr': addrs['edtor_orig'], 'conv': 'cdecl', 'nargs': 4,
             'pop': 16, 'inline_ok': True},
        ]
    for spec in stubs:
        m.add_stub(spec)
    return m


SETS = {
    # entry edges
    'null': _s(null=True, ver=b'JUNKJUNK'),        # assert pOld != NULL
    'badver': _s(ver=b'JUNKJUNK'),                # assert the version
    # blank files (both loops see zero counts)
    'v21-blank': _s(),                              # class 0 -> 5
    'v20-blank': _s(ver=b'CRE V2.0'),
    'cls-ff-blank': _s(cls=0xFF),
    'cls5-blank': _s(cls=5),
    # caster switch: GSI stubbed to the value the exe decodes (class-2)
    'caster-2': _s(cls=2, gsi=0),
    'caster-3': _s(cls=3, gsi=1),
    'caster-4': _s(cls=4, gsi=2),
    'caster-7': _s(cls=7, gsi=3),
    'caster-8': _s(cls=8, gsi=4),
    'caster-10': _s(cls=10, gsi=5),
    'caster-11': _s(cls=11, gsi=6),
    # loop 1
    'l1-level9': _s(flat=[(9, 2, 'songs')]),        # both assert the level
    'l1-songs-hit': _s(flat=[(2, 2, 'songs')]),
    'l1-shapes-hit': _s(flat=[(2, 2, 'shapes')]),
    'l1-innate-hit': _s(flat=[(2, 2, 'innate')]),
    'l1-none-obsolete': _s(flat=[(2, 2, 'none')]),  # Ctor+Dtor compared
    'l1-ms-hit': _s(flat=[(3, 0, 'm_spells')], cls=3, gsi=1),
    'l1-ms-none-obsolete': _s(flat=[(3, 0, 'none')], cls=3, gsi=1),
    'l1-two-songs': _s(flat=[(2, 2, 'songs'), (2, 2, 'songs')]),
    # loop 2
    'l2-singles-hit': _s(hdrs=[(1, 2, 0, 1, 'songs')], pool=[(0,)],
                         xgate=[1], olgate=[1]),
    'l2-singles-localmiss': _s(hdrs=[(1, 2, 0, 1, 'songs')], pool=[(0,)],
                               xgate=[0], olgate=[0]),
    'l2-ms-hit': _s(hdrs=[(2, 0, 0, 1, 'm_spells')], pool=[(1,)],
                    cls=3, gsi=1, xgate=[1, 1], oggate=[1, 1]),
    'l2-ms-groupedmiss': _s(hdrs=[(2, 0, 0, 1, 'm_spells')], pool=[(1,)],
                            cls=3, gsi=1, xgate=[0, 1], oggate=[0, 1]),
    'l2-ms-domainmiss': _s(hdrs=[(2, 0, 0, 1, 'm_spells')], pool=[(1,)],
                           cls=3, gsi=1, xgate=[1, 0], oggate=[1, 0]),
    'l2-ms-allmiss': _s(hdrs=[(2, 0, 0, 1, 'm_spells')], pool=[(1,)],
                        cls=3, gsi=1, xgate=[0, 0], oggate=[0, 0]),
    'l2-two-headers': _s(hdrs=[(1, 2, 0, 1, 'songs'),
                               (2, 0, 1, 1, 'm_spells')],
                         pool=[(0,), (1,)], cls=3, gsi=1,
                         xgate=[1, 1, 1], olgate=[1], oggate=[1, 1]),
    'l2-hdr-empty': _s(hdrs=[(1, 0, 0, 0, 'm_spells'),
                             (2, 0, 0, 1, 'm_spells')],
                       pool=[(1,)], cls=3, gsi=1,
                       xgate=[1, 1], oggate=[1, 1]),
}
