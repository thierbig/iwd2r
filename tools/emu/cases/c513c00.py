"""0x513C00 CMessageSetProtagonist::Run().

exe (docs/evidence/513C00.md): retry loop over
g_pBaldurChitin[0x8cf6dc]->m_pObjectGame[+0x1c54]->objectArray[+0x372c]:
GetDeny(m_targetId, 0, &pObject, -1) with the deny-style retry
(rc == SHARED / DENIED -> retry, rc != SUCCESS -> straight out, NO
ReleaseDeny).  On SUCCESS: pObject->vtable[+4] GetObjectType,
`cmp al, 0x31` (TYPE_SPRITE immediate); sprite arm: direct
`call 0x5bfe10` (CInfGame::SetProtagonist, one arg = this+0xC m_nId);
then ReleaseDeny on the way out -- including for the non-sprite arm
(the release sits inside the SUCCESS block, outside the type check).

c5139b0 shape (CMessage92::Run): the deny seam -- GetDeny /
ReleaseDeny exactly as there -- plus the sprite arm landing in
CInfGame::SetProtagonist.  The SetProtagonist receiver is the game
block, which sits at game_shift on ours, so its receiver slot is
masked (0) and the LONG stack arg m_nId is compared by VALUE.
GetObjectType dispatches through the planted fake sprite vtable slot
+4 (both sides).  The rc byte values (SUCCESS=0, SHARED=4, DENIED=5,
THREAD_ASYNCH=0) are read out of each loaded image at build time;
ours' TYPE_SPRITE global must hold the same 0x31 the exe compares as
an immediate.

Returns 'void' -- `virtual void Run()`: EAX is not part of the
contract.
"""

import struct
from pathlib import Path

import layout

# exe call sites / data (docs/evidence/513C00.md)
EXE_GBPBC = 0x8CF6DC         # g_pBaldurChitin variable
EXE_POG = 0x1C54             # CBaldurChitin::m_pObjectGame offset
EXE_OBJARRAY = 0x372C        # CInfGame objectArray (inline lea)
EXE_GETDENY = 0x599C70       # direct call
EXE_RELEASEDENY = 0x59A010   # direct call
EXE_SETPROT = 0x5BFE10       # CInfGame::SetProtagonist direct
# exe const rc table (.rdata bytes, read live in build) -- the same
# table c5140d0 pins: SUCCESS / SHARED / DENIED / THREAD_ASYNCH
EXE_RC = {'SUCCESS': 0x85186C, 'SHARED': 0x851870, 'DENIED': 0x851871,
          'THREAD_ASYNCH': 0x851873}
RC_FAIL = 0x42               # neither SUCCESS/SHARED/DENIED -> no ReleaseDeny
V_GETTYPE = 0x4              # CGameObject vtable slot (both sides)
FAKE_VT = 0x100              # fake vtable pocket inside this, past our_end
CHITIN_SZ = 0x1C60           # CBaldurChitin (m_pObjectGame at 0x1c54)
GAME_SZ = 0x4B50             # CInfGame (objectArray inside)

