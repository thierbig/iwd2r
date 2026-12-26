"""0x59BB90 CGameRemoteObjectArray::RemovePlayer(LONG removedPlayerID) -> BOOL,
differential emu.

Full-bucket sweep for a leaving remote player: for every bucket walk the
0x10-entry chain (entry+0 remotePlayerID == arg selects the node,
entry+8 localObjectID is the object-array handle, entry+0xC pNext);
on a match CGameObjectArray::GetDeny(hObject, THREAD_ASYNCH, &pObject,
INFINITE) fetches the object (SHARED/DENIED status -> retry the call,
anything but SUCCESS -> UtilAssert arm, undriven).  A sprite object
(GetObjectType() == TYPE_SPRITE through vtable slot +4) with
[obj+0x70F2] == 1 gets a 14-byte CMessage101(FALSE, GetId(), GetId(),
TRUE) broadcast through CMessageHandler::AddMessage(msg, FALSE) on the
chitin+0x4980 embedded handler (operator new failure degrades to
AddMessage(0, 0)).  EVERY matched entry is released
(ReleaseDeny(hObject, THREAD_ASYNCH, INFINITE)), and when the OBJECT's
remotePlayerID (obj+0x62) equals the arg, ChangeControl(remotePlayerID,
remoteObjectID, g_pChitin->cNetwork.m_idLocalPlayer (chitin+0x104C),
localObjectID, FALSE) retargets local control.  Always returns TRUE.

Fixture (per side, deterministic blk order): this 8 bytes (m_pArray
at +0, m_nArraySize at +4 -- exe frozen, ours from the build PDB via
layout), an 8-slot bucket pointer array, 0x10 list entries, a ~0x7100
CGameObject blob (vtable slot +4 -> GetObjectType stub; ids planted at
each side's own offsets: exe frozen 0x5C/0x62/0x66, ours PDB live),
and a chitin region OUTSIDE the blk area at a fixed VA (0x12100000)
planted per side so ours' REAL accessors (GetObjectGame ->
GetObjectArray, GetMessageHandler) land on the exe's inlined
chitin+0x1C54 / game+0x372C / chitin+0x4980 receivers: ours' chitin
pointer carries pad_c = 0x4980 - ours m_cMessageHandler offset and the
game pointer the c431140 pad = 0x372C - ours m_cObjectArray offset
(the game pointer itself is never dereferenced on either side).
Paired stubs: GetDeny (delivers the object pointer into the &ppObj
stack slot, writes slot 2; ours loads THREAD_ASYNCH through a dirty
ECX so raw arg 1 is masked 0xFF, the &out stack address is masked 0),
ReleaseDeny, ChangeControl, AddMessage, operator new (bump_new, rets
[0] for the null set), CGameObject::GetObjectType (vtable slot +4,
rets [0x50] for the non-sprite set).  Ours' statics SUCCESS/SHARED/
DENIED/THREAD_ASYNCH/TYPE_SPRITE are planted with the exe's literal
compare values (0/4/5/0/0x31 -- the exe compares literals, ours reads
the statics).  The tiny accessors GetObjectGame / GetObjectArray /
GetMessageHandler / GetId and the CMessage101 ctor run as REAL ours
code with no stub -- the exe inlines them (c431140 no-stub-events
waiver); the ctor writes exactly the exe's inline set (vtable [zapped
by vptr_norm], ids +4/+8, bytes +0xC/+0xD).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameRemoteObjectArray::RemovePlayer',
    'short': 'RemovePlayer(LONG removedPlayerID) -> BOOL',
    'exe': 0x59BB90,
    'ours': ('map', '?RemovePlayer@CGameRemoteObjectArray@@QAEHI@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameRemoteObjectArray',
    'this_size': 8,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    # ours' real CMessage101 ctor stores the base CMessage vftable
    # before the derived one; the exe's inline build stores only the
    # final vftable -- zap image-range heap vptr stores on both sides
    'vptr_norm': True,
    'extra': {
        'gd_orig': 0x599C70,
        'gd_ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rd_orig': 0x59A010,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'cc_orig': 0x59B350,
        'cc_ours': ('map', '?ChangeControl@CGameRemoteObjectArray@@QAEHIHIHE@Z'),
        'am_orig': 0x4F7500,
        'am_ours': ('map', '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'),
        'nw_orig': 0x7FC95B,
        'nw_ours': ('map', '??2@YAPAXI@Z'),
        'gto_orig': 0x45B680,
        'gto_ours': ('map', '?GetObjectType@CGameObject@@UAEEXZ'),
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbchitin_orig': 0x8CF6DC,
        'gbchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'shr_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'den_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
        'tsp_ours': ('map', '?TYPE_SPRITE@CGameObject@@2EB'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    # The chitin lives OUTSIDE the 32KB blk area at a fixed VA (free
    # window between the machine's blk region and RET_MAGIC) so the two
    # planted cells stay mapped while the blk bump stays small enough
    # for the 0x7100 object blob.  Both sides map the SAME VA; the exe
    # pointer is the unshifted base and ours' carries the handler pad.
    CH_BASE = 0x12100000
    # game pointer: never dereferenced (exe inlines GetObjectArray as a
    # lea, ours' real GetObjectArray is the same accessor, c431140), so
    # a fixed VA inside the chitin region suffices; ours' planted value
    # carries the c431140 pad so ours' real GetObjectArray still lands
    # on the exe's inlined game+0x372C receiver
    GE = CH_BASE + 0x1F00

    if side == 'orig':
        arr_off, size_off = 0, 4
        mid_off, rid_off, oid_off = 0x5C, 0x62, 0x66
        ch_game, ch_handler = 0x1C54, 0x4980
        cgarr_off = 0x372C
        ch_ptr = CH_BASE        # exe reads its cells at CH_BASE + frozen offsets
        game_ptr = GE
        ch_sz = 0x2000
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        cg = layout.our_offsets(pdb, 'CGameRemoteObjectArray')
        arr_off = cg['m_pArray'][0]
        size_off = cg['m_nArraySize'][0]
        go = layout.our_offsets(pdb, 'CGameObject')
        mid_off = go['m_id'][0]
        rid_off = go['m_remotePlayerID'][0]
        oid_off = go['m_remoteObjectID'][0]
        cb = layout.our_offsets(pdb, 'CBaldurChitin')
        ch_game = cb['m_pObjectGame'][0]
        ch_handler = cb['m_cMessageHandler'][0]
        cgarr_off = layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
        # ours' chitin pointer is shifted so its REAL GetMessageHandler
        # (lea [ecx + ch_handler]) returns the exe's inlined
        # chitin+0x4980 receiver -- the exe pointer is the UNSHIFTED
        # region base, so the AddMessage raw receiver compares equal
        pad_c = 0x4980 - ch_handler
        ch_ptr = CH_BASE + pad_c
        game_ptr = GE + (0x372C - cgarr_off)
        ch_sz = 0x2000 + max(0, pad_c)
    ch_lid = 0x104C     # frozen in BOTH compiled bodies: [chitin+0x104C]

    this = blk_alloc(8)
    buck = blk_alloc(4 * 8)
    e0 = blk_alloc(0x10)
    e1 = blk_alloc(0x10)
    spr = blk_alloc(0x7100)
    vt = blk_alloc(8)
    cell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, 8,
                [('nid', cell, 4, 'val')])
    m.uc.mem_map(CH_BASE, ch_sz)
    m.uc.mem_write(this + arr_off, pack('<I', buck))
    m.uc.mem_write(this + size_off, pack('<H', inp['size']))
    m.uc.mem_write(cell, pack('<I', inp['nid']))

    # object blob: vtable slot +4 -> GetObjectType stub; ids planted at
    # each side's own offsets (exe frozen 0x5C/0x62/0x66, ours PDB live)
    m.uc.mem_write(spr, pack('<I', vt))
    m.uc.mem_write(vt + 4, pack('<I', addrs['gto_' + side]))
    m.uc.mem_write(spr + rid_off, pack('<I', inp['orid']))
    m.uc.mem_write(spr + oid_off, pack('<I', inp['ooid']))
    m.uc.mem_write(spr + mid_off, pack('<I', inp['omid']))
    m.uc.mem_write(spr + 0x70F2, pack('<I', inp['fld']))

    # chitin plants: game pointer, local-player id, both g_p globals
    m.uc.mem_write(ch_ptr + ch_game, pack('<I', game_ptr))
    m.uc.mem_write(ch_ptr + ch_lid, pack('<I', 0x53E1D))
    m.uc.mem_write(addrs['gchitin_' + side], pack('<I', ch_ptr))
    m.uc.mem_write(addrs['gbchitin_' + side], pack('<I', ch_ptr))

    # ours' status/type statics with the exe's literal compare values
    if side == 'ours':
        m.uc.mem_write(addrs['suc_ours'], b'\x00')
        m.uc.mem_write(addrs['shr_ours'], b'\x04')
        m.uc.mem_write(addrs['den_ours'], b'\x05')
        m.uc.mem_write(addrs['ta_ours'], b'\x00')
        m.uc.mem_write(addrs['tsp_ours'], b'\x31')

    gd = {'name': 'gd', 'kind': 'code',
          'addr': addrs['gd_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          'arg_masks': [None, None, 0xFF, 0, None],
          'default': {'writes': [(2, [spr])], 'ret': 0}}
    if inp.get('gd'):
        gd['rets'] = list(inp['gd'])
    m.add_stub(gd)

    m.add_stub({'name': 'rd', 'kind': 'code',
                'addr': addrs['rd_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0}})

    m.add_stub({'name': 'cc', 'kind': 'code',
                'addr': addrs['cc_' + side], 'conv': 'thiscall',
                'nargs': 5, 'pop': 20, 'default': {'ret': 1}})

    m.add_stub({'name': 'am', 'kind': 'code',
                'addr': addrs['am_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 1}})

    nw = {'name': 'nw', 'kind': 'code',
          'addr': addrs['nw_' + side], 'conv': 'cdecl',
          'nargs': 1, 'pop': 0, 'action': 'bump_new', 'default': {}}
    if inp.get('nw_null'):
        nw['rets'] = [0]
    m.add_stub(nw)

    gto = {'name': 'gto', 'kind': 'code',
           'addr': addrs['gto_' + side], 'conv': 'thiscall',
           'nargs': 0, 'pop': 0, 'arg_masks': [None],
           'default': {'ret': 0x31}}
    if inp.get('got') is not None:
        gto['rets'] = [inp['got']]
    m.add_stub(gto)

    def entry(a, rid, loid, nxt):
        m.uc.mem_write(a, pack('<IIII', rid, 0x00020001, loid, nxt))

    topo = inp['topo']
    if topo == 'match1':                # single head node matches
        m.uc.mem_write(buck, pack('<I', e0))
        entry(e0, inp['erid'], 0x22, 0)
    elif topo == 'miss':                # no entry matches anywhere
        m.uc.mem_write(buck, pack('<I', e0))
        entry(e0, 0x77, 0x22, 0)
    elif topo == 'chain2':              # first node misses, second matches
        m.uc.mem_write(buck, pack('<I', e0))
        entry(e0, 0x77, 0x21, e1)
        entry(e1, inp['erid'], 0x22, 0)
    # topo 'none': every bucket NULL
    return m


W = dict(nid=0x11, erid=0x11, orid=0x11, ooid=0x33, omid=0x44,
         fld=1, size=3, topo='match1')

SETS = {
    # matched entry, sprite object, field==1, object rid == arg:
    # GetDeny -> GetObjectType -> new -> AddMessage -> ReleaseDeny
    # -> ChangeControl(obj rid, obj oid, lid, hObject, FALSE)
    'rm-sprite-full': dict(W),
    # entry matches but the OBJECT's remotePlayerID differs: the
    # message is still sent, ChangeControl is suppressed by the gate
    'rm-obj-rid-diff': dict(W, orid=0x99),
    # field_70F2 != 1: no message, still Released and ChangeControl'd
    'rm-field-zero': dict(W, fld=0),
    # GetObjectType returns 0x50 (not TYPE_SPRITE): no message
    'rm-non-sprite': dict(W, got=0x50),
    # GetDeny returns SHARED then SUCCESS: retry loop drives it twice
    'rm-deny-shared-retry': dict(W, gd=[4, 0]),
    # GetDeny returns DENIED then SUCCESS
    'rm-deny-denied-retry': dict(W, gd=[5, 0]),
    # operator new fails: AddMessage(0, 0) both sides, rest unchanged
    'rm-new-null': dict(W, nw_null=True),
    # chain of two, first entry's remotePlayerID differs: the walk
    # reaches the second node via pNext, which matches
    'rm-chain-second-match': dict(W, topo='chain2'),
    # no entry matches: full sweep, no stub events, TRUE
    'rm-bucket-miss': dict(W, topo='miss'),
    # m_nArraySize 0: immediate TRUE before any bucket read
    'rm-empty': dict(W, topo='none', size=0),
}
