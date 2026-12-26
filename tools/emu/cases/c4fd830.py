"""0x4FD830 CMessageDropPath::Run -- deny loop, sprite gate, DropPath +
DropSearchRequest, SetSequence(SEQ_READY) on SEQ_WALK, the in-control
flag store, ReleaseDeny.

exe (annotated listing /tmp/t185/4FD830.txt): retry loop --
GetDeny(m_targetId, THREAD_ASYNCH, &pSprite, INFINITE) on receiver
game+0x372C ([0x8CF6DC] -> +0x1C54 -> +0x372C), looped while SHARED /
DENIED (cells 0x851870 / 0x851871); any other non-SUCCESS status
exits at 0x4FD921 WITHOUT the release.  On SUCCESS: vcall [vptr+4]
(GetObjectType) and `cmp al,0x31` -- the exe folds TYPE_SPRITE to the
immediate 49, ours loads its ?TYPE_SPRITE@CGameObject@@2EB cell (= 49,
planted 0x31 ours-side only, c45c030 precedent).  Then direct calls
CGameSprite::DropPath (0x6FF2F0) and CGameSprite::DropSearchRequest
(0x6FF320), both no-arg thiscalls.  `cmp word [pSprite+0x5348],
byte [0x85BBBD]` -- m_nSequence vs the exe's SEQ_WALK static (vanilla
image byte 10, == ours' ?SEQ_WALK@CGameSprite@@2EB, both read from
the images); hit: push zero-extended byte [0x85BBB9] (SEQ_READY 7)
and call CGameSprite::SetSequence (0x707230).  Then the exe INLINES
CGameObject::InControl -- ours' source keeps it out-of-line behind
`// NOTE: Uninline.` and calls ?InControl@CGameObject@@QAEEXZ: the
stub is OURS-SIDE ONLY and inline_ok (one-sided, c56fed0 precedent),
its ret drives our branch while the exe side's branch is driven by
planted cells at exe global 0x8CF6D8 (exe g_pChitin -- a different
cell from g_pBaldurChitin 0x8CF6DC): `mov edx,[eax+0x96e]` (service
provider; zero -> nobody in control -> set flag), else
`cmp [eax+0x104c], [pSprite+0x62]` m_idLocalPlayer vs
m_remotePlayerID -> sete -> flag.  The COMPARED observable of the
in-control check is the m_bSendSpriteUpdate store both sides make
(or don't): exe `mov dword [pSprite+0x752E], 1` (0x4FD8F2), ours
TRUE at its live offset (layout CGameSprite m_bSendSpriteUpdate,
== 0x752E).  Finally ReleaseDeny(m_targetId, THREAD_ASYNCH,
INFINITE) on SUCCESS only (the 0x4FD921 exit skips it).  ret
(cdecl-clean, no stack args).

Fixture: fake sprite with a hand-built vtable (GetObjectType stub at
+0x4, ret compared; c4fa840 precedent); DropPath/DropSearchRequest/
SetSequence stubbed at the exe image addresses vs ours' mangled
names (call counts + SetSequence's SHORT arg are the observables);
constants SUCCESS/SHARED/DENIED/THREAD_ASYNCH planted 0/4/5/4 both
sides; m_nSequence preseeded per side (exe 0x5348, ours live
offset); m_remotePlayerID preseeded exe-only at 0x62 (only the
inlined exe check reads it); chitin seam -- ours' real
GetObjectGame/GetObjectArray run natively over [chitin +
m_pObjectGame] = game + (0x372C - live m_cObjectArray) so ours'
GetDeny receiver matches the exe's (c4f9590 precedent); rets
scripts drive the retry loop.  m_sourceId is never read in Run
(wire format only) -- preseeded, state-stable.
"""
from pathlib import Path
import struct

