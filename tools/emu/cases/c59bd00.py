"""c59bd00 -- CGameRemoteObjectArray::ChangeControlOnLoadArea (exe 0x59BD00).

Differential emu case: drives both lanes over the per-area control
change recorded on area load -- the record append (CResRef name copy,
playerNum/firstObject slots, m_nControlsAreaChanged++) plus the object
walk from m_nFirstObject to m_nNextObjectId-1 (FindObjectId, GetShare
retry, field reads, ReleaseShare, optional GetDeny/ReleaseDeny sprite
arm, ChangeControl tail call).

exe lane (0x59BD00, ret 4, thiscall; real extent 0x59BD00..0x59BF2F,
560 bytes -- the TSV size column says 136, stale):
  UTIL_ASSERT(pArea != NULL): push pArea/0x8A8738/0x8B019C/0x866;
    UtilAssert 0x780C00 (cdecl pop 0, noreturn), caller cleans.
  hosting gate: mov eax,[0x8CF6D8] (g_pChitin); mov cl,[eax+0x1033];
    TEST CL,CL (ANY nonzero hosts, 0x59BD2E) -> shared FALSE epilogue
    at 0x59BD38 (xor eax; ret 4) also used by the GetShare bail.
  UTIL_ASSERT(m_nControlsAreaChanged < MAX_AREAS_CHANGED): cmp word
    [ebp+0x10],6 / jl / UtilAssert(...,0x8B04E8,...,0x872=2162).
  record: ebx=[gbc 0x8CF6DC -> +0x1C54 CInfGame] -> ebx=[edi+0x422]
    initialAreaID; ax word [edx+0x3756] = m_nNextObjectId (object array
    embedded at CInfGame+0x372C, +0x2A); esi=[edi+0x426] firstObject.
    CResRef::operator= 0x78AC30 (thiscall ret 8, ECX=&names[n], stack
    dead-temp dst2 + &src) into [ebp+n*8+0x12]; then [ebp+eax*4+0x42]
    playerNum, word [ebp+edx*2+0x5A] firstObject, inc word [ebp+0x10].
  loop (do-while on objectID vs lastObjectID, saved [esp+0x18]):
    FindObjectId 0x59ABD0 (receiver = object array lea [eax+0x372C]),
    -1 -> next iteration; GetShare 0x599A50 (push -1, &ppObject, 0,
    loid) with SHARED(4)/DENIED(5) retry; rc not SUCCESS -> FALSE.
    field reads off the shared pObject: [ecx+0x62] m_remotePlayerID,
    [ecx+0x66] m_remoteObjectID, virtual call [eax+0x24]
    GetVertListType, virtual call [edx+4] GetObjectType; ReleaseShare
    0x599E70.  remotePlayerID == initialAreaID gates the sprite arm:
    objectType == [0x84C507] (TYPE_SPRITE 49) -> GetDeny 0x599C70 with
    the same retry shape, SUCCESS -> mov byte [edx+0x712F]
    m_inControlLastTime=1 + ReleaseDeny 0x59A010.  bLocalControl =
    (listType == [0x84C50E] LIST_FLIGHT 2) | (objectType == [0x84C504]
    TYPE_OBJECT_MARKER 64); ChangeControl 0x59B350 (thiscall pop 20:
    remotePlayerID, remoteObjectID, m_idLocalPlayer [chitin+0x104C],
    localObjectID, bLocal) then falls through to the loop tail
    (inc/cmp/jne) -> mov eax,1; ret 4.

ours lane (CGameRemoteObjectArray::ChangeControlOnLoadArea,
CGameRemoteObjectArray.cpp:588): same compiled member offsets (this
block +0x10/+0x12 stride 8/+0x42 stride 4/+0x5A stride 2 resolved live
from the build PDB, same as c59b4d0) with absorbed inline_ok shapes:
  - hosting: ours calls the real out-of-line
    CNetwork::GetSessionHosting (`return m_bIsHost;`, CNetwork.cpp:2844
    -- the raw BOOLEAN byte, truthy like exe's test-not-zero inline
    read) -> one-sided inline_ok watch, c59bb40 pattern.
  - CResRef::operator=: exe 0x78AC30 vs ours ??4CResRef@@QAE?AV0@ABV0@@Z
    -- ONE copy_ecx2 stub spec serves both sides (machine.py documents
    this exact pair); inline_ok, the write lane carries the comparison.
  - ours' GetObjectGame/GetObjectArray accessors run real and unwatched
    -- unwatched real calls produce no compared events (c405f60).
  - ours' object reads go through the same planted fake-object vtable:
    virtual dispatch [obj]+0x4 (GetObjectType) and +0x24
    (GetVertListType) to shared STUB_PAGE vstubs (both slots +0/+0x4
    planted so either codegen routes identically).
  - exe reads TYPE_OBJECT_MARKER/TYPE_SPRITE/LIST_FLIGHT straight from
    its own .rdata statics (0x84C504=64, 0x84C507=49, 0x84C50E=2) --
    the mapped PE image already carries them; ours compares the same
    constants from its own statics, so no image lane is needed.

The compared pins: FindObjectId/GetShare/GetDeny/ReleaseShare/
ReleaseDeny/ChangeControl call records with their arguments (this
masked, loid compared, flags byte masked 0xFF per Task 165, &ppObject
stack cell masked), the returned BOOL, the written record
(names[0]/playerNum[0]/firstObject[0] + m_nControlsAreaChanged) and
the m_inControlLastTime byte.  GetShare/GetDeny plant *ppObject
through rets_writes (slot 2 = the &ppObject stack cell, c430980
pattern) so the post-call field reads see the fake object.  Set6 flips
FindObjectId's ret to -1 -- the control-flow-driving stub-ret proof
(same lane as set1, no GetShare/ChangeControl records, no deny arm);
set10 flips the hosting gate; set12/set13 halt noreturn inside the two
assert arms.
"""
import struct
from pathlib import Path

