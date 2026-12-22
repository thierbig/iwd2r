"""0x4FA2D0 CMessageClearTriggers::Run -- deny loop + AIBase vcall gate.

exe (annotated listing /tmp/t183/4FA2D0.txt): retry loop --
GetDeny(m_targetId, THREAD_ASYNCH, &pSprite, INFINITE) on receiver
game+0x372C ([0x8CF6DC] -> +0x1C54 -> +0x372C), looped while SHARED /
DENIED (cells 0x851870 / 0x851871); any other non-SUCCESS status exits
without the release.  On SUCCESS: vcall [vptr+4] (GetObjectType) and
`test al,1` -- the exe folds TYPE_AIBASE to the immediate 1, ours
loads its ?TYPE_AIBASE@CGameObject@@2EB cell (planted 1, ours-side
only, c45c030 precedent) -- then a DIRECT call to 0x44D730
CGameAIBase::ClearTriggers (no arg, no vtable slot)
and ReleaseDeny(m_targetId, THREAD_ASYNCH, INFINITE).  ret 0.

Fixture: fake sprite with a hand-built vtable (GetObjectType stub at
+0x4 with its ret compared; ClearTriggers is stubbed at its own
direct address both sides (receiver masked), FALSE arg compared); constants SUCCESS/SHARED/DENIED/
THREAD_ASYNCH planted 0/4/5/4 on both sides; chitin seam -- ours'
real GetObjectGame/GetObjectArray run natively over
[chitin + m_pObjectGame] = game + (0x372C - live m_cObjectArray) so
ours' GetDeny receiver matches the exe's (c4f9590 precedent).  rets
scripts drive the retry loop (SHARED,SHARED / SHARED,DENIED then
SUCCESS).
"""
from pathlib import Path
import struct

CASE = {
    'name': 'CMessageClearTriggers::Run',
    'short': 'deny loop -> AIBase gate -> direct ClearTriggers',
    'exe': 0x4FA2D0,
    'ours': 'CMessageClearTriggers::Run',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0xC,
    'members': (),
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
        # exe folds TYPE_AIBASE into `test al,1`; ours reads its cell
        'aib_ours': ('map', '?TYPE_AIBASE@CGameObject@@2EB'),
        'ct_orig': 0x44D730,
        'ct_ours': ('map', '?ClearTriggers@CGameAIBase@@QAEXXZ'),
    },
    'strings': [],
    'field_mapped': False,
    'returns': 'void',
    'sets': ['full-path', 'deny-miss', 'deny-retry', 'deny-denied',
             'non-aibase'],
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    GTOT = STUB_PAGE + 0x100            # vtable +0x04 GetObjectType

    this = blk_alloc(0xC)
    pobj = blk_alloc(0x80)
    sprvt = blk_alloc(0x70)
    game = blk_alloc(0x10)
    chitin = blk_alloc(0x2000)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])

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
        game_pad = EXE_ARRAY_OFF - array_off
    else:
        game_in_chitin, game_pad = 0x1C54, 0

    # Message blob = `this`: vt dummy, m_targetId +4, m_sourceId +8
    m.uc.mem_write(this + 0x0, struct.pack('<I', 0))
    m.uc.mem_write(this + 0x4, struct.pack('<I', inp['tid']))
    m.uc.mem_write(this + 0x8, struct.pack('<I', 0))

    # Fake sprite: vtable with the only two slots Run can reach
    m.uc.mem_write(pobj, struct.pack('<I', sprvt))
    m.uc.mem_write(sprvt + 0x04, struct.pack('<I', GTOT))

    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + game_in_chitin,
                   struct.pack('<I', game + game_pad))
    m.uc.mem_write(addrs['suc_' + side], bytes([0]))    # SUCCESS
    m.uc.mem_write(addrs['shr_' + side], bytes([4]))    # retry state 1
    m.uc.mem_write(addrs['den_' + side], bytes([5]))    # retry state 2
    m.uc.mem_write(addrs['ta_' + side], bytes([4]))     # THREAD_ASYNCH
    if side == 'ours':
        m.uc.mem_write(addrs['aib_ours'], bytes([1]))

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

    m.add_stub({'name': 'CGameAIBase::ClearTriggers', 'kind': 'code',
                'addr': addrs['ct_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 0}})

    return m


W = dict(tid=0x1234, otype=0x31, deny='hit')

SETS = {
    # Deny hit on first try: GetObjectType -> bit0 set ->
    # direct ClearTriggers -> ReleaseDeny.
    'full-path': dict(W),
    # GetDeny returns the miss status (2): single call, no release,
    # no sprite work.
    'deny-miss': dict(W, deny='miss'),
    # SHARED twice then SUCCESS: two loop rounds (retry writes pobj),
    # then the full path.
    'deny-retry': dict(W, deny='retry'),
    # SHARED then DENIED then SUCCESS: both retry gates exercised.
    'deny-denied': dict(W, deny='denied'),
    # GetObjectType clears bit 0: straight to ReleaseDeny, no
    # ClearTriggers call.
    'non-aibase': dict(W, otype=0x30),
}
