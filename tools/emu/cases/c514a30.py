"""0x514A30 CMessageWeaponImmumityUpdate::Run().

    do { rc = GetShare(m_targetId, THREAD_ASYNCH, &pObject, INFINITE); }
    while (rc == SHARED || rc == DENIED);          retry loop: exe reloads
                                                   game each pass (0x514a34)
                                                   and compares against
                                                   [0x851870] (SHARED=4,
                                                   0x514a5e) / [0x851871]
                                                   (DENIED=5, 0x514a6f);
                                                   proceed gate [0x85186c]
                                                   (SUCCESS=0, 0x514a7c)
    if (rc != SUCCESS) return;                     `jne 0x514ace` -- miss
                                                   path releases NOTHING
    if (pObject->GetObjectType() == TYPE_SPRITE)   virtual dispatch: exe
                                                   `mov eax,[ecx]; call
                                                   [eax+4]` 0x514a8f
                                                   (vtable slot 1),
                                                   `cmp al,0x31` 0x514a92;
                                                   ours loads
                                                   ?TYPE_SPRITE@CGameObject
                                                   @@2EB = 49
                                                   (src/CGameObject.cpp:40)
        pSprite->GetDerivedStats()->m_cImmunitiesWeapon =
            m_weaponImmunities;                    exe INLINES GetDerived
                                                   Stats (`lea ecx,[edx+
                                                   0xb24]` 0x514a9e) and
                                                   calls operator=
                                                   0x4e7150 with &m_weapon
                                                   Immunities pushed
                                                   (0x514a9a); ours calls
                                                   the real out-of-line
                                                   ?GetDerivedStats@CGame
                                                   Sprite@@QAEPAVCDerived
                                                   Stats@@XZ (src/
                                                   CGameSprite.cpp:35958
                                                   `return &m_derivedStats;`)
                                                   -- callee SHAPE differs
                                                   (inline vs call) so the
                                                   comparison point is the
                                                   operator= boundary
    ReleaseShare(m_targetId, THREAD_ASYNCH, INFINITE);   exe 0x59a010

Callees are stubbed at each side's ACTUAL address; two exe addresses
differ from the c514830 (MarshalMessage) callees because the exe calls
different GetShare/ReleaseShare overloads per callsite (Run: 0x599c70 /
0x59a010; MarshalMessage: 0x599a50 / 0x599e70 -- identical 4/3-arg
push patterns and pop counts), while ours routes both callers through
the single ?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z /
?ReleaseShare@CGameObjectArray@@QAEEHEI@Z pair.  The per-side stub
binds each side's real callee, and the compared arg lists (with the
BYTE flag masked 0xFF, the &pObject slot masked 0 -- caller stack slot
differs per side, c431140 waiver-5 pattern; pObject is delivered via
the stub write through that pointer) plus the planted share-status
constants (same one-source-of-truth bytes as c514500/c514830) make the
retry semantics real on both sides.

GetObjectType dispatches through a FAKE planted vtable (c431140
pattern): [pobj] = vt block, [vt+4] = per-side stub address; the stub
ret IS the type constant under set control, so flipping 0x31 -> 0x32
flips the operator= call while ReleaseShare still fires.

The operator= boundary stub compares the receiver: exe feeds it
pObject+0xB24 from the inline lea, ours feeds it whatever the REAL
?GetDerivedStats@CGameSprite@@QAEPAVCDerivedStats@@XZ in-image body
returns (&m_derivedStats) -- so the receiver arg compare proves ours'
CGameSprite derived-stats offset equals the exe's inline 0xB24 (a
CGameSprite layout fact, checked not changed: BART lane).  The stub
returns the receiver (*this semantics) with the same value per side.

Returns 'void' -- `virtual void Run()`: EAX is not part of the
contract.
"""

import struct
from pathlib import Path

CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame* (exe constant)
GAME_ARRAY_ORIG = 0x372C    # embedded CGameObjectArray (exe constant)
DERIVED_ORIG = 0xB24        # exe inline GetDerivedStats offset (0x514a9e)