CASE = {
    'name': 'CGameRemoteObjectArray::ChangeControlOnLoadArea',
    'short': 'RemObjArray::ChgOnLoadArea',
    'exe': 0x59BD00,
    'ours': 'CGameRemoteObjectArray::ChangeControlOnLoadArea',
    'convention': 'thiscall',
    'this_class': 'CGameRemoteObjectArray',
    'this_size': 0x86,
    'members': (),
    'field_mapped': True,
    'returns': 'u32',
    'extra': {
        # compared pairs (stubbed both sides, call records compared)
        'fid_orig': 0x59ABD0,
        'fid_ours': ('map', '?FindObjectId@CGameObjectArray@@QAEHF@Z'),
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
        # CResRef::operator= -- one copy_ecx2 spec serves both sides,
        # inline_ok; the write lane carries the comparison.
        'resrefop_orig': 0x78AC30,
        'resrefop_ours': ('map', '??4CResRef@@QAE?AV0@ABV0@@Z'),
        # one-sided: exe reads the hosting byte inline (test cl,cl at
        # 0x59BD2E); ours calls the real out-of-line getter.
        'gsh_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
        # planted globals (slot addresses, per side)
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbc_orig': 0x8CF6DC,
        'gbc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
}

# exe-frozen cross-class offsets, planted fixed on BOTH sides -- each
# pinned by a committed case: chitin +0x1033 hosting / +0x104C
# m_idLocalPlayer (c59bb40), gbc -> CInfGame +0x1C54 and the object
# array embedded at CInfGame+0x372C with m_nNextObjectId at +0x2A
# (c430980).  ours' CGameRemoteObjectArray/CGameArea/CGameObject/
# CGameSprite members resolve live from the build PDB below.
CHITIN_HOST = 0x1033
CHITIN_IDLP = 0x104C
GBC_CIGAME = 0x1C54
CIG_OBJARR = 0x372C
GOA_NNEXT = 0x2A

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
        narea, name0, pnum0, fobj0 = 0x10, 0x12, 0x42, 0x5A
        resref, iniarea, firstobj = 0x1F0, 0x422, 0x426
        rpid, roid, incl = 0x62, 0x66, 0x712F
        objarr = CIG_OBJARR
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off = layout.our_offsets(pdb, 'CGameRemoteObjectArray')
        narea = off['m_nControlsAreaChanged'][0]
        name0 = off['m_psControlsAreaChangedName'][0]
        pnum0 = off['m_pnControlsAreaChangedPlayerNum'][0]
        fobj0 = off['m_pnControlsAreaChangedFirstObject'][0]
        ga = layout.our_offsets(pdb, 'CGameArea')
        resref = ga['m_resRef'][0]
        iniarea = ga['m_nInitialAreaID'][0]
        firstobj = ga['m_nFirstObject'][0]
        go = layout.our_offsets(pdb, 'CGameObject')
        rpid = go['m_remotePlayerID'][0]
        roid = go['m_remoteObjectID'][0]
        gs = layout.our_offsets(pdb, 'CGameSprite')
        incl = gs['m_inControlLastTime'][0]
        ci = layout.our_offsets(pdb, 'CInfGame')
        objarr = ci['m_cObjectArray'][0]

    # the fake sprite object lives in the PRESEEDED HEAP, not the block
    # arena: it spans 0x7130 bytes (the m_inControlLastTime byte at
    # +0x712F), which alone would blow the 32 KiB block area -- and heap
    # writes are a compared final-state region while block writes are
    # 'other' (invisible), so the deny-arm byte write could otherwise
    # hide a real DIFF.  Same size/content/pointer both sides -> same
    # raw heap offsets in the write log.
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x86)
    parea = blk_alloc(0x430) if inp.get('parea', True) else 0
    chitin = blk_alloc(0x1050)          # fields through +0x1050
    gbc = blk_alloc(0x1C58)             # m_pGame at +0x1C54
    pgame = blk_alloc(0x3758)           # objarr +0x372C, nNextId +0x2A

    # NULL pArea: Machine zero-fills every arg block (and 'ref' would push
    # the block base), so a 0 base would fault mem_write(0, ...) in the
    # harness.  Hand it a mapped 4-byte scratch block instead and use
    # 'val' — the block's zeroed first dword is what gets pushed, i.e. a
    # real NULL pointer on the stack like the exe caller's.
    if parea:
        args = [('pArea', parea, 4, 'ref')]
    else:
        args = [('pArea', blk_alloc(4), 4, 'val')]
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x86, args)

    obj = bytearray(0x7130)
    obj[0:4] = struct.pack('<I', VT)
    obj[rpid:rpid + 4] = struct.pack('<I', inp['rpid'])
    obj[roid:roid + 4] = struct.pack('<I', inp['roid'])
    pobj = m.preseed_heap(0x7130, bytes(obj), 1)

    # ---- fixture plants (identical VALUES both sides) ----
    for base, size in ((this, 0x86), (chitin, 0x1050), (gbc, 0x1C58),
                       (pgame, 0x3758)):
        m.uc.mem_write(base, b'\xCC' * size)
    if parea:
        m.uc.mem_write(parea, b'\xCC' * 0x430)
        name = inp['resref'].ljust(8, b'\0')[:8]
        m.uc.mem_write(parea + resref, name)
        m.uc.mem_write(parea + iniarea, struct.pack('<I', inp['initArea']))
        m.uc.mem_write(parea + firstobj, struct.pack('<I', inp['first']))
    m.uc.mem_write(this + narea, struct.pack('<H', inp['nchg']))
    m.uc.mem_write(chitin + CHITIN_HOST, bytes([inp['hosting'] & 0xFF]))
    m.uc.mem_write(chitin + CHITIN_IDLP, struct.pack('<I', inp['idlp']))
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(addrs['gbc_' + side], struct.pack('<I', gbc))
    m.uc.mem_write(gbc + GBC_CIGAME, struct.pack('<I', pgame))
    m.uc.mem_write(pgame + objarr + GOA_NNEXT,
                   struct.pack('<H', inp['nextid']))
    m.uc.mem_write(pobj, struct.pack('<I', VT))
    m.uc.mem_write(pobj + rpid, struct.pack('<I', inp['rpid']))
    m.uc.mem_write(pobj + roid, struct.pack('<I', inp['roid']))
    # m_inControlLastTime stays 0x00 unless the sprite arm really writes
    # it -- unwritten sets compare the zero fill on both sides.
    m.uc.mem_write(VT + 0, struct.pack('<I', OTV))
    m.uc.mem_write(VT + 4, struct.pack('<I', OTV))
    m.uc.mem_write(VT + 0x24, struct.pack('<I', VLTV))

    # ---- compared pairs (call records + args compared) ----
    m.add_stub({'name': 'CGameObjectArray::FindObjectId', 'kind': 'code',
                'addr': addrs['fid_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                # SHORT objectID: the loop word is pushed with dead high
                # bits (Task 165) -> compare at declared width.
                'arg_masks': [0, 0xFFFF],
                'rets': list(inp['findid']),
                'default': {'ret': 0xFFFFFFFF}})
    for nm, key in (('CGameObjectArray::GetShare', 'share'),
                    ('CGameObjectArray::GetDeny', 'deny')):
        m.add_stub({'name': nm, 'kind': 'code',
                    'addr': addrs[key + '_' + side], 'conv': 'thiscall',
                    'nargs': 4, 'pop': 16,
                    # idx2 = flags byte (ours pushes garbage high bits,
                    # Task 165); idx3 = &ppObject stack cell, a per-side
                    # address -> masked.  loid + INFINITE compared.
                    'arg_masks': [0, None, 0xFF, 0, None],
                    'rets': list(inp[key]),
                    # real callee stores *ppObject = pObject: write the
                    # fake object through the &ppObject stack slot so the
                    # post-call field reads see it (c430980 pattern).
                    'rets_writes': [[(2, [pobj])] for _ in inp[key]],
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
                # idx5 = bLocalControl BOOLEAN byte (garbage high bits
                # on ours, Task 165); the four id args pin the field
                # reads and the m_idLocalPlayer plant.
                'arg_masks': [0, None, None, None, None, 0xFF],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CUtil::UtilAssert',
                'kind': 'code', 'addr': addrs['assert_' + side],
                'conv': 'cdecl', 'nargs': 4, 'pop': 0, 'noreturn': True,
                # arg0 flag + arg1 file ptr are image literals (differ by
                # side); arg3 is the __LINE__ literal (exe 2150/2162 vs
                # ours' own lines) -- masked.  The message string is the
                # pin (arg2), same as c59b4d0/c4c7740.
                'arg_masks': [0, 0, None, 0],
                'arg_cstr': [False, False, True, False],
                'default': {'ret': 0}})
    # virtuals off the planted fake-object vtable: defaults are the
    # per-set objectType / listType the lanes compare against their own
    # statics after the calls.
    m.add_stub({'name': 'CGameObject::GetObjectType (vstub)',
                'kind': 'code', 'addr': OTV, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp['objtype']}})
    m.add_stub({'name': 'CGameObject::GetVertListType (vstub)',
                'kind': 'code', 'addr': VLTV, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp['listtype']}})
    # codegen-shape helper: CResRef::operator= (exe 0x78AC30 = ours
    # ??4CResRef, same ABI: ECX dst1, dead-temp dst2, src; ret 8).
    m.add_stub({'name': 'CResRef::operator=', 'kind': 'code',
                'addr': addrs['resrefop_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'action': 'copy_ecx2',
                'arg_masks': [None, 0, 0], 'inline_ok': True})
    # one-sided: exe inlines the hosting byte read; ours calls the real
    # getter -- inline_ok absorbs the asymmetry (c59bb40 verbatim).
    if not exe_side:
        m.add_watch({'name': 'CNetwork::GetSessionHosting',
                     'addr': addrs['gsh_ours'], 'conv': 'thiscall',
                     'nargs': 0, 'inline_ok': True})

    return m


W = dict(resref=b'AR4000', initArea=0x20001, first=0x30, nextid=0x31,
         hosting=1, idlp=0x1234, nchg=0, rpid=0x20001, roid=0x555,
         objtype=49, listtype=0, findid=[0x1001], share=[0], deny=[0],
         parea=True)

SETS = {
    # one sprite iteration: record written (names[0] via CResRef op=,
    # playerNum[0]=initialAreaID, firstObject[0]=m_nFirstObject,
    # m_nControlsAreaChanged 0->1), GetDeny SUCCESS ->
    # m_inControlLastTime byte 0xCC->1 + ReleaseDeny, ChangeControl with
    # bLocal=0 (listType 0, objectType 49), loop exits TRUE.
    'set1-happy-sprite': dict(W),
    # TYPE_OBJECT_MARKER: bLocal=1 and the sprite arm never runs (no
    # GetDeny/ReleaseDeny records).
    'set2-marker-local': dict(W, objtype=64),
    # LIST_FLIGHT on a non-sprite object: bLocal=1, still no deny arm.
    'set3-flight-local': dict(W, objtype=7, listtype=2),
    # neither marker nor flight: bLocal=0.
    'set4-plain-false': dict(W, objtype=7),
    # remote player != area owner: ReleaseShare only -- no deny arm, no
    # ChangeControl; still TRUE with the record written.
    'set5-rpid-mismatch': dict(W, rpid=0x9999),
    # FindObjectId -1: iteration skipped entirely.  Ret-flip proof vs
    # set1 (same lane, only the stub ret differs): no GetShare /
    # ChangeControl records, no field reads, m_inControlLastTime stays
    # 0xCC; the record append still happened.
    'set6-findid-skip': dict(W, findid=[0xFFFFFFFF]),
    # two loop iterations: first FindObjectId -1 (skip), second full
    # sprite path for localObjectID 0x1002.
    'set7-two-iters': dict(W, nextid=0x32, findid=[0xFFFFFFFF, 0x1002]),
    # GetShare SHARED(4) then DENIED(5) then SUCCESS: both retry loops
    # in one lane; the ppObject re-plant rides every ret.
    'set8-rc-retry': dict(W, share=[4, 5, 0]),
    # GetShare rc 1 (not SUCCESS/SHARED/DENIED): bail FALSE -- the
    # record + counter writes already happened, ChangeControl never runs.
    'set9-bail-rc': dict(W, share=[1]),
    # not hosting: FALSE before any record write (gate flip; the 0xCC
    # name/playerNum/firstObject fills survive on both sides).
    'set10-not-hosting': dict(W, hosting=0),
    # hosting byte 2: exe gates with test-not-zero (0x59BD2E) and ours'
    # GetSessionHosting returns the raw BOOLEAN byte -- both proceed.
    'set11-host-truthy': dict(W, hosting=2),
    # pArea NULL -> UtilAssert noreturn both sides (exe line 2150 /
    # ours' own line, masked; "pArea != NULL" string is the pin).
    'set12-area-null': dict(W, parea=False),
    # m_nControlsAreaChanged == MAX_AREAS_CHANGED -> second assert,
    # noreturn both sides (exe line 2162 / ours' own, masked).
    'set13-nchg-full': dict(W, nchg=6),
    # GetDeny rc 1: no m_inControlLastTime write, no ReleaseDeny, but
    # ChangeControl still fires with bLocal=0.
    'set14-deny-fail': dict(W, deny=[1]),
}