CASE = {
    'name': 'CMessageSetProtagonist::Run',
    'short': 'MessageSetProtagonist::Run',
    'exe': 0x513C00,
    'ours': ('map', '?Run@CMessageSetProtagonist@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageSetProtagonist',
    'this_size': 0x200,
    'field_mapped': True,
    'members': ('m_targetId', 'm_nId'),
    'returns': 'void',
    'extra': {
        'pbc_orig': EXE_GBPBC,
        'pbc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'rc_suc_orig': EXE_RC['SUCCESS'],
        'rc_suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'rc_shr_orig': EXE_RC['SHARED'],
        'rc_shr_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'rc_den_orig': EXE_RC['DENIED'],
        'rc_den_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'rc_thr_orig': EXE_RC['THREAD_ASYNCH'],
        'rc_thr_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
        # exe has no TYPE_SPRITE global (`cmp al, 0x31` immediate)
        'rc_typ_ours': ('map', '?TYPE_SPRITE@CGameObject@@2EB'),
        'gd_orig': EXE_GETDENY,
        'gd_ours': ('map',
                    '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rd_orig': EXE_RELEASEDENY,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'sp_orig': EXE_SETPROT,
        'sp_ours': ('map', '?SetProtagonist@CInfGame@@QAEXH@Z'),
    },
}

W = dict(tgt=0x1234, nId=0x51,
         rcs=('SHARED', 'DENIED', 'SUCCESS'), type=0x31)

SETS = {
    # full retry loop: SHARED + DENIED then SUCCESS, sprite path to the end
    'retry-loop': dict(W),
    # SUCCESS but the object is no sprite: SetProtagonist skipped,
    # ReleaseDeny still runs (the flip proof: GetObjectType ret drives
    # the arm)
    'success-nonsprite': dict(W, rcs=('SUCCESS',), type=0x2F),
    # a non-success rc on the first GetDeny: straight out, NO ReleaseDeny
    'fail-no-release': dict(W, rcs=(RC_FAIL,)),
    # one retry then through; different ids and m_nId bytes
    'fields-varied': dict(W, rcs=('DENIED', 'SUCCESS'),
                          tgt=0x7F, nId=-2),
}


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc)
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(CHITIN_SZ)
    game = blk_alloc(GAME_SZ)
    sprite = blk_alloc(0x30)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    off = ctx['off'][side]
    if side == 'orig':
        # the exe listing reads these offsets inline
        assert off['m_targetId'] == 4
        assert off['m_nId'] == 0xC
        assert EXE_POG == 0x1C54 and EXE_OBJARRAY == 0x372C
    assert (ctx.get('our_end') or 0) <= FAKE_VT
    assert FAKE_VT + V_GETTYPE + 4 <= size

    # message state: the two members Run reads
    m.set_this(off['m_targetId'], pack('<i', inp['tgt']))
    m.set_this(off['m_nId'], pack('<i', inp['nId']))

    # chitin -> game seam (c5140d0 pattern), per-side live offset
    pdb = Path(pe.path).with_suffix('.pdb')
    pog = EXE_POG if side == 'orig' else \
        layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
    assert pog < CHITIN_SZ
    m.uc.mem_write(addrs['pbc_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + pog, pack('<I', game))

    # the sprite GetDeny will hand back: vptr -> the fake table inside
    # this, slot +4 GetObjectType -- BOTH sides dispatch through it
    m.uc.mem_write(sprite, pack('<I', this + FAKE_VT))
    m.uc.mem_write(this + FAKE_VT + V_GETTYPE, pack('<I', STUB_PAGE + V_GETTYPE))

    # rc bytes live out of each image; TYPE_SPRITE: exe compares the
    # immediate 0x31, ours a global that must hold the same byte
    rc = {k: m.uc.mem_read(addrs['rc_' + sfx + '_' + side], 1)[0]
          for k, sfx in (('SUCCESS', 'suc'), ('SHARED', 'shr'),
                         ('DENIED', 'den'), ('THREAD_ASYNCH', 'thr'))}
    if side == 'ours':
        assert m.uc.mem_read(addrs['rc_typ_ours'], 1)[0] == 0x31
    rcs = list(inp['rcs'])
    rets = [rc.get(r, r) if isinstance(r, str) else r for r in rcs]
    rets_writes = [[(2, [sprite])] if r == 'SUCCESS' else [] for r in rcs]
    if side == 'orig':
        assert rc['SUCCESS'] == 0 and rc['SHARED'] == 4 and rc['DENIED'] == 5 \
            and rc['THREAD_ASYNCH'] == 0

    # the object-array seam: receivers masked (exe leas game+0x372c, ours
    # its embedded array through the real getter); scripted per-call rc
    # sequence drives the retry loop, the SUCCESS call writes *out
    m.add_stub({'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
                'addr': addrs['gd_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [0, None, 0, None, None],
                'rets': rets, 'rets_writes': rets_writes})
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['rd_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, None, None],
                'default': {'ret': 0}})
    # sprite dispatch through the planted table; receiver raw (sprite)
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': STUB_PAGE + V_GETTYPE, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'rets': [inp['type']]})
    # the protagonist arm: receiver = game block (differs across sides ->
    # masked), one LONG stack arg = m_nId, compared by VALUE
    m.add_stub({'name': 'CInfGame::SetProtagonist', 'kind': 'code',
                'addr': addrs['sp_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [0, None], 'default': {'ret': 0}})
    return m
