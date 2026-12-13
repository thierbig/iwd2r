"""0x431140 CBaldurMessage::SendObjectControlStatus(int nObject),
emulated against our port of the same method
(src/CBaldurMessage.cpp CBaldurMessage::SendObjectControlStatus).

Shape (exe 0x431140..0x4313d6, scratch listing exe-431140.txt; ours at
?SendObjectControlStatus@CBaldurMessage@@QAEHH@Z): remote destroy
notification.  Bail FALSE unless the CNetwork session is open, we are
the host, and the game is not being destroyed; GetShare the object id
(retry while SHARED/DENIED, bail when not SUCCESS), stash
(remotePlayerID, remoteObjectID) into the control static buffer,
ReleaseShare, then -- unless the object's type is TYPE_TEXT -- copy the
empty CString into a local and CNetwork::SendSpecificMessage it to all
players (guaranteed, subtype 0x44, type 0x4F, buffer, 8 bytes).  Then,
unless the id is the local player's: GetDeny the id (same retry loop),
set this->m_bInOnObjectDelete, and either RemoveFromArea (object has an
area) or CGameObjectArray::Delete + the deleting dtor, clear the flag
and ReleaseDeny.  Returns TRUE/FALSE in EAX.

Waivers, all listing-verified (exe-431140.txt / ours-6a12d0.txt):
1.  Control static buffer: the exe stores (rid, oid) into its
    STATICBUFFER 0x8D8FE4 ([0x8ABE0C] >= 8 with the real image value
    0x4000, so the operator-new arm at 0x431231..0x43123b is dead and
    that address range is only reached through the vtable calls --
    waiver 6); ours stores into its own ?STATICBUFFER@@3PAEA.  The
    CASE['image'] watch compares the 8 written bytes (rid, oid) for
    real; the run-time store addresses differ per side, which is the
    documented image-write verdict ceiling (those sets land
    EQUAL(state) and only the image lane compares the bytes).
2.  Gate accessors: the exe inlines the CNetwork flag reads
    ([chitin+0x1032] session-open, [chitin+0x1033] hosting -- 0x952 +
    the CNetwork members) and the destroy byte ([game+0x1B93]); ours
    calls its real GetSessionOpen / GetSessionHosting accessors over
    chitin+0x952 (live CNetwork m_bConnectionEstablished / m_bIsHost
    offsets, landing on the same chitin+0x1032/+0x1033 bytes) and reads
    the destroy byte at the live CInfGame m_bInDestroyGame offset
    through its real GetObjectGame / GetObjectArray chain -- the CInfGame
    pointer carries game_pad = 0x372C minus the live m_cObjectArray
    offset so both sides' object-array receivers land on game+0x372C
    (c405a10 class).  No stub events for any of them.
3.  Local-player id: read at the frozen literal chitin+0x104C in BOTH
    sides' compiled listings (exe 0x4312d1, ours 0x6a141f) -- planted
    from the shared inp['lid'].
4.  Object field offsets: the exe reads the remote player id at 0x62,
    the remote object id at 0x66 and m_pArea at 0x12; ours the live
    CGameObject m_remotePlayerID / m_remoteObjectID / m_pArea.  One
    shared object blob is planted at both offset pairs; the reads are
    not compared -- the delivered pointer and the stored buffer bytes
    are.
5.  GetShare / GetDeny seam: the THREAD_ASYNCH byte slot is masked 0xFF
    (ours loads cl from THREAD_ASYNCH over a dirty ECX in three call
    sites and movzx in the fourth; the exe zeroes the register first);
    the &ppObj slots are masked 0 -- the exe reuses the nObject arg
    slot for both, ours uses the local [ebp-0x10] -- and the stub
    delivers the object pointer INTO that slot via 'writes'; the
    CGameObjectArray receiver game+0x372C is identical both sides and
    compared for real.  A NULL hand-back is NOT driven: both sides
    deref the object for the area read (exe 0x43133f [ecx+0x12], ours
    0x6a146e [ecx+0x14]) before any NULL test, so it faults on both
    sides identically; the post-Delete NULL test (exe 0x431386, ours
    0x6a1499) re-reads that same proven non-NULL pointer and is dead
    code on both sides.
6.  vtable dispatch: both sides call GetObjectType (slot 1), the
    deleting dtor (slot 0) and RemoveFromArea (slot 18) through the
    planted vtable; the exe's slots point at the dead-code pocket
    inside 0x431140 itself (0x431231 / 0x431233 / 0x431238), ours' at
    the real functions; the stubs are name-matched so the calls compare.
7.  CString arity: the exe constructs the message CString with the COPY
    ctor 0x7FCC88 from its empty-string static 0x8C5CF8 (1 arg, pop 4);
    ours default-constructs into the reused nObject arg slot [ebp+8]
    (0 args, pop 0).  Both stubs are inline_ok=True so the arity
    mismatch never reaches the compare; neither ctor's writes escape
    the stack frame (exe slot at S0-0x14, ours [ebp+8]) and neither
    side re-reads the reused arg slot (ours waiver 9).
8.  Message constants: the exe loads the subtype/type from rdata bytes
    0x84CF9D / 0x84CF98 (real image values 0x44 / 0x4F) and ORs the
    flags statics 0x85E664 | 0x85E660 (512 | 256); ours compiles the
    same constants as literals and reads its own flags statics.  The
    SendSpecificMessage event compares the composed values (flags 768,
    type 0x4F, subtype 0x44, len 8) for real; only the CString-pointer
    arg (stack slot, differs per frame) and the buffer arg (per-side
    image address, waiver 1) are masked.
9.  Ours' arg-slot reuse: ours constructs the CString in the nObject
    arg slot [ebp+8] after its last read of the argument -- the stubbed
    ctor writes nothing, nothing re-reads the slot, so the reuse is
    inert.

Fixture note: ours-side offsets (CGameObject ids/area, CInfGame
m_bInDestroyGame / m_cObjectArray, CBaldurChitin m_pObjectGame, CNetwork
flag bytes) are read live from the PDB via layout; nothing hard-codes an
ours-side offset.  The exe-side offsets are frozen listing literals.

Undriven: nothing reachable is left out -- all three gates, the share
and deny retry loops (bounded by rets exhausting to SUCCESS), the send
path, the TYPE_TEXT skip-send, the local-player short-circuit, both
delete arms and the RemoveFromArea arm are driven.  The only excluded
scenario is the NULL object hand-back from GetShare/GetDeny: both
sides fault identically on the area deref before any guard (waiver 5).
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (scratch exe-431140.txt)
EXE_DESTROY = 0x1B93      # CInfGame m_bInDestroyGame, read inline
EXE_CHITIN_GAME = 0x1C54  # CBaldurChitin m_pObjectGame
EXE_ARRAY_OFF = 0x372C    # CInfGame m_cObjectArray (receiver arithmetic)
EXE_SPRITE_AREA = 0x12
EXE_SPRITE_RID = 0x62
EXE_SPRITE_OID = 0x66
EXE_NET = 0x952           # CBaldurChitin -> embedded CNetwork
EXE_NET_OPEN = 0x6E0      # CNetwork m_bConnectionEstablished (byte)
EXE_NET_HOST = 0x6E1      # CNetwork m_bIsHost (byte)
EXE_LID = 0x104C          # CBaldurChitin local player id
EXE_STATIC_BUF = 0x8D8FE4

CASE = {
    'name': 'CBaldurMessage::SendObjectControlStatus',
    'short': 'remote destroy notification: share the object, stash '
             '(rid, oid) in the control static buffer, send the message, '
             'then deny + delete/RemoveFromArea',
    'exe': 0x431140,
    'ours': ('map', '?SendObjectControlStatus@CBaldurMessage@@QAEHH@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',       # BOOL: 1 TRUE / 0 FALSE
    'image': [{'name': 'ctrlbuf', 'orig': EXE_STATIC_BUF,
               'ours': ('map', '?STATICBUFFER@@3PAEA'), 'size': 8}],
    'extra': {
        'gs_orig': 0x599A50,
        'gs_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'gd_orig': 0x599C70,
        'gd_ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rd_orig': 0x59A010,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'del_orig': 0x59A530,
        'del_ours': ('map', '?Delete@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'ssm_orig': 0x7A84F0,
        'ssm_ours': ('map', '?SendSpecificMessage@CNetwork@@QAEEABVCString@@IEEPAXI@Z'),
        # the exe's GetObjectType / deleting-dtor / RemoveFromArea calls
        # are vtable-dispatched; its slots point into the dead-code pocket
        # inside 0x431140 itself (the never-taken operator-new arm), ours'
        # at the real functions (waiver 6)
        'got_orig': 0x431231,
        'got_ours': ('map', '?GetObjectType@CGameObject@@UAEEXZ'),
        'sdd_orig': 0x431233,
        'sdd_ours': ('map', '??_ECGameObject@@UAEPAXI@Z'),
        'rfa_orig': 0x431238,
        'rfa_ours': ('map', '?RemoveFromArea@CGameObject@@UAEXXZ'),
        # exe copy ctor from the empty-string static vs ours default ctor
        # (waiver 7); both inline_ok
        'cto_orig': 0x7FCC88,
        'cto_ours': ('map', '??0CString@@QAE@XZ'),
        'ctd_orig': 0x7FCC1A,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
        'chitin_orig': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'chitinb_orig': 0x8CF6DC,
        'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'sb_orig': EXE_STATIC_BUF,
        'sb_ours': ('map', '?STATICBUFFER@@3PAEA'),
        'suc_orig': 0x85186C,
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'shr_orig': 0x851870,
        'shr_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'den_orig': 0x851871,
        'den_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'ta_orig': 0x851873,
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
        'tt_orig': 0x84C50B,
        'tt_ours': ('map', '?TYPE_TEXT@CGameObject@@2EB'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    # deterministic blobs, identical addresses both sides
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    game = blk_alloc(0x2000)    # spans the destroy byte (exe +0x1B93,
    #                             ours game_pad + m_bInDestroyGame)
    chitin = blk_alloc(0x2000)  # spans net flags 0x1032/3, lid 0x104C,
    #                             game 0x1C54 (real deref in ours)
    spr = blk_alloc(0x100)      # vtable ptr + area/rid/oid fields
    vt = blk_alloc(0x80)        # slots 0 / 1 / 18
    b_n = blk_alloc(4)          # nObject (val)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('nObject', b_n, 4, 'val')])

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        go = layout.our_offsets(pdb, 'CGameObject')
        area_rel = go['m_pArea'][0]
        rid_rel = go['m_remotePlayerID'][0]
        oid_rel = go['m_remoteObjectID'][0]
        ig = layout.our_offsets(pdb, 'CInfGame')
        destroy_rel = ig['m_bInDestroyGame'][0]
        array_rel = ig['m_cObjectArray'][0]
        game_pad = EXE_ARRAY_OFF - array_rel
        ch_game = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        net = layout.our_offsets(pdb, 'CNetwork')
        net_open = net['m_bConnectionEstablished'][0]
        net_host = net['m_bIsHost'][0]
    else:
        area_rel, rid_rel, oid_rel = EXE_SPRITE_AREA, EXE_SPRITE_RID, EXE_SPRITE_OID
        destroy_rel = EXE_DESTROY
        game_pad = 0
        ch_game = EXE_CHITIN_GAME
        net_open, net_host = EXE_NET_OPEN, EXE_NET_HOST

    # ours' game pointer carries the pad so its real GetObjectArray
    # (lea eax,[ecx+m_cObjectArray]; ret) lands on the exe's inlined
    # game+0x372C receiver (c405a10 class)
    game_ptr = game + game_pad
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    m.uc.mem_write(addrs['chitinb_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + ch_game, pack('<I', game_ptr))

    # session/destroy gates; the destroy byte is planted at BOTH sides'
    # offsets (exe game+0x1B93, ours game+pad+live offset)
    m.uc.mem_write(chitin + EXE_NET + net_open, bytes([inp['open']]))
    m.uc.mem_write(chitin + EXE_NET + net_host, bytes([inp['hosting']]))
    m.uc.mem_write(game + EXE_DESTROY, bytes([inp['destroy']]))
    m.uc.mem_write(game_ptr + destroy_rel, bytes([inp['destroy']]))
    # local player id (frozen 0x104C in both listings, waiver 3)
    m.uc.mem_write(chitin + EXE_LID, pack('<I', inp['lid']))

    # object fields planted at BOTH sides' offsets (reads not compared,
    # waiver 4)
    # m_pArea sits at exe 0x12 / ours 0x14 -- overlapping dwords, so each
    # side plants only its own (see the rid/oid note below)
    m.uc.mem_write(spr + area_rel, pack('<I', inp['area']))
    # one side's offsets only: since the #246 packing moved ours' pair to
    # 0x68/0x6C, the exe's 0x62/0x66 dword plants overlap them and the
    # later write would zero the earlier one (each side reads its own only)
    m.uc.mem_write(spr + rid_rel, pack('<I', inp['rid']))
    m.uc.mem_write(spr + oid_rel, pack('<I', inp['oid']))

    # vtable: slot 0 deleting dtor, slot 1 GetObjectType, slot 18
    # RemoveFromArea (waiver 6)
    m.uc.mem_write(spr, pack('<I', vt))
    m.uc.mem_write(vt + 0x00, pack('<I', addrs['sdd_' + side]))
    m.uc.mem_write(vt + 0x04, pack('<I', addrs['got_' + side]))
    m.uc.mem_write(vt + 0x48, pack('<I', addrs['rfa_' + side]))

    # control static buffer: 8 zero bytes so the bail sets compare equal;
    # the send sets overwrite with (rid, oid) and land EQUAL(state), the
    # image watch is the semantic compare of exactly those 8 bytes
    m.uc.mem_write(addrs['sb_' + side], bytes(8))

    # status byte constants the retry loops reload every pass
    for nm, val in (('suc', 0), ('shr', 4), ('den', 5), ('ta', 0)):
        m.uc.mem_write(addrs[nm + '_' + side], bytes([val]))
    m.uc.mem_write(addrs['tt_' + side], bytes([0x50]))

    m.uc.mem_write(b_n, pack('<I', inp['nobject'] & 0xFFFFFFFF))

    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['gs_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          # ta byte: ours full ECX after a byte mov; &ppObj: caller slot
          # differs, object delivered via writes (waiver 5)
          'arg_masks': [None, None, 0xFF, 0, None],
          'default': {'writes': [(2, [spr])], 'ret': 0}}
    if inp['gs'] != 'ok':
        gs['rets'] = list(inp['gs'])
    m.add_stub(gs)

    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})

    gdd = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
           'addr': addrs['gd_' + side], 'conv': 'thiscall',
           'nargs': 4, 'pop': 16,
           'arg_masks': [None, None, 0xFF, 0, None],
           'default': {'writes': [(2, [spr])], 'ret': 0}}
    if inp['gd'] != 'ok':
        gdd['rets'] = list(inp['gd'])
    m.add_stub(gdd)

    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['rd_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})

    d = {'name': 'CGameObjectArray::Delete', 'kind': 'code',
         'addr': addrs['del_' + side], 'conv': 'thiscall',
         'nargs': 4, 'pop': 16,
         # 4th stack arg is the literal 0 (&ppObj = NULL) on both sides
         'arg_masks': [None, None, 0xFF, None, None],
         'default': {'ret': 0}}
    if inp['delobj'] != 'ok':
        d['rets'] = list(inp['delobj'])
    m.add_stub(d)

    got = {'name': 'CGameObject::GetObjectType', 'kind': 'code',
           'addr': addrs['got_' + side], 'conv': 'thiscall',
           'nargs': 0, 'pop': 0, 'arg_masks': [None],
           'default': {'ret': 0}}
    if inp['got'] is not None:
        got['rets'] = [inp['got']]
    m.add_stub(got)

    m.add_stub({'name': 'CGameObject::`vector deleting dtor`', 'kind': 'code',
                'addr': addrs['sdd_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObject::RemoveFromArea', 'kind': 'code',
                'addr': addrs['rfa_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0}})

    m.add_stub({'name': 'CNetwork::SendSpecificMessage', 'kind': 'code',
                'addr': addrs['ssm_' + side], 'conv': 'thiscall',
                'nargs': 6, 'pop': 24,
                # &CString: stack slot differs per frame; buffer: per-side
                # image address (waivers 1/8); flags/type/subtype/len
                # compare for real
                'arg_masks': [None, 0, None, None, None, 0, None],
                'default': {'ret': 0}})

    # CString ctor/dtor differ in arity between the sides (exe copy ctor
    # from the empty-string static, ours default ctor); inline_ok so the
    # mismatch never reaches the compare (waiver 7)
    if side == 'ours':
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['cto_' + side], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': 0}, 'inline_ok': True})
    else:
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['cto_' + side], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [None, 0],
                    'default': {'ret': 0}, 'inline_ok': True})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['ctd_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0}, 'inline_ok': True})
    return m


W = dict(open=1, hosting=1, destroy=0, gs='ok', gd='ok', got=None,
         rid=0x2001, oid=0x3001, lid=0x9999, area=0x1000,
         nobject=0x41, delobj='ok')

SETS = {
    # gate bails: no share, no writes, return FALSE
    'session-closed': dict(W, open=0),
    'not-hosting': dict(W, hosting=0),
    'in-destroy': dict(W, destroy=1),
    # GetShare deny-fail: bail before the buffer write
    'share-deny-fail': dict(W, gs=[2]),
    # GetShare retry SHARED -> DENIED -> SUCCESS, then the full send +
    # deny + RemoveFromArea path
    'share-retry': dict(W, gs=[4, 5, 0]),
    'send-default': dict(W),
    # stashed id == local player id: send, then straight to TRUE
    'local-player': dict(W, lid=0x2001),
    # GetDeny retry then the normal deny tail
    'deny-retry': dict(W, gd=[4, 5, 0]),
    # GetDeny deny-fail: return FALSE after the send
    'deny-fail': dict(W, gd=[2]),
    # area NULL: Delete + deleting dtor (SUCCESS)
    'area-null-delete': dict(W, area=0, delobj=[0]),
    # area NULL: Delete fails -> dtor skipped (the tail NULL test is
    # dead code on both sides, waiver 5)
    'area-null-delete-fail': dict(W, area=0, delobj=[2]),
    # TYPE_TEXT object: send skipped (ctor/dtor/ssm absent), deny tail
    # still runs
    'text-skip-send': dict(W, got=0x50),
    'text-local': dict(W, got=0x50, lid=0x2001),
    'text-delete': dict(W, got=0x50, area=0),
}