CASE = {
    'name': 'CMessageDropPath::Run',
    'short': 'deny loop -> sprite gate -> DropPath/DropSearchRequest/'
             'SetSequence(SEQ_READY)/flag store -> ReleaseDeny',
    'exe': 0x4FD830,
    'ours': 'CMessageDropPath::Run',
    'convention': 'thiscall',
    'this_class': 'CMessageDropPath',
    'this_size': 0xC,
    'members': ('m_targetId', 'm_sourceId'),
    'field_mapped': True,
    'extra': {
        'gd_orig': 0x599C70,
        'gd_ours': ('map',
                    '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rd_orig': 0x59A010,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'suc_orig': 0x85186C,
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'shr_orig': 0x851870,
        'shr_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'den_orig': 0x851871,
        'den_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'ta_orig': 0x851873,
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
        # exe folds TYPE_SPRITE into `cmp al,0x31`; ours reads its cell
        'tspr_ours': ('map', '?TYPE_SPRITE@CGameObject@@2EB'),
        'sqw_orig': 0x85BBBD,
        'sqw_ours': ('map', '?SEQ_WALK@CGameSprite@@2EB'),
        'sqr_orig': 0x85BBB9,
        'sqr_ours': ('map', '?SEQ_READY@CGameSprite@@2EB'),
        'dp_orig': 0x6FF2F0,
        'dp_ours': ('map', '?DropPath@CGameSprite@@QAEXXZ'),
        'dsr_orig': 0x6FF320,
        'dsr_ours': ('map', '?DropSearchRequest@CGameSprite@@QAEXXZ'),
        'ss_orig': 0x707230,
        'ss_ours': ('map', '?SetSequence@CGameSprite@@QAEXF@Z'),
        # exe inlines CGameObject::InControl; ours calls it out-of-line
        'inct_ours': ('map', '?InControl@CGameObject@@QAEEXZ'),
    },
    'strings': [],
    'returns': 'void',
    'sets': ['full-path', 'seq-not-walk', 'not-incontrol',
             'incontrol-by-pid', 'non-sprite', 'deny-miss',
             'deny-retry', 'deny-denied'],
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    GTOT = STUB_PAGE + 0x100            # sprite vtable +0x04 GetObjectType

    this = blk_alloc(0xC)
    # The sprite object doubles as the chitin block: the exe's
    # g_pChitin (0x8CF6D8, inlined InControl) and g_pBaldurChitin
    # (0x8CF6DC) alias the same object upcast, so cells 0x96E / 0x104C
    # / game_in_chitin 0x1C54 live inside one allocation -- keeps the
    # pool under its 0x8000 assert.
    pobj = blk_alloc(0x7540)            # covers the flag store at +0x752E
    sprvt = blk_alloc(0x10)             # sprite vtable (slot 1 GetObjectType)
    game = blk_alloc(0x10)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])
    off = ctx['off'][side]

    # Per-image layout seam (exe frozen; ours live from the PDB so a
    # main layout change can not rot the fixture).  c4f9590 precedent.
    EXE_ARRAY_OFF = 0x372C              # CInfGame m_cObjectArray
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        game_in_chitin = (layout.our_offsets(pdb, 'CBaldurChitin')
                          ['m_pObjectGame'][0])
        array_off = (layout.our_offsets(pdb, 'CInfGame')
                     ['m_cObjectArray'][0])
        seq_off = (layout.our_offsets(pdb, 'CGameSprite')
                   ['m_nSequence'][0])
        game_pad = EXE_ARRAY_OFF - array_off
    else:
        game_in_chitin, game_pad, seq_off = 0x1C54, 0, 0x5348

    # Message blob = `this`: vt dummy, m_targetId +4, m_sourceId +8.
    m.uc.mem_write(this + 0x0, struct.pack('<I', 0))
    m.set_this(off['m_targetId'], struct.pack('<I', inp['tid']))
    m.set_this(off['m_sourceId'], struct.pack('<I', inp['sid']))

    # Fake sprite: vtable (GetObjectType stub), m_nSequence preseed, and
    # (exe only) m_remotePlayerID at 0x62 -- only the exe's inlined
    # InControl reads it, ours' is stubbed.
    m.uc.mem_write(pobj, struct.pack('<I', sprvt))
    m.uc.mem_write(sprvt + 0x04, struct.pack('<I', GTOT))
    m.uc.mem_write(pobj + seq_off, struct.pack('<H', inp['seq']))
    if side == 'orig':
        m.uc.mem_write(pobj + 0x62, struct.pack('<I', inp['tid']))

    # Exe-only inline-InControl cells: [0x8CF6D8] = the pobj block
    # (g_pChitin aliases the chitin block); provider dword at +0x96E
    # (0 -> in control), else compare m_idLocalPlayer at +0x104C vs
    # the sprite's pid.
    if side == 'orig':
        m.uc.mem_write(0x8CF6D8, struct.pack('<I', pobj))
        if inp['inct_path'] == 'null':
            m.uc.mem_write(pobj + 0x96E, struct.pack('<I', 0))
        else:
            m.uc.mem_write(pobj + 0x96E, struct.pack('<I', 1))
            m.uc.mem_write(pobj + 0x104C,
                           struct.pack('<I', inp['tid'] if inp['incontrol']
                                       else inp['tid'] ^ 0x1234ABCD))

    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', pobj))
    m.uc.mem_write(pobj + game_in_chitin,
                   struct.pack('<I', game + game_pad))
    m.uc.mem_write(addrs['suc_' + side], bytes([0]))    # SUCCESS
    m.uc.mem_write(addrs['shr_' + side], bytes([4]))    # retry state 1
    m.uc.mem_write(addrs['den_' + side], bytes([5]))    # retry state 2
    m.uc.mem_write(addrs['ta_' + side], bytes([4]))     # THREAD_ASYNCH
    if side == 'ours':
        m.uc.mem_write(addrs['tspr_ours'], bytes([0x31]))
    m.uc.mem_write(addrs['sqw_' + side], bytes([10]))   # SEQ_WALK
    m.uc.mem_write(addrs['sqr_' + side], bytes([7]))    # SEQ_READY

    gd = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
          'addr': addrs['gd_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          'arg_masks': [None, None, 0xFF, 0, None]}
    if inp['deny'] == 'miss':
        gd['default'] = {'ret': 2}
    else:
        gd['default'] = {'writes': [(2, [pobj])], 'ret': 0}
        if inp['deny'] == 'retry':
            gd['rets'] = [4, 4]
        elif inp['deny'] == 'denied':
            gd['rets'] = [4, 5]
    m.add_stub(gd)

    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['rd_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})

    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': GTOT, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': inp['otype']}})

    m.add_stub({'name': 'CGameSprite::DropPath', 'kind': 'code',
                'addr': addrs['dp_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})

    m.add_stub({'name': 'CGameSprite::DropSearchRequest', 'kind': 'code',
                'addr': addrs['dsr_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})

    # CGameSprite::SetSequence(SHORT nSequence) -- SHORT param compared
    # at word width (sub-dword pushes may carry dead high-word garbage).
    # Call count is a primary observable (1 iff m_nSequence == SEQ_WALK).
    m.add_stub({'name': 'CGameSprite::SetSequence', 'kind': 'code',
                'addr': addrs['ss_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [None, 0xFFFF], 'default': {'ret': 0}})

    # Exe inlines CGameObject::InControl (0x4FD8D3-0x4FD8F0 over its
    # g_pChitin cells); ours calls it out-of-line (`// NOTE: Uninline.`)
    # -- ours-only stub, inline_ok so the one-sided call is ignored and
    # its ret drives the branch; the compared observable is the
    # m_bSendSpriteUpdate store (or its absence) on both sides.
    if side == 'ours':
        m.add_stub({'name': 'CGameObject::InControl', 'kind': 'code',
                    'addr': addrs['inct_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': inp['incontrol']}})

    return m


W = dict(tid=0x1234, sid=0x55667788, otype=0x31, seq=10, incontrol=1,
         inct_path='null', deny='hit')

SETS = {
    # Deny hit on first try, walk sequence, nobody else in control:
    # DropPath + DropSearchRequest + SetSequence(SEQ_READY 7) + flag
    # store + ReleaseDeny.
    'full-path': dict(W),
    # m_nSequence != SEQ_WALK: SetSequence call count drops to zero,
    # flag store and release unchanged.
    'seq-not-walk': dict(W, seq=7),
    # Provider non-NULL, m_idLocalPlayer != m_remotePlayerID: sprite
    # work still runs, but no flag store; release unchanged.
    'not-incontrol': dict(W, inct_path='pid', incontrol=0),
    # Provider non-NULL and m_idLocalPlayer == the sprite's pid: flag
    # store again -- exercises the exe's sete arm (cells 1/pid).
    'incontrol-by-pid': dict(W, inct_path='pid'),
    # GetObjectType != TYPE_SPRITE: straight to ReleaseDeny, zero
    # sprite calls, no flag store.
    'non-sprite': dict(W, otype=0x30),
    # GetDeny returns the miss status (2): single call, no release,
    # no sprite work.
    'deny-miss': dict(W, deny='miss'),
    # SHARED twice then SUCCESS: two loop rounds, then the full path.
    'deny-retry': dict(W, deny='retry'),
    # SHARED then DENIED then SUCCESS: both retry gates exercised.
    'deny-denied': dict(W, deny='denied'),
}
