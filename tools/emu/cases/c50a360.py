"""0x50A360 CMessageSetTrigger::Run().

    do {
        rc = game->objectArray.GetDeny(m_targetId, THREAD_ASYNCH,
                                       &pObject, INFINITE);
    } while (rc == SHARED || rc == DENIED);      (exe 0x50A3xx retry on
                                                  4/5, same loop shape
                                                  as 0x509060)
    if (rc == SUCCESS) {                          (the miss arm returns
                                                   with NO ReleaseDeny)
        if ((pObject->GetObjectType() & 1) != 0)  (vcall [vt+4]; TYPE_AIBASE
                                                   == 1 both sides -- ours
                                                   CGameObject.cpp:22)
            pObject->SetTrigger(&m_trigger);      (exe SetTrigger(in_ECX+3):
                                                   &m_trigger at this+0xC;
                                                   ours (const CAITrigger&))
        game->objectArray.ReleaseDeny(m_targetId, THREAD_ASYNCH,
                                      INFINITE);  (INSIDE the SUCCESS
                                                   branch, OUTSIDE the
                                                   type guard)
    }

The c509060 (MoveGlobal::Run) shape with the SetTrigger payload: the
type guard is a MASK test (eax & 1), not an equality, so the sets drive
it with 1 (fires), 2 (bit clear -- skips), and 0xFF (mask fires -- an
equality-comparing body would diverge).  The found object is the planted
fake (sblk -> vt -> STUB_PAGE+GT_VSTUB, c508d30 idiom; slot parity
enforced by firing).  this is CMessage 0xC + CAITrigger 0x56 = 0x62;
m_trigger is only ever passed by reference here, so its contents ride
the poison sentinel unchanged on both sides.

The object-array receiver sits at game+0x372C (exe) / game_side+0 (ours
resolved live from the PDB, c508da0 game_shift) so the unmasked GetDeny
`this` compares EQUAL.
"""

import struct
from pathlib import Path

# exe side: the frozen binary's own offsets (same seeds as c508da0).  ours
# side: resolved live from the build's PDB in build() (c467a80 pattern).
CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_ARRAY_ORIG = 0x372C    # embedded object array (exe constant)
GT_VSTUB = 0x40             # GetType pocket on the shared STUB_PAGE

CASE = {
    'name': 'CMessageSetTrigger::Run',
    'short': 'SetTrigger::Run',
    'exe': 0x50A360,
    'ours': 'CMessageSetTrigger::Run',
    'convention': 'thiscall',
    'this_class': 'CMessageSetTrigger',
    'this_size': 0x62,                      # CMessage 0xC + CAITrigger 0x56
    'members': ('m_targetId', 'm_trigger'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'getdeny_orig': 0x599C70,
              'getdeny_ours': ('map',
                               '?GetDeny@CGameObjectArray@@'
                               'QAEEHEPAPAVCGameObject@@I@Z'),
              'releasedeny_orig': 0x59A010,
              'releasedeny_ours': ('map',
                                   '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
              'settrigger_orig': 0x50A400,
              'settrigger_ours': ('map',
                                  '?SetTrigger@CGameAIBase@@'
                                  'QAEXABVCAITrigger@@@Z')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc)
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_array = layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
    else:
        chitin_game, game_array = CHITIN_GAME_ORIG, GAME_ARRAY_ORIG
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x62)
    sblk = blk_alloc(0x20)                  # the "found" CGameObject
    vt = blk_alloc(8)                       # fake vtable: slot +4 = GetType
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)                # one base, carved per side
    objarr = game + 0x3800                  # fixed both sides
    game_side = objarr - game_array
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x62, [])
    off = ctx['off'][side]
    if side == 'orig':
        assert off['m_targetId'] == 0x4
        assert off['m_trigger'] == 0xC
    m.uc.mem_write(this + 4, b'\x99' * (0x62 - 4))   # poison the rest...
    m.set_this(off['m_targetId'], struct.pack('<I', inp['target']))  # AFTER
    m.uc.mem_write(vt + 4, struct.pack('<I', STUB_PAGE + GT_VSTUB))
    m.uc.mem_write(sblk, struct.pack('<I', vt))      # planted fake object
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    m.add_stub({'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
                'addr': addrs['getdeny_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, None, None],
                'rets': inp['deny_rets'],
                # lockstep: one &pObject store per GetDeny call
                'rets_writes': [[(2, [sblk])] for _ in inp['deny_rets']]})
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['releasedeny_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None]})
    m.add_stub({'name': 'CGameObject::GetObjectType (vcall)', 'kind': 'code',
                'addr': STUB_PAGE + GT_VSTUB, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'rets': [inp['type']]})
    m.add_stub({'name': 'CGameAIBase::SetTrigger', 'kind': 'code',
                'addr': addrs['settrigger_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None]})
    return m


SETS = {
    # SUCCESS first try, AIBase: SetTrigger(&m_trigger) then ReleaseDeny
    'set1-aibase-fire': dict(target=0x1234, deny_rets=[0], type=1),
    # SUCCESS, bit clear: ReleaseDeny STILL fires (outside the type guard
    # on both sides), SetTrigger does not
    'set2-not-aibase': dict(target=0x1234, deny_rets=[0], type=2),
    # SHARED then SUCCESS: the deny loop retries (two GetDeny calls)
    'set3-shared-retry': dict(target=0x4321, deny_rets=[4, 0], type=1),
    # mask 0xFF: bit 0 set -- the guard is a MASK test, not an equality
    'set4-mask-ff': dict(target=0x5678, deny_rets=[0], type=0xFF),
    # rc 1 (not SHARED/DENIED/SUCCESS): early arm -- no SetTrigger, no
    # ReleaseDeny
    'set5-no-success': dict(target=0x9876, deny_rets=[1], type=1),
}