CASE = {
    'name': 'CMessageWeaponImmumityUpdate::Run',
    'short': 'MessageWImmum::Run',
    'exe': 0x514A30,
    'ours': 'CMessageWeaponImmumityUpdate::Run',
    'convention': 'thiscall',
    'this_class': 'CMessageWeaponImmumityUpdate',
    'this_size': 0x28,                      # 0xC header + 0x1C immunities
    'members': ('m_targetId', 'm_sourceId'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'getshare_orig': 0x599C70,
              'getshare_ours': ('map',
                                '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
              'releaseshare_orig': 0x59A010,
              'releaseshare_ours': ('map',
                                    '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
              'got_orig': 0x431231,
              'got_ours': ('map', '?GetObjectType@CGameObject@@UAEEXZ'),
              'opassign_orig': 0x4E7150,
              'opassign_ours': ('map',
                                '??4CImmunitiesWeapon@@QAEAAV0@ABV0@@Z'),
              'ts_ours': ('map', '?TYPE_SPRITE@CGameObject@@2EB'),
              'succ_orig': 0x85186C,
              'succ_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
              'shared_orig': 0x851870,
              'shared_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
              'denied_orig': 0x851871,
              'denied_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
              'thread_orig': 0x851873,
              'thread_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_array = layout.our_offsets(
            pdb, 'CInfGame')['m_cObjectArray'][0]
        game_shift = GAME_ARRAY_ORIG - game_array
    else:
        chitin_game, game_array = CHITIN_GAME_ORIG, GAME_ARRAY_ORIG
        game_shift = 0
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x28)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)                 # one base, carved per side
    pobj = blk_alloc(0x78)
    vt = blk_alloc(8)                        # fake vtable (c431140 pattern)
    game_side = game + game_shift
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x28, [])
    off = ctx['off'][side]
    m.set_this(off['m_targetId'], struct.pack('<i', inp['targetId']))
    m.set_this(off['m_sourceId'], struct.pack('<I', 0xFEEDFACE))  # never read
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    # fake vtable: slot 1 (offset +4) = GetObjectType stub; slot 0 unused
    m.uc.mem_write(pobj, struct.pack('<I', vt))
    m.uc.mem_write(vt + 0x04, struct.pack('<I', addrs['got_' + side]))
    # share status constants: one source of truth per side
    m.uc.mem_write(addrs['succ_' + side], bytes([0]))      # SUCCESS
    m.uc.mem_write(addrs['shared_' + side], bytes([4]))    # SHARED
    m.uc.mem_write(addrs['denied_' + side], bytes([5]))    # DENIED
    m.uc.mem_write(addrs['thread_' + side], bytes([0]))    # THREAD_ASYNCH
    if side == 'ours':
        # ours loads TYPE_SPRITE from its static (exe folds it as the
        # `cmp al,0x31` immediate -- one-sided plant)
        m.uc.mem_write(addrs['ts_ours'], bytes([49]))

    hit = {'writes': [(2, [pobj])], 'ret': 0}
    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['getshare_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          # BYTE flag (arg 1) mask; &pObject caller slot masked 0 --
          # delivered via the write through that pointer
          'arg_masks': [None, None, 0xFF, 0, None],
          'default': hit if inp['ok'] else {'ret': inp['failrc']}}
    if inp['retry']:
        gs['rets'] = list(inp['retry'])
    m.add_stub(gs)
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['releaseshare_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],   # BYTE flag (arg 1)
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': addrs['got_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': inp['type']}})
    # CImmunitiesWeapon::operator= boundary stub (see docstring): the
    # receiver compare proves the derived-stats offset on both sides;
    # returns the receiver like the real operator= (*this).
    m.add_stub({'name': 'CImmunitiesWeapon::operator=', 'kind': 'code',
                'addr': addrs['opassign_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                'default': {'ret': pobj + DERIVED_ORIG}})
    return m


SETS = {
    # sprite: single SUCCESS share, type 0x31 -> operator= + ReleaseShare
    'set1-sprite': dict(targetId=0x1234, ok=True, retry=None,
                        type=0x31, failrc=0),
    # non-sprite: type 0x32 -> assignment SKIPPED, ReleaseShare still runs
    'set2-nonsprite': dict(targetId=-2, ok=True, retry=None,
                           type=0x32, failrc=0),
    # retry: SHARED then DENIED then SUCCESS (3 GetShare calls), sprite
    'set3-retry': dict(targetId=0x7FFF, ok=True, retry=[4, 5],
                       type=0x31, failrc=0),
    # miss: unknown rc -> no ReleaseShare, no type check at all
    'set4-miss': dict(targetId=0x1234, ok=False, retry=None,
                      type=0x31, failrc=2),
}
