"""0x430720 CBaldurMessage::ObjectControlSuggestion(PLAYER_ID
playerToSuggestID, LONG localObjectID), emulated against our port of the
same method (src/CMessage.cpp CBaldurMessage::ObjectControlSuggestion).

Shape (exe 0x430720..0x43090D, scratch listing 430720.txt; ours at
?ObjectControlSuggestion@CBaldurMessage@@QAEHIH@Z 0x684d10): the suggest
half of the remote control flow -- the request half lives in
ObjectControlRequest 0x430980, which the self tail calls.  Bail 0 unless
the CNetwork session is open AND this build is hosting; GetShare the
object id (retry while SHARED/DENIED, bail 0 when not SUCCESS), read
(remotePlayerID, remoteObjectID) off the shared sprite, ReleaseShare;
if the suggested player is the local player, tail into
ObjectControlRequest(localObjectID) and return its result; bail 0 when
the suggested player is the object's remote owner; FindPlayerLocationByID
bail 0 at -1; GetPlayerName(location) into a local CString; store (rid,
oid) into the control static buffer, SendSpecificMessage(sPlayerName,
flags 0x200, type 0x4F, subtype 0x73, buffer, 8) and return 1.

Waivers, all listing-verified (430720.txt / the 0x430720 evidence doc):
1.  Control static buffer: the exe's CreateBuffer fold ([0x8ABE0C] >= 8
    with the real image value 0x4000, so the operator-new arm at
    0x430879 is dead) stores (rid, oid) into its STATICBUFFER 0x8D8FE4;
    ours compiler-folded the capacity gate and stores into its own
    ?STATICBUFFER@@3PAEA.  The CASE['image'] watch compares the 8
    written bytes for real; the store addresses differ per side, which
    is the documented image-write verdict ceiling (the send sets land
    EQUAL(state) and only the image lane compares the bytes).  The NULL
    hand-back is not driven: the exe's NULL check tests the static arm
    (never NULL) and ours' folded form has no operator-new path.
2.  Gate accessors: the exe inlines the CNetwork flag reads
    ([chitin+0x1032] session-open, [chitin+0x1033] hosting -- 0x952 +
    the CNetwork members); ours calls its real GetSessionOpen /
    GetSessionHosting accessors over chitin+0x952 (live CChitin
    cNetwork / CNetwork m_bConnectionEstablished / m_bIsHost offsets,
    drift-asserted 0x952 / 0x6E0 / 0x6E1, landing on the same
    chitin+0x1032/+0x1033 bytes).  The game pointer carries game_pad =
    0x372C minus the live m_cObjectArray offset so both sides' object
    array receivers land on game+0x372C (c431140 class); ours reaches
    it through its real GetObjectGame / GetObjectArray.  No stub events
    for any of them.  Unlike SendObjectDelete this method reads no
    destroy byte.
3.  Local-player id: read at the frozen literal chitin+0x104C in BOTH
    sides' compiled listings (exe 0x4307F5, ours the 0x952 + live
    m_idLocalPlayer fold) -- planted from the shared inp['lid'], the
    case drift-asserts ours' PDB fold against 0x104C.
4.  Object field offsets: the exe reads the remote player id at 0x62
    and the remote object id at 0x66; ours the live CGameObject
    m_remotePlayerID / m_remoteObjectID (drift-asserted -- equal today).
    One shared sprite blob is planted at the (equal) offsets; the reads
    are not compared -- the delivered pointer and the stored buffer
    bytes are.
5.  GetShare seam: the THREAD_ASYNCH byte slot is masked 0xFF (ours
    loads cl from THREAD_ASYNCH over a dirty ECX, the exe zeroes the
    register first); the &ppObj slots are masked 0 -- the exe uses a
    neighbour slot, ours the local [ebp-0x14] -- and the stub delivers
    the sprite pointer INTO that slot via 'writes'; the CGameObjectArray
    receiver game+0x372C is identical both sides and compared for real.
    A NULL hand-back is NOT driven: both sides deref the sprite for
    rid/oid before any NULL test, so it faults on both sides
    identically.
6.  FindPlayerLocationByID seam: stubbed on both sides (exe 0x7A7320);
    the (playerToSuggestID, FALSE) args compare for real and the stub's
    return drives the -1 bail AND the GetPlayerName location arg.
7.  CString arity: the exe declares the local CString with no ctor in
    its listing and GetPlayerName fills it through the reference; ours
    default-constructs it (ours-only ctor stub, inline_ok).  No
    operator= on either side (this method has no name assignment, unlike
    SendObjectDelete/DemandCharacterSlotUpdate) and no strcmp arm at
    all.  The dtor runs on every exit on both sides (inline_ok, no-op --
    the exe destroys the GetPlayerName-filled slot, ours a default slot;
    neither frees anything the compare sees).  GetPlayerName's stub
    delivers the name block pointer through the &sName slot (row-9
    form) to model its fill contract; the delivered bytes are never
    read by a compared event.
8.  Message constants: the exe loads the flags static 0x85E664 (0x200)
    and composes type 0x4F / subtype 0x73 as literals; ours compiles the
    same constants as literals and reads its own flags static.  The
    SendSpecificMessage event compares the composed values (flags 0x200,
    type 0x4F, subtype 0x73, len 8) for real; only the CString-pointer
    arg (stack slot, differs per frame) and the buffer arg (per-side
    image address, waiver 1) are masked.
9.  ObjectControlRequest tail intercepted whole (the 0x430980 row has
    its own case c430980; same precedent as c430dc0's
    SendObjectControlStatus tail): the call events compare (this,
    localObjectID) for real and the stub's return value flows to the
    function return in the self-request sets -- one set flips it to 0 to
    prove the flow.
10. Ours' arg-slot reuse: ours stashes the shared sprite's remote id
    into an argument slot for the buffer store while esi carries the
    original locals -- inert: BOTH sides store the sprite's remote ids
    into the buffer and forward the original arguments everywhere else.

Fixture note: ours-side offsets (CGameObject ids, CInfGame
m_cObjectArray, CBaldurChitin m_pObjectGame, CChitin cNetwork, CNetwork
flag bytes / local id) are read live from the PDB via layout -- the ones
that appear as literals in ours' own listing are drift-asserted against
them.  The exe-side offsets are frozen listing literals.

Undriven: nothing reachable is left out -- both gates, the share retry
loop (retry-then-send and exhausted-to-unknown), the deny-fail bail, the
self-request tail (both stub return values), the remote-owner bail, the
unknown-player bail and the SendSpecificMessage exit are driven.  The
only excluded scenario is the NULL sprite hand-back from GetShare (both
sides fault identically on the rid/oid derefs, waiver 5) and the dead
operator-new arm of the CreateBuffer fold (waiver 1).
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (scratch 430720.txt)
EXE_CHITIN_GAME = 0x1C54  # CBaldurChitin m_pObjectGame
EXE_ARRAY_OFF = 0x372C    # CInfGame m_cObjectArray (receiver arithmetic)
EXE_SPRITE_RID = 0x62
EXE_SPRITE_OID = 0x66
EXE_NET = 0x952           # CBaldurChitin -> embedded CNetwork
EXE_NET_OPEN = 0x6E0      # CNetwork m_bConnectionEstablished (byte)
EXE_NET_HOST = 0x6E1      # CNetwork m_bIsHost (byte)
EXE_LID = 0x104C          # CBaldurChitin local player id
EXE_STATIC_BUF = 0x8D8FE4

CASE = {
    'name': 'CBaldurMessage::ObjectControlSuggestion',
    'short': 'remote control suggest half: share the object, tail into '
             'ObjectControlRequest for the local player, bail on the '
             'remote owner or an unknown player, else send (rid, oid) '
             'to the suggested player',
    'exe': 0x430720,
    'ours': ('map', '?ObjectControlSuggestion@CBaldurMessage@@QAEHIH@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',       # BOOL: 1 sent / 0 bail / tail result
    'image': [{'name': 'ctrlbuf', 'orig': EXE_STATIC_BUF,
               'ours': ('map', '?STATICBUFFER@@3PAEA'), 'size': 8}],
    'extra': {
        'gs_orig': 0x599A50,
        'gs_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'ssm_orig': 0x7A84F0,
        'ssm_ours': ('map', '?SendSpecificMessage@CNetwork@@QAEEABVCString@@IEEPAXI@Z'),
        'gpn_orig': 0x7A7240,
        'gpn_ours': ('map', '?GetPlayerName@CNetwork@@QAEXHAAVCString@@@Z'),
        'fpl_orig': 0x7A7320,
        'fpl_ours': ('map', '?FindPlayerLocationByID@CNetwork@@QAEHIE@Z'),
        # the tail-call target is the 0x430980 row itself (its own case
        # c430980 stubs its callees; here it is intercepted whole)
        'ocr_orig': 0x430980,
        'ocr_ours': ('map', '?ObjectControlRequest@CBaldurMessage@@QAEHH@Z'),
        # ours-only default ctor: exe-side sentinel 0 (int extras are
        # resolved as-is; the stub is only added on the ours side)
        'cdo_orig': 0,
        'cdo_ours': ('map', '??0CString@@QAE@XZ'),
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
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    # deterministic blobs, identical addresses both sides
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    game = blk_alloc(0x2000)    # spans the object-array receiver
    #                             arithmetic game+0x372C
    chitin = blk_alloc(0x2000)  # spans net flags 0x1032/3, lid 0x104C,
    #                             game ptr 0x1C54
    spr = blk_alloc(0x100)      # rid/oid fields
    nameblk = blk_alloc(8)      # "REMOTE"
    b_pid = blk_alloc(4)        # playerToSuggestID (val)
    b_loid = blk_alloc(4)       # localObjectID (val)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('pid', b_pid, 4, 'val'), ('loid', b_loid, 4, 'val')])

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        go = layout.our_offsets(pdb, 'CGameObject')
        rid_rel = go['m_remotePlayerID'][0]
        oid_rel = go['m_remoteObjectID'][0]
        ig = layout.our_offsets(pdb, 'CInfGame')
        array_rel = ig['m_cObjectArray'][0]
        game_pad = EXE_ARRAY_OFF - array_rel
        ch_game = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        net_rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        net = layout.our_offsets(pdb, 'CNetwork')
        net_open = net['m_bConnectionEstablished'][0]
        net_host = net['m_bIsHost'][0]
        lid_rel = net_rel + net['m_idLocalPlayer'][0]
        # drift asserts: these appear as literals in ours' own 0x6841b0
        # listing (and exe's) -- verify the PDB agrees
        assert net_rel == 0x952, hex(net_rel)
        assert net_open == 0x6E0 and net_host == 0x6E1
        assert lid_rel == 0x104C, hex(lid_rel)
        assert rid_rel == 0x62 and oid_rel == 0x66
    else:
        rid_rel, oid_rel = EXE_SPRITE_RID, EXE_SPRITE_OID
        game_pad = 0
        ch_game = EXE_CHITIN_GAME
        net_open, net_host = EXE_NET_OPEN, EXE_NET_HOST
        lid_rel = EXE_LID

    # ours' game pointer carries the pad so its real GetObjectArray
    # (lea eax,[ecx+m_cObjectArray]; ret) lands on the exe's inlined
    # game+0x372C receiver (c431140 class)
    game_ptr = game + game_pad
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    m.uc.mem_write(addrs['chitinb_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + ch_game, pack('<I', game_ptr))

    # session/hosting gates (the only gates in this method)
    m.uc.mem_write(chitin + EXE_NET + net_open, bytes([inp['open']]))
    m.uc.mem_write(chitin + EXE_NET + net_host, bytes([inp['hosting']]))
    # local player id (frozen 0x104C in both listings, waiver 3)
    m.uc.mem_write(chitin + EXE_LID, pack('<I', inp['lid']))

    # sprite fields planted at both sides' (asserted equal) offsets;
    # reads not compared, waiver 4
    m.uc.mem_write(spr + rid_rel, pack('<I', inp['rid']))
    m.uc.mem_write(spr + oid_rel, pack('<I', inp['oid']))

    m.uc.mem_write(nameblk, b'REMOTE\x00')

    # control static buffer: 8 zero bytes so the bail sets compare equal;
    # the send sets overwrite with (rid, oid) and land EQUAL(state), the
    # image watch is the semantic compare of exactly those 8 bytes
    m.uc.mem_write(addrs['sb_' + side], bytes(8))

    # status byte constants the retry loops reload every pass
    for nm, val in (('suc', 0), ('shr', 4), ('den', 5), ('ta', 0)):
        m.uc.mem_write(addrs[nm + '_' + side], bytes([val]))

    m.uc.mem_write(b_pid, pack('<I', inp['pid'] & 0xFFFFFFFF))
    m.uc.mem_write(b_loid, pack('<I', inp['loid'] & 0xFFFFFFFF))

    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['gs_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          # ta byte: ours full ECX after a byte mov; &ppObj: caller slot
          # differs, sprite delivered via writes (waiver 5)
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

    m.add_stub({'name': 'CNetwork::FindPlayerLocationByID', 'kind': 'code',
                'addr': addrs['fpl_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'arg_masks': [None, None, None],
                'default': {'ret': inp['loc'] & 0xFFFFFFFF}})

    m.add_stub({'name': 'CNetwork::GetPlayerName', 'kind': 'code',
                'addr': addrs['gpn_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                # &sName: caller slot differs per frame (waiver 7)
                'arg_masks': [None, None, 0],
                'default': {'writes': [(1, [nameblk])], 'ret': 0}})

    m.add_stub({'name': 'CNetwork::SendSpecificMessage', 'kind': 'code',
                'addr': addrs['ssm_' + side], 'conv': 'thiscall',
                'nargs': 6, 'pop': 24,
                # &CString: stack slot differs per frame; buffer: per-side
                # image address (waivers 1/8); flags/type/subtype/len
                # compare for real
                'arg_masks': [None, 0, None, None, None, 0, None],
                'default': {'ret': 0}})

    m.add_stub({'name': 'CBaldurMessage::ObjectControlRequest',
                'kind': 'code', 'addr': addrs['ocr_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, None],
                'default': {'ret': inp['ocr']}})

    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['ctd_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0}, 'inline_ok': True})
    if side == 'ours':
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['cdo_' + side], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': 0}, 'inline_ok': True})
    return m


W = dict(open=1, hosting=1, gs='ok', loc=2, pid=0x2002, loid=0x4444,
         rid=0x2003, oid=0x3001, lid=0x2001, ocr=1)

SETS = {
    # gate bails: no share, no buffer write, return 0
    'session-closed': dict(W, open=0),
    'not-hosting': dict(W, hosting=0),
    # GetShare deny-fail: bail before the buffer write
    'share-deny-fail': dict(W, gs=[2]),
    # GetShare retry exhausts to an unknown status: bail 0
    'share-retry-exhausted': dict(W, gs=[4, 5, 7]),
    # playerToSuggestID == local player: ObjectControlRequest tail,
    # its stub return (1) flows out
    'self-request-tail': dict(W, pid=0x2001),
    # same tail with the stub returning 0: proves the tail result flows
    'self-request-zero': dict(W, pid=0x2001, ocr=0),
    # playerToSuggestID == the object's remote owner: ReleaseShare then
    # bail 0
    'remote-owner-bail': dict(W, pid=0x2003),
    # FindPlayerLocationByID == -1: bail 0 after GetPlayerName is skipped
    'unknown-player': dict(W, loc=-1),
    # full send path: SSM (flags 0x200, type 0x4F, subtype 0x73, len 8),
    # return 1
    'send-default': dict(W),
    # GetShare retry SHARED -> DENIED -> SUCCESS, then the send path
    'share-retry-send': dict(W, gs=[4, 5, 0]),
}
