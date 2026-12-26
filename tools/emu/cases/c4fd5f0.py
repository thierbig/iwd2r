"""0x4FD5F0 CMessageDoorStatus::Run -- deny loop, direct
CGameDoor::OnDoorStatusUpdate(m_bOpen, m_dwFlags, m_trapActivated,
m_trapDetected), ReleaseDeny.

exe (listing /tmp/t185/4FD5F0.txt): GetDeny(m_targetId, THREAD_ASYNCH,
&pDoor, INFINITE) on receiver game+0x372C ([0x8CF6DC] -> +0x1C54 ->
+0x372C @0x4fd613, call 0x4fd619 -> 0x599c70), looped while SHARED /
DENIED (cells 0x851870 / 0x851871, byte compares @0x4fd62a/0x4fd637).
On SUCCESS (0x85186c, 0x4fd644): the four payload members are loaded
zero-extended at declared widths (dwFlags dword [esi+0xC] @0x4fd649,
trapDetected word [esi+0x10] @0x4fd64e, trapActivated word [esi+0x12]
@0x4fd654, bOpen byte [esi+0x14] @0x4fd65b) and pushed arg4..arg1 for
the DIRECT (non-virtual) call 0x4fd665 -> 0x48ac80
CGameDoor::OnDoorStatusUpdate -- ECX reloaded from the GetDeny out
slot ([esp+0xC] @0x4fd65f), no vtable and no sprite-type gate (this
message targets doors only).  Then ReleaseDeny(m_targetId,
THREAD_ASYNCH, INFINITE) @0x4fd68a -> 0x59a010, only on SUCCESS.  ret
(cdecl-clean, no stack args).

Fixture: c4fa840's deny-loop shape minus the sprite gate -- the door
object needs no vtable (the exe calls OnDoorStatusUpdate directly, it
is non-virtual on CGameDoor, src/CGameDoor.h:33); the receiver is the
GetDeny-written pobj, identical both sides.  chitin seam with game_pad
so ours' GetDeny receiver lands on the exe's game+0x372C (c4f9590
precedent); constants SUCCESS/SHARED/DENIED/THREAD_ASYNCH planted
0/4/5/4 both sides; message members preseeded per set so the four
call-arg pushes are observables (arg_masks at declared widths).

Stubs (same spec both sides):
  GetDeny    thiscall nargs=4 pop=16, arg_masks [None,None,0xFF,0,None]
             (THREAD_ASYNCH byte compared; pOut slot not compared);
             hit writes pobj to slot 2 and rets SUCCESS(0), miss rets
             2 (control-flow driver: no OnDoorStatusUpdate, no
             release), retry/denied ret-script [4,4] / [4,5] drives
             the loop before the hit.
  OnDoorStatusUpdate thiscall nargs=4 pop=16, arg_masks
             [None,0xFF,None,0xFFFF,0xFFFF] -- call count and args are
             the observables; ret ignored (void).
  ReleaseDeny thiscall nargs=3 pop=12, arg_masks [None,None,0xFF,None].

No UtilAssert: neither side asserts in Run.  Nothing inline_ok; the
only state write is the stub's pobj out-slot (dropped with all stack
writes), so the compared observables are the stub call sequences.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CMessageDoorStatus::Run',
    'short': 'deny loop -> OnDoorStatusUpdate + ReleaseDeny',
    'exe': 0x4FD5F0,
    'ours': 'CMessageDoorStatus::Run',
    'convention': 'thiscall',
    'this_class': 'CMessageDoorStatus',
    'this_size': 0x18,
    'members': ('m_targetId', 'm_dwFlags', 'm_trapDetected',
                'm_trapActivated', 'm_bOpen'),
    'field_mapped': True,
    'extra': {
        'gd_orig': 0x599C70,
        'gd_ours': ('map',
                    '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rd_orig': 0x59A010,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'ods_orig': 0x48AC80,
        'ods_ours': ('map', '?OnDoorStatusUpdate@CGameDoor@@QAEXEIGG@Z'),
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
    },
    'strings': [],
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    this = blk_alloc(0x18)
    pobj = blk_alloc(0x10)              # door object; receiver only
    game = blk_alloc(0x10)
    chitin = blk_alloc(0x2000)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])
    off = ctx['off'][side]

    # Per-image layout seam (exe frozen; ours live from the PDB).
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

    # Message blob: vt dummy, then all five members the Run path reads.
    m.uc.mem_write(this + 0x0, struct.pack('<I', 0))
    m.set_this(off['m_targetId'], struct.pack('<I', inp['tid']))
    m.set_this(off['m_dwFlags'], struct.pack('<I', inp['flags']))
    m.set_this(off['m_trapDetected'], struct.pack('<H', inp['tdet']))
    m.set_this(off['m_trapActivated'], struct.pack('<H', inp['tact']))
    m.set_this(off['m_bOpen'], struct.pack('<B', inp['bopen']))

    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + game_in_chitin,
                   struct.pack('<I', game + game_pad))
    m.uc.mem_write(addrs['suc_' + side], bytes([0]))    # SUCCESS
    m.uc.mem_write(addrs['shr_' + side], bytes([4]))    # retry state 1
    m.uc.mem_write(addrs['den_' + side], bytes([5]))    # retry state 2
    m.uc.mem_write(addrs['ta_' + side], bytes([4]))     # THREAD_ASYNCH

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

    m.add_stub({'name': 'CGameDoor::OnDoorStatusUpdate', 'kind': 'code',
                'addr': addrs['ods_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, 0xFF, None, 0xFFFF, 0xFFFF],
                'default': {'ret': 0}})

    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['rd_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})

    return m


W = dict(tid=0x1234, bopen=1, flags=0x1F35, tact=0x99, tdet=0x10,
         deny='hit')

SETS = {
    # Deny hit on first try: one OnDoorStatusUpdate with the message
    # payload, one ReleaseDeny.
    'full-path': dict(W),
    # Saturated member widths under the full path.
    'values-extreme': dict(W, tid=0xFFFFFFFF, bopen=0xFF,
                           flags=0xFFFFFFFF, tact=0xFFFF, tdet=0xFFFF),
    # GetDeny miss status (2): single call, no door call, no release.
    'deny-miss': dict(W, deny='miss'),
    # SHARED twice then SUCCESS.
    'deny-retry': dict(W, deny='retry'),
    # SHARED then DENIED then SUCCESS: both retry gates exercised.
    'deny-denied': dict(W, deny='denied'),
}
