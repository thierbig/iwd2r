"""c59bf30 -- CGameRemoteObjectArray::ChangeControlOnLoadGame (exe 0x59BF30).

Differential emu case: drives both lanes over the post-load control
reconciliation -- loop 1 walks the m_pArray bucket chains and, for
entries owned by nobody (entry->remotePlayerID == 0) whose shared
object also has remotePlayerID == 0, re-arms the sprite deny flag and
hands the object to the local player via ChangeControl; loop 2 walks
the live character count and, for characters controlled by this
player, mirrors m_inControlLastTime and re-announces ChangeControl.

exe lane (0x59BF30, ret no args, thiscall; real extent 0x59BF30..
0x59C2AC -- the TSV size column says 249, stale):
  hosting gate: mov eax,[0x8CF6D8] (g_pChitin); mov dl,[eax+0x1033];
    test dl,dl; jne continue / xor eax,eax; ret (shared FALSE epilogue).
  loop 1 (arrayIndex word vs word [ecx+4] m_nArraySize, esi=[ecx]
    m_pArray, bucket head [esi+idx*4]): entry gate cmp dword [esi],0
    (remotePlayerID) jne next entry; GetShare 0x599A50 ([esi+8] loid,
    flags 0, &ppObject, -1) with SHARED(4)/DENIED(5) retry; rc not
    SUCCESS -> UtilAssert 0x780C00 (0x925=2341, "FALSE",
    "...Share not allowed on object.") noreturn.  Field reads off the
    shared object: edi=[+0x62] m_remotePlayerID (0x59BFBB), ebp=[+0x66]
    m_remoteObjectID, vcall [eax+0x24] GetVertListType -> [esp+0x13],
    vcall [edx+4] GetObjectType -> bl; ReleaseShare 0x599E70.
    0x59BFF2 test edi,edi / jne 0x59C0AF (next entry): objects still
    carrying a remote controller skip BOTH the deny arm and
    ChangeControl (F1 -- ours previously ran the arm unconditionally).
    objectType == [0x84C507] (TYPE_SPRITE 49) -> GetDeny 0x599C70 same
    retry shape, SUCCESS -> mov byte [eax+0x712F]
    m_inControlLastTime=1 + ReleaseDeny 0x59A010.  ChangeControl
    0x59B350 (0, m_remoteObjectID, [g_pChitin+0x104C] m_idLocalPlayer,
    entry->localObjectID, listType == [0x84C50E] LIST_FLIGHT 2); entry
    advance mov esi,[esi+0xC].
  loop 2 (slot SHORT vs word [esi+0x3846] m_nCharacters at 0x59C0DF,
    re-read at 0x59C28F -- F3: ours previously bounded on the
    CINFGAME_MAXCHARACTERS constant): GetCharacterSlot is INLINED --
    bounds assert (0x3DAB=15787, "0 <= nCharacterSlot && nCharacterSlot
    < CINFGAME_MAXCHARACTERS") then esi=[esi+slot*4+0x3816]
    m_characters[slot].  GetShare(nCharacterId, ...) retry; rc not
    SUCCESS -> cmp esi,-1 / je continue, else UtilAssert (0x963=2403,
    "FALSE", "...Deny not allowed on object."); rc SUCCESS -> field
    reads (+0x62/+0x66, single vcall GetObjectType), ReleaseShare;
    remotePlayerID == [g_pChitin+0x104C] else silent continue to the
    increment (0x59C18F jne 0x59C27E -- no assert, matching ours' else
    placement).  GetCharacterControlledByPlayer 0x5186C0 (receiver lea
    [CInfGame+0x1BB2] m_multiplayerSettings, slot); UTIL_ASSERT(playerLocation
    >= 0) -> UtilAssert (0x949=2377, "playerLocation >= 0"); GetPlayerID
    0x7A7220 (receiver lea [g_pChitin+0x952] cNetwork); sprite ->
    GetDeny retry, SUCCESS -> m_inControlLastTime = (remotePlayerID ==
    idPlayer) via sete, ReleaseDeny; ChangeControl(remotePlayerID,
    remoteObjectID, idPlayer, remoteObjectID, FALSE); mov eax,1; ret.

ours lane (CGameRemoteObjectArray::ChangeControlOnLoadGame,
CGameRemoteObjectArray.cpp:666): same shape with the two deviations
fixed against the exe disasm (F1 remotePlayerID == 0 gate; F3 live
m_nCharacters bound) and absorbed codegen shapes:
  - hosting: exe inlines the byte read; ours calls the real out-of-line
    CNetwork::GetSessionHosting -> one-sided inline_ok watch (c59bb40).
  - GetCharacterSlot/GetMultiplayerSettings/GetObjectGame/GetObjectArray
    run real and unwatched on ours -- unwatched real calls produce no
    compared events (c405f60); exe's inline m_characters[slot] read and
    ours' real getter both see the same planted ids (exe at its frozen
    CInfGame+0x3816, ours at the PDB-resolved offset), and the
    GetShare argument comparison is the cross-check.
  - ours' inlined-GetCharacterSlot bounds assert (line 15787) is
    dormant: every set keeps m_nCharacters <= 6 so slot never reaches
    the assert on either side.
  - object reads go through the shared planted fake-object vtable
    (STUB_PAGE+0x300; slots +0/+4 both route GetObjectType, +0x24
    routes GetVertListType) so either codegen dispatch lands on the
    same vstubs (c59bd00 pattern).
  - exe reads TYPE_SPRITE/LIST_FLIGHT from its own .rdata statics
    (0x84C507=49 / 0x84C50E=2), ours from its own -- no image lane.

The compared pins: GetShare/GetDeny/ReleaseShare/ReleaseDeny/
ChangeControl/GetCharacterControlledByPlayer/GetPlayerID call records
with arguments (this masked per side, loid/ids compared, flags byte
masked 0xFF per Task 165, &ppObject stack cell masked), the returned
BOOL, UtilAssert noreturn arms (line/file/msg masked, expression
string is the pin), and the m_inControlLastTime byte in the compared
heap.  GetShare/GetDeny plant *ppObject through rets_writes (slot 2,
c430980 pattern).  Set7 flips the loop-1 GetShare ret to rc=1 -- the
control-flow-driving stub-ret proof (assert 2341 terminates instead of
the full tail); set17 does the same for loop-2's GetDeny (deny arm
skipped, ChangeControl still fires); set6/set13 are the F1/F3
regression lanes (obj rpid 0x2A must produce no deny/ChangeControl
records; m_nCharacters=2 must produce exactly two GetShare calls).
set18 drives the loop-2 nCharacterId == -1 silent continue (0x59c25d
je 0x59c27e) and the loop-1 NULL bucket head (0x59bf68 je 0x59c0c2).
"""
import struct
from pathlib import Path

