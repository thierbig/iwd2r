"""0x766730 CObjectMarker::AddToArea(CGameArea* pNewArea,
const CPoint& pos, LONG posZ, BYTE listType), emulated against our port of
the same method (src/CObjectMarker.cpp CObjectMarker::AddToArea).

Shape (exe 0x766730..0x76677B, ours at
?AddToArea@CObjectMarker@@UAEXPAVCGameArea@@ABVCPoint@@HE@Z 0x6B0EB0):
walk chitin -> game -> array, register this marker with
CGameObjectArray::Add(&m_id, this, INFINITE), and when the returned
status byte equals the SUCCESS byte static, forward the four arguments to
the base CGameObject::AddToArea; on any other status skip the base call.
void thiscall, callee pops the four stack args (ret 0x10 both sides).

Waivers, all listing-verified (exe listing / ours-6b0eb0 listing):
1.  Accessor chain: the exe inlines both hops (mov eax,ds:0x8CF6DC;
    mov eax,[eax+0x1C54]; lea ecx,[eax+0x372C]); ours makes two real
    out-of-line calls (CBaldurChitin::GetObjectGame 0x48D420 =
    `mov eax,[ecx+0x1C54]; ret`, CInfGame::GetObjectArray 0x639290 =
    `lea eax,[ecx+0x372C]; ret`, via ILTs 0x40C8C9 / 0x409232) over
    planted memory.  The offsets are identical on both sides, so the
    planted chitin blob spans +0x1C54 (exe frozen literal, ours live
    PDB offset) and the game token blob carries
    game_pad = 0x372C - live m_cObjectArray (computes 0), putting ours'
    real accessor chain on the same receiver game+0x372C the exe
    computes inline (c405a10 waiver 2 class).  No stub events on the
    accessor hops.
2.  Add seam: stubbed name-matched both sides (exe 0x59A0F0, ours
    ?Add@CGameObjectArray@@QAEEPAHPAVCGameObject@@I@Z 0x59B7D0 via ILT
    0x416E5F), thiscall 3 stack args pop 12.  All three arguments
    compare for real: pnID is &m_id at this+0x5C on BOTH sides (exe
    lea ecx,[esi+0x5C] at 0x766744; ours lea edx,[esi+0x5C] at
    0x6B0ECB), pObj is this, ta is the INFINITE literal 0xFFFFFFFF
    (exe push at 0x76673E, ours push at 0x6B0EC8).  The stub delivers
    the new id 0x1234 through 'writes' into [pnID] on each side; the
    SUCCESS byte static (exe ds:0x85186C, ours ds:0xC58AF4) is seeded 0
    on both sides so the default ret 0 takes the success arm; the
    'add-fail' set returns DENIED = 5 to drive the skip arm.
3.  Base call seam: CGameObject::AddToArea stubbed name-matched both
    sides (exe 0x4C7BE0, ours ?AddToArea@CGameObject@@UAEXPAVCGameArea@
    @ABVCPoint@@HE@Z 0x5957B0 via ILT 0x416F90), thiscall 4 stack args
    pop 16, compared for real.  All four forwarded arguments are
    fixture-identical on both sides (pNewArea/pPos are 'ref' cells at
    the same deterministic addresses, posZ/listType 'val' cells), so
    the compared call record matches without masks.  The base body
    (exe NULL-asserts pNewArea through UtilAssert 0x780C00 at 0x4C7BFC,
    then links the object into the area) is CGameObject's own row, out
    of scope here; the NULL-assert arm is undriven by design (the
    fixture never passes a NULL area).

Undriven: only the two status arms exist and both are driven
(default SUCCESS and DENIED).  Nothing else is reachable.

Fixture note: ours-side offsets (chitin m_pObjectGame, game
m_cObjectArray) are read live from the PDB via layout; nothing
hard-codes an ours-side offset.  The exe-side offsets are frozen
listing literals.
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (exe 0x766730 listing)
EXE_CHITIN_GAME = 0x1C54   # CBaldurChitin m_pObjectGame (exe inline literal)
EXE_ARRAY_OFF = 0x372C     # CInfGame m_cObjectArray (exe inline literal)
NEW_ID = 0x1234

CASE = {
    'name': 'CObjectMarker::AddToArea',
    'short': 'AddToArea registers the marker then forwards to the base',
    'exe': 0x766730,
    'ours': ('map', '?AddToArea@CObjectMarker@@UAEXPAVCGameArea@@ABVCPoint@@HE@Z'),
    'convention': 'thiscall',
    'this_class': 'CObjectMarker',
    'this_size': 0x8A,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'add_orig': 0x59A0F0,
        'add_ours': ('map', '?Add@CGameObjectArray@@QAEEPAHPAVCGameObject@@I@Z'),
        'bta_orig': 0x4C7BE0,
        'bta_ours': ('map', '?AddToArea@CGameObject@@UAEXPAVCGameArea@@ABVCPoint@@HE@Z'),
        'chitinb_orig': 0x8CF6DC,
        'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'suc_orig': 0x85186C,
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'den_orig': 0x851871,
        'den_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    # deterministic blobs, identical addresses both sides
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    game = blk_alloc(0x10)      # address-computed only (+0x372C receiver)
    chitin = blk_alloc(0x2000)  # spans chitin+0x1C54 (real deref in ours)
    area = blk_alloc(0x10)      # pNewArea cell ('ref')
    pt = blk_alloc(8)           # CPoint cell ('ref')
    pz = blk_alloc(4)           # posZ cell ('val')
    lt = blk_alloc(4)           # listType cell ('val')
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('pNewArea', area, 4, 'ref'), ('pos', pt, 8, 'ref'),
                 ('posZ', pz, 4, 'val'), ('listType', lt, 4, 'val')])

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ch_game = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_pad = EXE_ARRAY_OFF - \
            layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
    else:
        ch_game = EXE_CHITIN_GAME
        game_pad = 0

    # chitin -> game chain; ours' real GetObjectGame/GetObjectArray land
    # on the exe's inlined game+0x372C receiver (waiver 1)
    m.uc.mem_write(addrs['chitinb_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + ch_game, pack('<I', game + game_pad))

    # CPoint payload and scalar args (values identical both sides)
    m.uc.mem_write(pt, pack('<ii', 0x2A, 0x3B))
    m.uc.mem_write(pz, pack('<i', 0x10))
    m.uc.mem_write(lt, pack('<I', inp['listType']))

    # status byte statics the caller reloads after the Add call
    for nm, val in (('suc', 0), ('den', 5)):
        m.uc.mem_write(addrs[nm + '_' + side], bytes([val]))

    # pnID at this+0x5C, pObj this, ta 0xFFFFFFFF -- all identical both
    # sides; deliver the id via 'writes' (waiver 2)
    add = {'name': 'CGameObjectArray::Add', 'kind': 'code',
           'addr': addrs['add_' + side], 'conv': 'thiscall',
           'nargs': 3, 'pop': 12,
           'default': {'writes': [(0, [NEW_ID])], 'ret': 0}}
    if inp['add'] != 'ok':
        add['rets'] = list(inp['add'])
    m.add_stub(add)

    m.add_stub({'name': 'CGameObject::AddToArea', 'kind': 'code',
                'addr': addrs['bta_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'default': {'ret': 0}})
    return m


W = dict(listType=6, add='ok')

SETS = {
    # SUCCESS: register, then forward the four args to the base
    'add-ok': dict(W),
    # DENIED: not SUCCESS -> base call skipped, m_id still written
    'add-fail': dict(W, add=[5]),
}
