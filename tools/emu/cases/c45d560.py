"""0x45D560 CGameAIBase::GetReaction(CGameSprite*)

nReaction = m_reactionRoll
          + m_tReactionModCharisma.GetAtLong(CPoint(m_nCHR - 1, 0))
          + m_tReactionModReputation.GetAtLong(CPoint(band - 1, 0));
band = EA_PC ? pGame->m_nReputation / 10 : pSprite->m_derivedStats.m_nReputation;
ranger+hated race on a sprite: clamp (nReaction < 4 -> 0) else nReaction -= 4.

Fixture contract (both accessors run REAL, unrecorded):
- The exe INLINES both C2DArray::GetAtLong lookups (bounds words +0x20/+0x22,
  array pointer +0x18, cell m_pchData deref, real CRT atol 0x7E7B03 called at
  0x45D5EB/0x45D62B); ours calls its real out-of-line
  C2DArray::GetAtLong (compat CString GetBuffer/ReleaseBuffer + iwd2r_atol).
  Neither side's accessor call is stubbed or watched, so neither enters the
  compared call stream; the accessor OUTPUT is verified through the compared
  return byte on every set.  ours' ReleaseBuffer rewrites nDataLength and the
  NUL terminator over identical plants, so final state stays equal.
- Exe inlines chitin->pGame (+0x1C54) and the /10 divisor (image word
  0x851896); ours calls real GetObjectGame -> one-sided inline_ok stub
  (absorbed asymmetry, exe-side is an inline member read).
- CGameSprite::GetAIType (vtable slot +0x10, both images) is a both-side
  inline_ok stub: the exe calls it 3x, ours 1x (ours caches the ref).
- CGameObject::GetObjectType (this vtable slot +4) and
  CRuleTables::IsHatedRace are stubbed on both sides and recorded; their
  rets flip per set to drive the ranger gate and the hated-race branch.
- Offsets planted at values proven by each side's own machine code (exe
  listing vs ours disasm): tables at pGame+0 / pGame+0x24, m_nReputation
  pGame+0x387A, sprite +0x97E (m_nCHR) / +0x994 (derived m_nReputation),
  this +0x590 (m_reactionRoll) / +0x5A4 (m_baseStats).  The C2DArray member
  offsets are exe listing literals on orig and layout.our_offsets on ours.
- IsHatedRace internals are CRuleTables logic (own evidence row); here it is
  the stubbed gate input, not part of what this case claims.
"""
from struct import pack

