"""0x430DC0 CBaldurMessage::SendObjectDelete(int nObject), emulated
against our port of the same method
(src/CBaldurMessage.cpp CBaldurMessage::SendObjectDelete).

Shape (exe 0x430DC0..0x431010, scratch listing 430dc0.txt; ours at
?SendObjectDelete@CBaldurMessage@@QAEHH@Z 0x69d810): the send half of
the remote destroy flow -- the deny+delete half lives in
SendObjectControlStatus 0x431140, which the tails call.  Bail 0 unless
the CNetwork session is open, this->m_b[+1] != 1, and the game is not
being destroyed; assign the host player's name (or the empty literal
when m_nHostPlayer == -1) into a local CString and bail 0 when it
compares equal to the empty string; GetShare the object id (retry while
SHARED/DENIED, bail 0 when not SUCCESS), read (remotePlayerID,
remoteObjectID) off the shared object, ReleaseShare, bail 0 unless the
remote player id equals the local player id; then store (rid, oid) into
the control static buffer and -- unless hosting -- call GetObjectType
through the object's vtable: TYPE_TEXT short-circuits to the
SendObjectControlStatus tail, anything else is SendSpecificMessage'd to
all players (flags 0x200, type 0x4F, subtype 0x64, buffer, 8) and
returns 1.  Every tail calls SendObjectControlStatus(this, oid) and
returns its result.

Waivers, all listing-verified (430dc0.txt / dc0-ours.txt):
1.  Control static buffer: the exe stores (rid, oid) into its
    STATICBUFFER 0x8D8FE4 ([0x8ABE0C] >= 8 with the real image value
    0x4000, so the operator-new arm at 0x430F26..0x430F30 is dead and
    that address range is only reached through the vtable call --
    waiver 6); ours compiler-folded the capacity gate (no gate in the
    0x69d810 listing) and stores into its own ?STATICBUFFER@@3PAEA.
    The CASE['image'] watch compares the 8 written bytes (rid, oid) for
    real; the run-time store addresses differ per side, which is the
    documented image-write verdict ceiling (those sets land
    EQUAL(state) and only the image lane compares the bytes).
2.  Gate accessors: the exe inlines the CNetwork flag reads
    ([chitin+0x1032] session-open, [chitin+0x1033] hosting -- 0x952 +
    the CNetwork members) and the destroy byte ([game+0x1B93]); ours
    calls its real GetSessionOpen / GetSessionHosting accessors over
    chitin+0x952 (live CNetwork m_bConnectionEstablished / m_bIsHost
    offsets, landing on the same chitin+0x1032/+0x1033 bytes) and reads
    the destroy byte at the frozen-in-code [game_ptr+0x1B95] (live
    CInfGame m_bInDestroyGame, drift-asserted; exe 0x1B93 -- different
    compilers) through its real GetObjectGame.  The game pointer
    carries game_pad = 0x372C minus the live m_cObjectArray offset so
    both sides' object-array receivers land on game+0x372C (c431140
    class).  No stub events for any of them.
3.  Local-player id: read at the frozen literal chitin+0x104C in BOTH
    sides' compiled listings (exe 0x430F05, ours 0x069D956) -- planted
    from the shared inp['lid'].  Same for m_nHostPlayer (chitin+0x10E0,
    exe 0x430E28, ours 0x069D88F) and the name array base
    (chitin+0x1088, exe 0x430E45, ours 0x069D8A9) -- both listings
    bake identical literals, the case drift-asserts ours' PDB values
    against them.
4.  Object field offsets: the exe reads the remote player id at 0x62
    and the remote object id at 0x66; ours the live CGameObject
    m_remotePlayerID / m_remoteObjectID (drift-asserted 0x6C / 0x70).
    One shared object blob is planted at both offset pairs; the reads
    are not compared -- the delivered pointer and the stored buffer
    bytes are.  (0x430DC0 reads no m_pArea, unlike 0x431140.)
5.  GetShare seam: the THREAD_ASYNCH byte slot is masked 0xFF (ours
    loads cl from THREAD_ASYNCH over a dirty ECX at 0x069D8FA, the exe
    zeroes the register first); the &ppObj slots are masked 0 -- the
    exe uses the nObject arg slot's neighbour, ours the local
    [ebp-0x14] -- and the stub delivers the object pointer INTO that
    slot via 'writes'; the CGameObjectArray receiver game+0x372C is
    identical both sides and compared for real.  A NULL hand-back is
    NOT driven: both sides deref the object for rid/oid (exe
    0x430ED8/0x430EDB, ours 0x069D92E/0x069D931) before any NULL test,
    so it faults on both sides identically.
6.  vtable dispatch: both sides call GetObjectType (slot 1) through the
    planted vtable; the exe's slot points at the dead-code pocket
    inside 0x430DC0 itself (0x430F26 -- the never-taken operator-new
    arm, reached ONLY via the vtable), ours' at the real 0x5969D0; the
    stubs are name-matched and NOT inline_ok -- the returned type byte
    drives the send/skip branch, so the call events compare.
7.  CString arity: the exe assigns the local CString in place --
    operator=(LPCTSTR) 0x7FCD57 from its empty-string static 0x8C5CF8
    or operator=(const CString&) 0x7FCD07 from names[hp] -- with no
    ctor call in the listing; ours default-constructs 0x8FACC0 at
    entry, then operator=(LPCTSTR) 0x8FAD50 / operator=(const
    CString&) 0x8FAD00.  Same 1-arg push shape both sides; the
    assign_ecx stubs (machine primitive: store the source string
    pointer through ECX -- deref=False for the literal arm, deref=True
    to load names[hp]'s m_pchData for the copy arm) are all
    inline_ok=True, so ours' extra ctor event never reaches the
    compare; the dtor runs on every exit on BOTH sides -- including
    the gate bails, where the exe destroys a never-assigned slot (stub
    no-ops, no UB copied).
8.  Message constants: the exe loads the subtype/type from rdata bytes
    0x84CF9E / 0x84CF98 (real image values 0x64 / 0x4F) and the flags
    static 0x85E664 (0x200); ours compiles the same constants as
    literals and reads its own flags static (0xC5C06C, real value
    0x200).  The SendSpecificMessage event compares the composed
    values (flags 0x200, type 0x4F, subtype 0x64, len 8) for real;
    only the CString-pointer arg (stack slot, differs per frame) and
    the buffer arg (per-side image address, waiver 1) are masked.
9.  Host-name compare: the exe calls CRT strcmp 0x7E7A54 for real (no
    stub -- m_pchData and the empty-string static are readable
    NUL-terminated bytes, and non-stub real calls produce no compare
    events, c431140 waiver-2 precedent); ours intrinsic-inlines the
    same byte loop (0x069D8BB..0x069D8E8).  Both sides compute the
    comparison over the planted bytes for real; the branch outcome is
    compared through the events that follow it.
10. Ours' arg-slot reuse: ours stashes the shared object's remote id
    into the nObject arg slot [ebp+8] (0x069D934) and re-reads it for
    the buffer store (0x069D95E), while esi (saved at 0x069D8F0 before
    the stash) carries the original argument into GetShare,
    ReleaseShare and the SendObjectControlStatus tail -- exactly the
    exe's register plan (ebp).  Inert: BOTH sides store the shared
    object's remote id into the buffer and forward the original
    argument everywhere else.
11. socs stub not inline_ok: the tail's call events compare (this, oid)
    for real -- this is the shared blob, oid the original argument --
    and the socs stub's return value flows to the function return in
    the three tail sets.

Fixture note: ours-side offsets (CGameObject ids, CInfGame
m_bInDestroyGame / m_cObjectArray, CBaldurChitin m_pObjectGame, CNetwork
flag bytes, CChitin host player / name array / local id) are read live
from the PDB via layout -- the six that appear as literals in ours' own
listing are drift-asserted against them.  The exe-side offsets are
frozen listing literals.

Undriven: nothing reachable is left out -- all three gates, the empty
and non-empty host-name arms, the share retry loop (both a
retry-then-send and an exhausted-to-unknown run), the deny-fail bail,
the local-player-id gate, the TYPE_TEXT skip, the hosting skip, the
SendSpecificMessage exit and both SendObjectControlStatus tails are
driven.  The only excluded scenario is the NULL object hand-back from
GetShare: both sides fault identically on the rid/oid derefs before any
guard (waiver 5).
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (scratch 430dc0.txt)
EXE_DESTROY = 0x1B93      # CInfGame m_bInDestroyGame, read inline
EXE_CHITIN_GAME = 0x1C54  # CBaldurChitin m_pObjectGame
EXE_ARRAY_OFF = 0x372C    # CInfGame m_cObjectArray (receiver arithmetic)
EXE_SPRITE_RID = 0x62
EXE_SPRITE_OID = 0x66
EXE_NET = 0x952           # CBaldurChitin -> embedded CNetwork
EXE_NET_OPEN = 0x6E0      # CNetwork m_bConnectionEstablished (byte)
EXE_NET_HOST = 0x6E1      # CNetwork m_bIsHost (byte)
EXE_LID = 0x104C          # CBaldurChitin local player id
EXE_HOSTPLAYER = 0x10E0   # CBaldurChitin m_nHostPlayer
EXE_NAMES = 0x1088        # CBaldurChitin m_psPlayerName array base
EXE_STATIC_BUF = 0x8D8FE4

CASE = {
    'name': 'CBaldurMessage::SendObjectDelete',
    'short': 'remote destroy send half: share the object, gate on the '
             'remote player id, stash (rid, oid) in the control static '
             'buffer, send or tail into SendObjectControlStatus',
    'exe': 0x430DC0,
    'ours': ('map', '?SendObjectDelete@CBaldurMessage@@QAEHH@Z'),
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
        # the tail-call target is the 0x431140 row itself (its own case
        # stubs its callees; here it is intercepted whole)
        'socs_orig': 0x431140,
        'socs_ours': ('map', '?SendObjectControlStatus@CBaldurMessage@@QAEHH@Z'),
        # the exe's GetObjectType call is vtable-dispatched; its slot
        # points into the dead-code pocket inside 0x430DC0 itself (the
        # never-taken operator-new arm), ours' at the real function
        # (waiver 6)
        'got_orig': 0x430F26,
        'got_ours': ('map', '?GetObjectType@CGameObject@@UAEEXZ'),
        # exe assigns the local CString in place (no ctor in its
        # listing); ours default-constructs then assigns -- same 1-arg
        # push shape, assign_ecx primitives, all inline_ok (waiver 7)
        'ctol_orig': 0x7FCD57,
        'ctol_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'ctc_orig': 0x7FCD07,
        'ctc_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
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
    #                             hp 0x10E0, names 0x1088, game 0x1C54
    spr = blk_alloc(0x100)      # vtable ptr + rid/oid fields
    vt = blk_alloc(0x80)        # slot 1 = GetObjectType
    nameblk = blk_alloc(8)      # "REMOTE"
    b_oid = blk_alloc(4)        # nObject (val)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('oid', b_oid, 4, 'val')])

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        go = layout.our_offsets(pdb, 'CGameObject')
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
        # these three are compiler folds of the CNetwork sub-object
        # embedded in CChitin at 0x952: hp 0x952+1934 = 0x10E0,
        # names 0x952+1846 = 0x1088, lid 0x952+1786 = 0x104C
        hp_rel = EXE_NET + net['m_nHostPlayer'][0]
        names_rel = EXE_NET + net['m_psPlayerName'][0]
        lid_rel = EXE_NET + net['m_idLocalPlayer'][0]
        # drift asserts: these six appear as literals in ours' own
        # 0x69d810 listing (and exe's) -- verify the PDB agrees
        assert hp_rel == 0x10E0 and names_rel == 0x1088 and lid_rel == 0x104C
        assert destroy_rel == 0x1B93, hex(destroy_rel)
        assert rid_rel == 0x62 and oid_rel == 0x66
    else:
        rid_rel, oid_rel = EXE_SPRITE_RID, EXE_SPRITE_OID
        destroy_rel = EXE_DESTROY
        game_pad = 0
        ch_game = EXE_CHITIN_GAME
        net_open, net_host = EXE_NET_OPEN, EXE_NET_HOST
        hp_rel, names_rel, lid_rel = EXE_HOSTPLAYER, EXE_NAMES, EXE_LID

    # ours' game pointer carries the pad so its real GetObjectArray
    # (lea eax,[ecx+m_cObjectArray]; ret) lands on the exe's inlined
    # game+0x372C receiver (c431140 class)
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
    # host player index + one name string ("REMOTE"); index -1 selects
    # the empty-literal arm on both sides, so no name is planted
    m.uc.mem_write(chitin + EXE_HOSTPLAYER,
                   pack('<I', inp['hostplayer'] & 0xFFFFFFFF))
    m.uc.mem_write(nameblk, b'REMOTE\x00')
    if inp['hostplayer'] >= 0:
        m.uc.mem_write(chitin + EXE_NAMES + 4 * inp['hostplayer'],
                       pack('<I', nameblk))

    # this->byte+1 gate (frozen offset 1 in both listings)
    m.uc.mem_write(this + 1, bytes([inp['thisflag']]))

    # object fields planted at BOTH sides' offsets (reads not compared,
    # waiver 4)
    # one side's offsets only: since the #246 packing moved ours' pair to
    # 0x68/0x6C, the exe's 0x62/0x66 dword plants overlap them and the
    # later write would zero the earlier one (each side reads its own only)
    m.uc.mem_write(spr + rid_rel, pack('<I', inp['rid']))
    m.uc.mem_write(spr + oid_rel, pack('<I', inp['oid']))

    # vtable: slot 1 = GetObjectType (waiver 6)
    m.uc.mem_write(spr, pack('<I', vt))
    m.uc.mem_write(vt + 0x04, pack('<I', addrs['got_' + side]))

    # control static buffer: 8 zero bytes so the bail sets compare equal;
    # the send sets overwrite with (rid, oid) and land EQUAL(state), the
    # image watch is the semantic compare of exactly those 8 bytes
    m.uc.mem_write(addrs['sb_' + side], bytes(8))

    # status byte constants the retry loops reload every pass
    for nm, val in (('suc', 0), ('shr', 4), ('den', 5), ('ta', 0)):
        m.uc.mem_write(addrs[nm + '_' + side], bytes([val]))
    m.uc.mem_write(addrs['tt_' + side], bytes([0x50]))

    m.uc.mem_write(b_oid, pack('<I', inp['oid'] & 0xFFFFFFFF))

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

    got = {'name': 'CGameObject::GetObjectType', 'kind': 'code',
           'addr': addrs['got_' + side], 'conv': 'thiscall',
           'nargs': 0, 'pop': 0, 'arg_masks': [None],
           'default': {'ret': 0}}
    if inp['got'] is not None:
        got['rets'] = [inp['got']]
    m.add_stub(got)

    m.add_stub({'name': 'CNetwork::SendSpecificMessage', 'kind': 'code',
                'addr': addrs['ssm_' + side], 'conv': 'thiscall',
                'nargs': 6, 'pop': 24,
                # &CString: stack slot differs per frame; buffer: per-side
                # image address (waivers 1/8); flags/type/subtype/len
                # compare for real
                'arg_masks': [None, 0, None, None, None, 0, None],
                'default': {'ret': 0}})

    m.add_stub({'name': 'CBaldurMessage::SendObjectControlStatus',
                'kind': 'code', 'addr': addrs['socs_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, None],
                'default': {'ret': 0}})

    # CString assign primitives (waiver 7): both sides' operator= are the
    # same 1-arg push shape; the exe-side literal source (empty-string
    # static) vs ours-side literal differ per image, the &names[hp]
    # source is identical -- both masked; assign_ecx derefs for the copy
    # arm (loads names[hp]'s m_pchData word) and passes the literal
    # through for the LPCTSTR arm.  inline_ok: ours' extra ctor event and
    # the per-side slot addresses never reach the compare.
    m.add_stub({'name': 'CString::assign_lit', 'kind': 'code',
                'addr': addrs['ctol_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'action': 'assign_ecx', 'deref': False,
                'default': {'ret': 0}, 'inline_ok': True})
    m.add_stub({'name': 'CString::assign_copy', 'kind': 'code',
                'addr': addrs['ctc_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'action': 'assign_ecx', 'deref': True,
                'default': {'ret': 0}, 'inline_ok': True})
    if side == 'ours':
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['cdo_' + side], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': 0}, 'inline_ok': True})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['ctd_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0}, 'inline_ok': True})
    return m


W = dict(open=1, thisflag=0, destroy=0, hosting=0, hostplayer=2, gs='ok',
         got=None, rid=0x2001, oid=0x3001, lid=0x2001)

SETS = {
    # gate bails: no share, no buffer write, return 0
    'session-closed': dict(W, open=0),
    'msg-this-flag': dict(W, thisflag=1),
    'in-destroy': dict(W, destroy=1),
    # m_nHostPlayer == -1: empty-literal arm, strcmp == 0 -> bail 0
    'hostplayer-empty': dict(W, hostplayer=-1),
    # GetShare deny-fail: bail before the buffer write
    'share-deny-fail': dict(W, gs=[2]),
    # GetShare retry exhausts to an unknown status: bail 0
    'share-retry-exhausted': dict(W, gs=[4, 5, 7]),
    # rid != lid: ReleaseShare runs, then bail 0 before the buffer write
    'remote-player': dict(W, lid=0x9999),
    # full send path: SSM, return 1 (hosting == 0, type != TYPE_TEXT)
    'send-default': dict(W),
    # hosting byte set: skip vtable+SSM, SendObjectControlStatus tail
    'hosting-tail': dict(W, hosting=1),
    # TYPE_TEXT object: skip SSM, SendObjectControlStatus tail
    'text-object-tail': dict(W, got=0x50),
    # GetShare retry SHARED -> DENIED -> SUCCESS, then the send path
    'share-retry-send': dict(W, gs=[4, 5, 0]),
    # retry then the hosting tail
    'share-retry-tail': dict(W, gs=[4, 5, 0], hosting=1),
}