CASE = {
    'name': 'CGameRemoteObjectArray::ChangeControlOnLoadGame',
    'short': 'RemObjArray::ChgOnLoadGame',
    'exe': 0x59BF30,
    'ours': 'CGameRemoteObjectArray::ChangeControlOnLoadGame',
    'convention': 'thiscall',
    'this_class': 'CGameRemoteObjectArray',
    'this_size': 0x86,
    'members': (),
    'field_mapped': True,
    'returns': 'u32',
    'extra': {
        # compared pairs (stubbed both sides, call records compared)
        'share_orig': 0x599A50,
        'share_ours': ('map',
                       '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'deny_orig': 0x599C70,
        'deny_ours': ('map',
                      '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rshare_orig': 0x599E70,
        'rshare_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'rdeny_orig': 0x59A010,
        'rdeny_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'cc_orig': 0x59B350,
        'cc_ours': ('map', '?ChangeControl@CGameRemoteObjectArray@@QAEHIHIHE@Z'),
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'gcbp_orig': 0x5186C0,
        'gcbp_ours': ('map',
                      '?GetCharacterControlledByPlayer@CMultiplayerSettings@@QAEHH@Z'),
        'gpid_orig': 0x7A7220,
        'gpid_ours': ('map', '?GetPlayerID@CNetwork@@QAEIH@Z'),
        # one-sided: exe reads the hosting byte inline (test dl,dl at the
        # 0x59BF3E gate); ours calls the real out-of-line getter.
        'gsh_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
        # planted globals (slot addresses, per side)
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbc_orig': 0x8CF6DC,
        'gbc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
}

# exe-frozen cross-class offsets, planted fixed on BOTH sides -- each
# pinned by a committed case or a source static_assert: chitin +0x1033
# hosting / +0x104C m_idLocalPlayer (c59bb40), gbc -> CInfGame +0x1C54
# (c430980), CInfGame m_nCharacters +0x3846 (static_assert CInfGame.h:613).
# m_characters resolves LIVE per side (exe reads its frozen +0x3816, ours
# the PDB offset) because each side's own read path must find the ids.
CHITIN_HOST = 0x1033
CHITIN_IDLP = 0x104C
GBC_CIGAME = 0x1C54
CIG_NCHARS = 0x3846

# CGameRemoteObjectListEntry layout, public and identical both sides
# (src/CGameRemoteObjectArray.h:25: remotePlayerID/remoteObjectID/
# localObjectID/pNext, four dwords).
E_RPID, E_ROID, E_LOID, E_NEXT = 0x0, 0x4, 0x8, 0xC

# fake CGameObject vtable + virtual stubs (STUB_PAGE harness memory,
# identical both sides).  +0 and +4 both route GetObjectType so either
# codegen slot lands on the same vstub.
STUB_PAGE = 0x61000000          # machine.STUB_PAGE
VT = STUB_PAGE + 0x300
OTV = STUB_PAGE + 0x400
VLTV = STUB_PAGE + 0x420


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    exe_side = side == 'orig'

    if exe_side:
        parr, narr = 0x0, 0x4           # this+0 m_pArray / this+4 m_nArraySize
        chars = 0x3816                  # CInfGame m_characters[6] (frozen)
        nchars = CIG_NCHARS
        rpid, roid, incl = 0x62, 0x66, 0x712F
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off = layout.our_offsets(pdb, 'CGameRemoteObjectArray')
        parr = off['m_pArray'][0]
        narr = off['m_nArraySize'][0]
        ci = layout.our_offsets(pdb, 'CInfGame')
        chars = ci['m_characters'][0]
        nchars = ci['m_nCharacters'][0]
        go = layout.our_offsets(pdb, 'CGameObject')
        rpid = go['m_remotePlayerID'][0]
        roid = go['m_remoteObjectID'][0]
        gs = layout.our_offsets(pdb, 'CGameSprite')
        incl = gs['m_inControlLastTime'][0]

    # the fake sprite object lives in the PRESEEDED HEAP (c59bd00): it
    # spans 0x7130 bytes (m_inControlLastTime at +0x712F) and the deny
    # arms write it -- heap writes are a compared final-state region.
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x86)
    chitin = blk_alloc(0x1050)          # fields through +0x1050
    gbc = blk_alloc(0x1C58)             # m_pGame at +0x1C54
    pgame = blk_alloc(0x3860)           # m_characters +0x3816, m_nCharacters +0x3846

    # no stack parameters: thiscall on the array object alone.
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x86, [])

    # bucket pointer array + entry nodes: loop 1 only READS these (gate,
    # GetShare argument, chain walk), so plain block memory is enough --
    # block writes are 'other' (not compared), heap is reserved for the
    # m_inControlLastTime byte the deny arms really write.
    narraysz = inp['narraysz']
    entries = inp['entries']
    arrblk = blk_alloc(4) if narraysz else 0
    eblk = blk_alloc(0x10 * len(entries) + 0x10)
    for k, (erpid, eroid, eloid) in enumerate(entries):
        nxt = eblk + 0x10 * (k + 1) if k + 1 < len(entries) else 0
        m.uc.mem_write(eblk + 0x10 * k,
                       struct.pack('<IIII', erpid, eroid, eloid, nxt))
    if narraysz:
        m.uc.mem_write(arrblk, struct.pack('<I', eblk if entries else 0))
        m.uc.mem_write(this + parr, struct.pack('<I', arrblk))
    m.uc.mem_write(this + narr, struct.pack('<H', narraysz))

    obj = bytearray(0x7130)
    obj[0:4] = struct.pack('<I', VT)
    pobj = m.preseed_heap(0x7130, bytes(obj), 1)

    # ---- fixture plants (identical VALUES both sides) ----
    for base, size in ((this, 0x86), (chitin, 0x1050), (gbc, 0x1C58),
                       (pgame, 0x3860)):
        m.uc.mem_write(base, b'\xCC' * size)
    m.uc.mem_write(chitin + CHITIN_HOST, bytes([inp['hosting'] & 0xFF]))
    m.uc.mem_write(chitin + CHITIN_IDLP, struct.pack('<I', inp['idlp']))
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(addrs['gbc_' + side], struct.pack('<I', gbc))
    m.uc.mem_write(gbc + GBC_CIGAME, struct.pack('<I', pgame))
    # exe inlines GetCharacterSlot (reads CInfGame+0x3816+slot*4); ours
    # calls the real getter (reads its PDB-resolved m_characters) -- same
    # ids planted at each side's own offset; the GetShare loid comparison
    # is the cross-check that both lanes saw the same value.
    for i, cid in enumerate(inp['charids']):
        m.uc.mem_write(pgame + chars + 4 * i, struct.pack('<I', cid))
    m.uc.mem_write(pgame + nchars, struct.pack('<H', inp['nchars']))
    m.uc.mem_write(pobj, struct.pack('<I', VT))
    m.uc.mem_write(pobj + rpid, struct.pack('<I', inp['rpid']))
    m.uc.mem_write(pobj + roid, struct.pack('<I', inp['roid']))
    # m_inControlLastTime stays 0x00 unless a deny arm really writes it --
    # unwritten sets compare the zero fill on both sides.
    m.uc.mem_write(VT + 0, struct.pack('<I', OTV))
    m.uc.mem_write(VT + 4, struct.pack('<I', OTV))
    m.uc.mem_write(VT + 0x24, struct.pack('<I', VLTV))

    # ---- compared pairs (call records + args compared) ----
    for nm, key in (('CGameObjectArray::GetShare', 'share'),
                    ('CGameObjectArray::GetDeny', 'deny')):
        m.add_stub({'name': nm, 'kind': 'code',
                    'addr': addrs[key + '_' + side], 'conv': 'thiscall',
                    'nargs': 4, 'pop': 16,
                    # idx2 = flags byte (garbage high bits on ours, Task
                    # 165); idx3 = &ppObject stack cell, a per-side
                    # address -> masked.  loid + INFINITE compared.
                    'arg_masks': [0, None, 0xFF, 0, None],
                    'rets': list(inp[key]),
                    # real callee stores *ppObject = pObject: write the
                    # fake object through the &ppObject stack slot so the
                    # post-call field reads see it (c430980 pattern).
                    'rets_writes': [[(2, [pobj])]
                                    for _ in range(max(len(inp[key]), 8))],
                    'default': {'ret': 0}})
    for nm, key in (('CGameObjectArray::ReleaseShare', 'rshare'),
                    ('CGameObjectArray::ReleaseDeny', 'rdeny')):
        m.add_stub({'name': nm, 'kind': 'code',
                    'addr': addrs[key + '_' + side], 'conv': 'thiscall',
                    'nargs': 3, 'pop': 12,
                    'arg_masks': [0, None, 0xFF], 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameRemoteObjectArray::ChangeControl',
                'kind': 'code', 'addr': addrs['cc_' + side],
                'conv': 'thiscall', 'nargs': 5, 'pop': 20,
                # idx5 = bLocalControl BOOLEAN byte (garbage high bits on
                # ours, Task 165); the four id args pin the field reads
                # and the m_idLocalPlayer plant.
                'arg_masks': [0, None, None, None, None, 0xFF],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CUtil::UtilAssert',
                'kind': 'code', 'addr': addrs['assert_' + side],
                'conv': 'cdecl', 'nargs': 4, 'pop': 0, 'noreturn': True,
                # arg0 __LINE__ + arg1 file ptr are image literals (exe
                # 2341/2377/2403 vs ours' own lines) -- masked; the
                # expression string (arg2) is the pin, same as
                # c59b4d0/c59bd00.  arg3 = UTIL_ASSERT_MSG message ptr,
                # masked.
                'arg_masks': [0, 0, None, 0],
                'arg_cstr': [False, False, True, False],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CMultiplayerSettings::GetCharacterControlledByPlayer',
                'kind': 'code', 'addr': addrs['gcbp_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                # receiver is the m_multiplayerSettings subobject
                # (exe CInfGame+0x1BB2, ours PDB-resolved) -> masked;
                # the slot argument is compared.
                'arg_masks': [0, None],
                'default': {'ret': inp['gcbp']}})
    m.add_stub({'name': 'CNetwork::GetPlayerID',
                'kind': 'code', 'addr': addrs['gpid_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                # receiver is the embedded cNetwork (exe g_pChitin+0x952,
                # ours PDB-resolved) -> masked; the player index compared.
                'arg_masks': [0, None],
                'default': {'ret': inp['gpid']}})
    # virtuals off the planted fake-object vtable: defaults are the
    # per-set objectType / listType the lanes compare against their own
    # statics after the calls.
    m.add_stub({'name': 'CGameObject::GetObjectType (vstub)',
                'kind': 'code', 'addr': OTV, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp['objtype']}})
    m.add_stub({'name': 'CGameObject::GetVertListType (vstub)',
                'kind': 'code', 'addr': VLTV, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp['listtype']}})
    # one-sided: exe inlines the hosting byte read; ours calls the real
    # getter -- inline_ok absorbs the asymmetry (c59bb40 verbatim).
    if not exe_side:
        m.add_watch({'name': 'CNetwork::GetSessionHosting',
                     'addr': addrs['gsh_ours'], 'conv': 'thiscall',
                     'nargs': 0, 'inline_ok': True})

    return m


W = dict(hosting=1, idlp=0x1234, narraysz=1,
         entries=[(0, 0x555, 0x111)],   # (remotePlayerID, remoteObjectID, localObjectID)
         rpid=0, roid=0x555, objtype=53, listtype=0,
         share=[0], deny=[0],
         nchars=0, charids=[], gcbp=1, gpid=0x999)

SETS = {
    # not hosting: FALSE before any walk (gate flip; entries/count plants
    # present but untouched on both sides).
    'set1-not-hosting': dict(W, hosting=0),
    # empty array and zero characters: straight through to TRUE, zero
    # stub calls on either lane.
    'set2-empty': dict(W, narraysz=0, entries=[]),
    # entry->remotePlayerID != 0: bucket head skipped before GetShare --
    # data-plant flip vs set4 (no stub records at all, still TRUE).
    'set3-entry-skip': dict(W, entries=[(7, 0x555, 0x111)]),
    # one plain (non-sprite) entry with object rpid 0: GetShare, both
    # vcalls, ReleaseShare, ChangeControl(0, roid, idlp, loid, 0); loop 2
    # empty; m_inControlLastTime stays 0.
    'set4-plain-nonsprite': dict(W),
    # sprite + LIST_FLIGHT: deny arm runs (m_inControlLastTime 0->1,
    # ReleaseDeny) and ChangeControl carries bLocal=1.
    'set5-sprite-flight': dict(W, objtype=49, listtype=2),
    # F1 regression: the shared OBJECT carries remotePlayerID 0x2A (entry
    # gate passes) -- 0x59BFF2 test edi,edi skips the deny arm AND
    # ChangeControl: GetShare/vcalls/ReleaseShare only.  Pre-fix ours ran
    # the arm unconditionally (deny + ChangeControl records -> DIFF).
    'set6-objrpid-nonzero': dict(W, rpid=0x2A),
    # RET-FLIP PROOF: loop-1 GetShare ret 1 (not SUCCESS/SHARED/DENIED)
    # -> UtilAssert "...Share not allowed on object." noreturn both sides
    # (terminated path) instead of set4's full tail.
    'set7-loop1-share-fail': dict(W, share=[1]),
    # GetDeny SHARED(5) -> DENIED(4) -> SUCCESS retry: three deny records,
    # then m_inControlLastTime=1 + ReleaseDeny + ChangeControl bLocal=1.
    'set8-loop1-deny-retry': dict(W, objtype=49, listtype=2, deny=[5, 4, 0]),
    # two chained entries in bucket 0 (entry advance [esi+0xC]), both
    # plain: two full GetShare..ChangeControl rounds.
    'set9-loop1-two-entries': dict(W, entries=[(0, 0x555, 0x111),
                                               (0, 0x555, 0x222)]),
    # loop 2 happy path: character id 0x777 shared, object rpid == idlp,
    # sprite, playerLocation=1 -> GetPlayerID(1)=0x999 != rpid so
    # m_inControlLastTime = 0 (sete), deny arm + ChangeControl(rpid, roid,
    # 0x999, roid, FALSE); loop 1 empty.
    'set10-loop2-happy-sprite': dict(W, narraysz=0, entries=[],
                                     nchars=1, charids=[0x777],
                                     rpid=0x1234, roid=0x888, objtype=49,
                                     gcbp=1, gpid=0x999),
    # object controlled by another player (rpid 0x99 != idlp): silent
    # continue to the increment -- no GetCharacterControlledByPlayer/
    # GetPlayerID/deny/ChangeControl records, still TRUE (exe 0x59C18F
    # jne 0x59C27E; ours' else placement matches).
    'set11-loop2-rpid-mismatch': dict(W, narraysz=0, entries=[],
                                      nchars=1, charids=[0x777],
                                      rpid=0x99, roid=0x888, objtype=7),
    # loop-2 GetShare ret 1 with nCharacterId != -1: UtilAssert
    # "...Deny not allowed on object." (line 2403) noreturn both sides.
    'set12-loop2-share-fail': dict(W, narraysz=0, entries=[],
                                   nchars=1, charids=[0x777], share=[1]),
    # F3 regression: m_nCharacters=2 bounds the walk -- exactly two
    # GetShare calls (ids 0x777/0x778), both characters local-controlled,
    # non-sprite: two ChangeControls, TRUE.  Pre-fix ours walked the
    # CINFGAME_MAXCHARACTERS constant (six records -> DIFF).
    'set13-loop2-two-slots': dict(W, narraysz=0, entries=[],
                                  nchars=2, charids=[0x777, 0x778],
                                  rpid=0x1234, roid=0x888, objtype=7,
                                  gcbp=1, gpid=0x1234),
    # GetCharacterControlledByPlayer returns -1: UTIL_ASSERT(playerLocation
    # >= 0) (line 2377) noreturn both sides ("playerLocation >= 0" pin).
    'set14-loop2-playerloc-assert': dict(W, narraysz=0, entries=[],
                                         nchars=1, charids=[0x777],
                                         rpid=0x1234, roid=0x888, objtype=7,
                                         gcbp=0xFFFFFFFF, gpid=0x1234),
    # full-width walk: m_nCharacters=6 drives six slot rounds (ids 0x771
    # ..0x776 planted across m_characters), six ChangeControls, TRUE --
    # pins the whole m_characters plant and the count word width.
    'set15-loop2-count-six': dict(W, narraysz=0, entries=[],
                                  nchars=6,
                                  charids=[0x771, 0x772, 0x773, 0x774,
                                           0x775, 0x776],
                                  rpid=0x1234, roid=0x888, objtype=7,
                                  gcbp=1, gpid=0x1234),
    # GetShare SHARED(4) -> DENIED(5) -> SUCCESS retry in loop 1: both
    # retry loops' shapes in one lane; the ppObject re-plant rides every
    # ret (rets_writes lockstep).
    'set16-loop1-share-retry': dict(W, share=[4, 5, 0]),
    # RET-FLIP PROOF (loop 2): GetDeny ret 1 -- deny arm skipped (no
    # m_inControlLastTime write, no ReleaseDeny) but ChangeControl still
    # fires (exe 0x59C21F jne 0x59C24C), mirroring ours' rc==SUCCESS if.
    'set17-loop2-deny-fail': dict(W, narraysz=0, entries=[],
                                  nchars=1, charids=[0x777],
                                  rpid=0x1234, roid=0x888, objtype=49,
                                  gcbp=1, gpid=0x1234, deny=[1]),
    # loop-2 empty-slot escape: nCharacterId == -1 with rc != SUCCESS
    # takes the silent continue (exe 0x59c25d cmp esi,0xffffffff / je
    # 0x59c27e -- no assert), mirroring ours' "if (nCharacterId != -1)"
    # guard; loop 1 in the same lane drives the NULL bucket head
    # (narraysz=1, empty chain -> exe 0x59bf68 je 0x59c0c2 straight to
    # the increment).  One GetShare record (-1, rc=1) per side, then
    # TRUE.
    'set18-loop2-charid-minus1': dict(W, entries=[], nchars=1,
                                      charids=[0xFFFFFFFF], share=[1]),
}
