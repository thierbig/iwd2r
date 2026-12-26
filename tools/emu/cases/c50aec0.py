"""0x50AEC0 CMessageSpawnPtActivate::Run().

    do {
        rc = game->objectArray.GetDeny(m_targetId, THREAD_ASYNCH,
                                       &pSpawning, INFINITE);
    } while (rc == SHARED || rc == DENIED);      (exe retry 0x50AEFA/0x50AF0A
                                                  on consts 4/5)
    if (rc == SUCCESS) {                          (0x50AF14; fail arm jumps
                                                   past everything)
        if (pSpawning->GetObjectType() ==         (vcall [vt+4] at 0x50AF1F,
             TYPE_SPAWNING)                        guard 0x50AF22 cmp al,0x20)
            pSpawning->m_spawningObject.m_activated = m_bActivate;
                                                  (exe 0x50AF26 movzx cx,
                                                   byte [esi+0xC] then
                                                   0x50AF2F mov word ptr
                                                   [edx+0xF4], cx -- 2 bytes)
        game->objectArray.ReleaseDeny(m_targetId, THREAD_ASYNCH, INFINITE);
    }

The c50a360 (SetTrigger::Run) shape with the SpawnPtActivate payload.  Two
differences the sets pin down: the type guard here is an EQUALITY test on
the byte return (cmp al,0x20), not SetTrigger::Run's (eax & 1) mask -- so
set2 drives type 0x21, which a (type & 0x20) body would wrongly accept --
and the payload is a WORD write at obj+0xF4 instead of a virtual call.
Ours resolves the same target: m_spawningObject at CGameSpawning+0x6E
(CGameSpawning.h:21) + m_activated WORD at +0x86 (FileFormat.h:203) =
0xF4.  The found object is the planted fake (obj -> vt -> STUB_PAGE+
GT_VSTUB, c508d30 idiom; slot parity enforced by firing), sized 0x100 so
the 0xF4 write lands inside the poison sentinel and flips per set.  this
is CMessage 0x10: m_targetId 0x4 seeded per set, m_bActivate BOOLEAN 0xC
seeded per set AFTER the poison (c50a360 lesson).
"""

import struct
from pathlib import Path

# exe side: the frozen binary's own offsets (same seeds as c50a360).  ours
# side: resolved live from the build's PDB in build() (c467a80 pattern).
CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_ARRAY_ORIG = 0x372C    # embedded object array (exe constant)
GT_VSTUB = 0x40             # GetType pocket on the shared STUB_PAGE

CASE = {
    'name': 'CMessageSpawnPtActivate::Run',
    'short': 'SpawnPtActivate::Run',
    'exe': 0x50AEC0,
    'ours': 'CMessageSpawnPtActivate::Run',
    'convention': 'thiscall',
    'this_class': 'CMessageSpawnPtActivate',
    'this_size': 0x10,                      # CMessage 0xC + BOOLEAN 0xC
    'members': ('m_targetId', 'm_bActivate'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'getdeny_orig': 0x599C70,
              'getdeny_ours': ('map',
                               '?GetDeny@CGameObjectArray@@'
                               'QAEEHEPAPAVCGameObject@@I@Z'),
              'releasedeny_orig': 0x59A010,
              'releasedeny_ours': ('map',
                                   '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z')},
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
    this = blk_alloc(0x10)
    obj = blk_alloc(0x100)                  # the "found" CGameSpawning
    vt = blk_alloc(8)                       # fake vtable: slot +4 = GetType
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)                # one base, carved per side
    objarr = game + 0x3800                  # fixed both sides
    game_side = objarr - game_array
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10, [])
    off = ctx['off'][side]
    if side == 'orig':
        assert off['m_targetId'] == 0x4
        assert off['m_bActivate'] == 0xC
    m.uc.mem_write(this + 4, b'\x99' * (0x10 - 4))   # poison the rest...
    m.set_this(off['m_targetId'], struct.pack('<i', inp['target']))   # AFTER
    m.set_this(off['m_bActivate'], bytes([inp['act']]))               # AFTER
    m.uc.mem_write(vt + 4, struct.pack('<I', STUB_PAGE + GT_VSTUB))
    m.uc.mem_write(obj, struct.pack('<I', vt))       # planted fake object
    m.uc.mem_write(obj + 0xF4, b'\x77' * 2)          # sentinel at the write
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    m.add_stub({'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
                'addr': addrs['getdeny_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, None, None],
                'rets': inp['deny_rets'],
                # lockstep: one &pSpawning store per GetDeny call
                'rets_writes': [[(2, [obj])] for _ in inp['deny_rets']]})
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['releasedeny_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None]})
    m.add_stub({'name': 'CGameObject::GetObjectType (vcall)', 'kind': 'code',
                'addr': STUB_PAGE + GT_VSTUB, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'rets': [inp['type']]})
    return m


SETS = {
    # SUCCESS first try, TYPE_SPAWNING: write m_activated=1, ReleaseDeny
    'set1-spawning-fire': dict(target=0x1234, deny_rets=[0], type=0x20,
                               act=1),
    # type 0x21: the guard is EQUALITY (cmp al,0x20), so no write -- but
    # ReleaseDeny STILL fires (outside the type guard on both sides)
    'set2-not-spawning': dict(target=0x1234, deny_rets=[0], type=0x21,
                              act=1),
    # DENIED then SUCCESS: the deny loop retries (two GetDeny calls)
    'set3-denied-retry': dict(target=0x4321, deny_rets=[5, 0], type=0x20,
                              act=0),
    # act 0xFF: movzx'd to a WORD -- bytes 0xF4=FF 0xF5=00 on both sides
    'set4-act-ff': dict(target=0x5678, deny_rets=[0], type=0x20, act=0xFF),
    # rc 3 (not SHARED/DENIED/SUCCESS): early arm -- no vcall, no write,
    # no ReleaseDeny
    'set5-no-success': dict(target=0x9876, deny_rets=[3], type=0x20, act=1),
}