CASE = {
    'name': 'CGameAIBase::GetReaction',
    'short': 'CGameAIBase::GetReaction',
    'exe': 0x45D560,
    'ours': ('map', '?GetReaction@CGameAIBase@@QAEEPAVCGameSprite@@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x700,
    'members': (),
    'field_mapped': False,
    'extra': {
        'chitin_orig': 0x8CF6DC,           # g_pBaldurChitin (exe image)
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gobj_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'hate_orig': 0x546800,             # CRuleTables::IsHatedRace (exe)
        'hate_ours': ('map',
                      '?IsHatedRace@CRuleTables@@QBEEABVCAIObjectType@@'
                      'ABVCCreatureFileHeader@@@Z'),
        'ea_orig': 0x847C35,               # CAIObjectType::EA_PC (exe image)
        'ea_ours': ('map', '?EA_PC@CAIObjectType@@2EB'),
        'tspr_ours': ('map', '?TYPE_SPRITE@CGameObject@@2EB'),
        'div10_orig': 0x851896,            # exe reputation /10 divisor word
    },
    'returns': 'u8',
}


def _plant_cell(m, text):
    """One CString: 24-byte block = 12-byte header {nRefs, len, 128} + buffer.

    m_pchData = base+12 so compat Header() (m_pchData-12) sees the planted
    header: EnsureCapacity(128) is a no-op and ReleaseBuffer's ChopTo(2)
    rewrites the same bytes it finds, leaving final state untouched.
    """
    from machine import blk_alloc
    base = blk_alloc(24)
    m.uc.mem_write(base, pack('<iii', 1, len(text), 128))
    m.uc.mem_write(base + 12, text + b'\0' * (12 - len(text)))
    return base + 12


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, blk_alloc, Machine

    BLK_PTR[0] = BLK_LO

    AIV = STUB_PAGE + 0x100    # CGameSprite::GetAIType  (inline_ok, both)
    GOTV = STUB_PAGE + 0x120   # CGameObject::GetObjectType (recorded, both)

    this = blk_alloc(0x700)
    sprite = blk_alloc(0xA00)
    sprvt = blk_alloc(0x20)
    thisvt = blk_alloc(0x20)
    aiobj = blk_alloc(0x20)
    chitin = blk_alloc(0x2000)
    game = blk_alloc(0x3900)
    cells_c = blk_alloc(4)     # charisma table: array of 1 CString object
    cells_r = blk_alloc(4)     # reputation table: array of 1 CString object
    defcell_c = blk_alloc(4)   # m_default CString objects (unreached path)
    defcell_r = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pSprite', sprite, 0xA00, 'ref')])

    # C2DArray member offsets: exe listing (frozen) vs ours live PDB.
    if side == 'orig':
        po, de, sxx, syy = 0x18, 0x1C, 0x20, 0x22
    else:
        from pathlib import Path
        import layout
        c2d = layout.our_offsets(Path(pe.path).with_suffix('.pdb'), 'C2DArray')
        po = c2d['m_pArray'][0]
        de = c2d['m_default'][0]
        sxx = c2d['m_nSizeX'][0]
        syy = c2d['m_nSizeY'][0]

    # this: vptr (GetObjectType in slot +4), m_reactionRoll +0x590.
    m.uc.mem_write(this, pack('<I', thisvt))
    m.uc.mem_write(thisvt + 4, pack('<I', GOTV))
    m.uc.mem_write(this + 0x590, bytes([inp['roll'] & 0xFF]))

    # sprite: vptr (GetAIType in slot +0x10), m_nCHR +0x97E,
    # m_derivedStats.m_nReputation +0x994 (same offsets in both images).
    m.uc.mem_write(sprite, pack('<I', sprvt))
    m.uc.mem_write(sprvt + 0x10, pack('<I', AIV))
    m.uc.mem_write(sprite + 0x97E, pack('<H', inp['chr']))
    m.uc.mem_write(sprite + 0x994, pack('<H', inp['drep']))

    # CAIObjectType: m_nEnemyAlly +4, m_nClassMask +0x18.
    m.uc.mem_write(aiobj + 4, bytes([inp['ea'] & 0xFF]))
    m.uc.mem_write(aiobj + 0x18, pack('<I', inp['cmask']))

    # chitin -> game; game: m_nReputation +0x387A.
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + 0x1C54, pack('<I', game))
    m.uc.mem_write(game + 0x387A, pack('<H', inp['grep']))

    # image constants the two sides read by different means
    if side == 'orig':
        m.uc.mem_write(addrs['ea_orig'], bytes([2]))    # EA_PC = 2
        m.uc.mem_write(addrs['div10_orig'], pack('<H', 10))
    else:
        m.uc.mem_write(addrs['ea_ours'], bytes([2]))
        m.uc.mem_write(addrs['tspr_ours'], bytes([0x31]))

    # rule tables at pGame+0 (charisma) and pGame+0x24 (reputation);
    # both sides read those bases in their own code.  1x1 grid, all
    # set indexes are 0 (chr=1 -> x=0; band 1 -> x=0).
    txt_c = inp['cellc']
    txt_r = inp['cellr']
    for base, arr, dcell, txt in ((game, cells_c, defcell_c, txt_c),
                                  (game + 0x24, cells_r, defcell_r, txt_r)):
        m.uc.mem_write(base + po, pack('<I', arr))
        m.uc.mem_write(base + de, pack('<I', dcell))
        m.uc.mem_write(base + sxx, pack('<H', 1))
        m.uc.mem_write(base + syy, pack('<H', 1))
        m.uc.mem_write(arr, pack('<I', _plant_cell(m, txt)))
        m.uc.mem_write(dcell, pack('<I', _plant_cell(m, b'0')))

    # exe re-calls GetAIType (3x vs ours' cached 1x): drop on both sides.
    m.add_stub({'name': 'CGameSprite::GetAIType', 'kind': 'code',
                'addr': AIV, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': aiobj},
                'inline_ok': True})
    # recorded on both sides, ret drives the sprite/ranger gate per set.
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': GOTV, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': inp['otype']}})
    # recorded on both sides, ret drives the hated-race branch per set.
    m.add_stub({'name': 'CRuleTables::IsHatedRace', 'kind': 'code',
                'addr': addrs['hate_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [0, None, None],
                'default': {'ret': inp['hated']}})
    # ours only: exe inlines chitin+0x1C54 -> one-sided inline_ok.
    if side == 'ours':
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['gobj_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': game}, 'inline_ok': True})

    return m


W = dict(ea=2, cmask=0, otype=0x31, hated=0, chr=1, drep=0, grep=10,
         roll=10, cellc=b'20', cellr=b'10')

SETS = {
    # PC band, sprite, ranger mask clear: no ranger block.  10+20+10 = 40.
    'pc-calm-noranger': dict(W),
    # NPC band (derived rep 1 -> band 1), non-sprite: gate blocks even
    # though mask bit and hated ret are set.  8+7+3 = 18.
    'npc-nonsprite': dict(W, ea=0, cmask=0x80, otype=0x30, hated=1,
                          roll=8, cellc=b'7', cellr=b'3', drep=1),
    # Ranger, hated, sum 3 < 4: clamped to 0.
    'ranger-hated-clamp0': dict(W, cmask=0x80, hated=1, roll=0,
                                cellc=b'2', cellr=b'1'),
    # Ranger, hated, sum exactly 4 (jb boundary): not clamped, minus 4 -> 0.
    'ranger-hated-boundary4': dict(W, cmask=0x80, hated=1, roll=1,
                                   cellc=b'2', cellr=b'1'),
    # Ranger, hated, sum 60: minus 4 -> 56.
    'ranger-hated-high': dict(W, cmask=0x80, hated=1, roll=30),
}
