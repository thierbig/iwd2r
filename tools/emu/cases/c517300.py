"""0x517300 CMoveList::AIUpdate() -- walk the marshal IN list, expire
timed entries, transfer the expired ones into the game area, retrying
on deny.

exe listing /tmp/t97e/517300.asm (end 0x517483, ret 0); ours
CMoveList::AIUpdate compiled at 0x6A8950 (listing
/tmp/t97e/ours-aiupdate.asm); evidence docs/evidence/517300.md.  Shape,
from the listings: while (node = [this+4] != NULL): entry = [node+8],
next = [node], delay = [entry+0x16]; if delay > 0: dec, store, skip
while still > 0; expired: remove the node from the list (exe CObList::
RemoveAt(this, node) 0x7fb3e3 native; ours INLINED unlink 0x6a89a4-
0x6a89cf + sized operator delete 0x404bc4->??3@YAXPAXI@Z + count--),
then CResRef::CopyToString(&entry.sResRef, &sArea) with sArea
inline-inited from exe's empty singleton [0x8c1758] / ours default-ctor
0x4163bf->0x8facf0, build a byval CString temp (exe copy ctor 0x7fc98f
/ ours 0x4141f0->0x8fac10, both running the same temp-dance), GetArea
(game, temp) 0x5b7510 / 0x41628e->0x638bf0, and either AddBack (area
NULL: exe AddTail(game+0x4b00, entry) 0x7fbe4e native; ours
CPtrList::AddTail(game+0x4ac0-derived, entry) 0x41e1ff->0x8fc360 whose
node comes from ours' operator new -- inline_ok stub scripted) or the
deny loop 0x5173a6 / 0x6a8a32: GetDeny(id, TA, &ppObj, -1) on the
array at game+0x372c (exe inline [[0x8cf6dc]+0x1c54]+0x372c, ours real
GetObjectGame + 0x40933b->0x63a480 accessor over the planted blob --
same absolute this via the g2 game_pad) -- ret SHARED(4)/DENIED(5)
je-retry, SUCCESS(0) -> MoveOntoArea([ppObj], area, &entry.pt, facing)
0x766380 / 0x40271b, ReleaseDeny(id, TA, -1) 0x59a010 / 0x41d313,
delete the entry (exe 0x7fc984 inline_ok; ours ??3@YAXPAXI@Z size 0x1a
inline_ok); anything else skips ReleaseDeny/delete and destroys sArea.
NOTE the exe unknown path jmps 0x517469 and skips `mov ebx,edi`
(0x517467): its loop register keeps the already-freed node, so a SECOND
expiring entry would RemoveAt stale ebx -- the documented kept
divergence in src/CMoveList.cpp (ours bounds it), hence the unknown set
uses a SINGLE entry on purpose; a multi-entry unknown set DIFFs by
construction and would only re-measure that waiver.

Geometry: this = the REAL m_cMoveList inside the aux game blob, because
the area-NULL arm re-derives the list through the chitin seam on both
sides (exe `lea ecx,[eax+0x4b00]` 0x51744b -- frozen listing literal;
ours GetObjectGame + live CInfGame::m_cMoveList via layout).  exe
window at game+0x4b00, ours at game+game_pad+0x4ac0 (game_pad =
0x372c - ours m_cObjectArray, plant_g2's seam) -- both fit GAME_SZ.
The window is 0x10 bytes (vtable/head/tail/count); the exe CList free
pointer at rel 0x10 sits OUTSIDE it by design.  NO this_init
re-snapshot (contrast c5170f0): Machine.__init__ zeroes the window and
snaps this_init BEFORE fixture plants, so planted fields drive reads
but stay invisible to the final-state compare; the runtime writes we
compare are the unlink/AddTail head/tail/count updates plus the delay
dec, both sides at the same relative offsets.

CList node-pool waiver (HARD RULE, parked branch parked/clist-pool):
the exe RemoveAt->FreeNode pushes the freed node on its free ring
(node.pNext write) and repoints rel 0x10, both outside the compared
window/heap -- ours frees the node outright and its compat CList keeps
no pool.  Those exe-only 'other'-lane writes are why every set that
removes a node lands as EQUAL(state) instead of a clean EQUAL; NOT
stepped around, waived here per the run prompt.  The AddBack node
itself converges, but by TWO different routes: while the exe ring
still holds the freed node (removal with count > 0), its AddTail pops
it back and ours' inline_ok operator new is scripted to that same
address (aux addrs identical both sides).  Once a removal drives the
count to 0, the exe reinit clears the ring (rel 0x10) AND the block
list (rel 0x14) -- measured writes -- so its AddTail runs NewNode's
alloc path: CPlex::Create 0x7fb7a8 news a 4 + 10*12-byte plex
(m_nBlockSize = 10 at rel 0x18 from the real ctor 0x7fb239, `push 0xa`
at 0x59d06a; plex header is 4 bytes, data() = plex+4, 10 CNodes
threaded back-to-front) through operator new 0x7fc95b -> malloc
0x7e9772 -> KERNEL32 HeapAlloc (IAT 0x8471E8, exe-only inline_ok stub
returning the carved plex), and hands back the ring HEAD after the
back-to-front threading walk -- the FIRST threaded node, plexP + 4
(measured: the exe's final head = plexP + 4 in the area_null run);
ours is scripted to that same address.  All node/plex internals stay
outside the compared 0x10 window.

Walk shape on a TWO-entry AddBack list (the 'addback_two' set): the
loop advances on the SAVED next pointer (exe 0x51732f-0x51733a, ours
0x6a8989 `mov [ebp-0x18],edi`), not on [this+4], so after entry1's
AddBack relinks node1.pNext = node0, the SECOND saved next re-feeds
node0 -- three passes total (e1 AddBack, e2 success, e0 AddBack
through the alloc path: pass 1's ring pop + pass 3's reinit cleared
the ring).  Both sides walk identically; the ga rets [0, p_area]
exhaust to 0 for pass 3, matching the exe (machine.py rets exhausts
to 0).

Stubs: CopyToString/GetArea/GetDeny/ReleaseDeny/MoveOntoArea recorded
(code hooks at the real addresses, ours reached through the
incremental-link thunks into map-resolved symbols); GetArea arg_masks
[0, None] -- its recorded this is the game blob on exe vs game+game_pad
on ours by construction of the seam.  GetDeny/ReleaseDeny carry the
c5170f0 masks ([None,None,0xff,0,None] / [None,None,0xff,None]): ours
loads the TA byte into cl of the accessor-returned ecx (upper bits are
array-ptr garbage, ours listing 0x6a8a44) while exe xor/movzls clean
(0x5173b3); &ppObj is a per-side stack temp.  inline_ok: exe CString
copy ctor 0x7fc98f (VC6 AssignCopy allocates even for len 0; its only
consumer is the stubbed GetArea temp, so a no-op is faithful), exe
entry delete 0x7fc984, ours operator new (scripted) + operator delete,
and the KERNEL32 IAT trio exe-only (0x84713C ret0 / 0x847140 ret1 /
0x847138 ret2) for the CString dtor 0x7fcc1a -- ours never needs IAT
stubs (MSVC2022 intrinsics inline).  GetObjectGame, ours' GetObjectArray
accessor, ours' CString trio, exe RemoveAt/AddTail/NewNode/FreeNode/
Plex dtor (Plex ptr at rel 0x14 is 0 in the zeroed window -> 0x7fb7c8
NULL-safe) all run NATIVE, un-hooked.

Precedents: c5170f0 (GetDeny/ReleaseDeny stubs + masks, g2 seam,
entry/node preseed pack(2)), c487d10 (KERNEL32 IAT trio, CString
singleton plants), c405f60 (g2 constants, W/SETS shape), g2.py seam
(c580b30/c578ab0 rule).

Expected verdict: EQUAL per set; sets whose entries expire land as
EQUAL(state) on the CList pool waiver above (write-seq-only 'other'
diffs); 'empty' and 'delay_skip' are clean EQUALs (no removal).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CMoveList::AIUpdate',
    'short': 'CMoveList::AIUpdate',
    'exe': 0x517300,
    'ours': 'CMoveList::AIUpdate',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {
        'cts_orig': 0x78A9F0,
        'cts_ours': ('map', '?CopyToString@CResRef@@QBEXAAVCString@@@Z'),
        'ga_orig': 0x5B7510,
        'ga_ours': ('map', '?GetArea@CInfGame@@QAEPAVCGameArea@@VCString@@@Z'),
        'gd_orig': 0x599C70,
        'gd_ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rd_orig': 0x59A010,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'moa_orig': 0x766380,
        'moa_ours': ('map', '?MoveOntoArea@CGameSprite@@QAEXPAVCGameArea@@ABVCPoint@@F@Z'),
        'opnew_ours': ('map', '??2@YAPAXI@Z'),
        'opdel_ours': ('map', '??3@YAXPAXI@Z'),
        'copyctor_orig': 0x7FC98F,
        'exedel_orig': 0x7FC984,
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'shr_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'den_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    import g2

    BLK_PTR[0] = BLK_LO
    g2.AUX_PTR[0] = g2.AUX_LO

    entries = inp['entries']
    k = len(entries)
    pdb = None
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')

    # G2 seam first: the aux game blob is also WHERE this lives.  The
    # m_cMoveList offset: exe reads game+0x4b00 inline (frozen listing
    # literal, `lea ecx,[eax+0x4b00]` 0x51744b); ours the live nested
    # member.  game_pad puts ours' m_cObjectArray at the exe's +0x372c
    # so every accessor lands on the same array; the same pad drags
    # ours' list to game+0x4b10, inside its own this-window mapping.
    if side == 'ours':
        offs = g2.ours_g2_offsets(pdb)
        mcl = layout.nested_offset(pdb, 'CInfGame', ('m_cMoveList',))
        pad = g2.EXE_ARRAY_OFF - offs['arr']
    else:
        offs = None
        mcl = 0x4B00
        pad = 0
    assert 0 <= pad and pad + mcl + 0x10 <= g2.GAME_SZ

    # Machine.__init__ zeroes + snapshots the this window AT CTOR TIME
    # (machine.py 201/204), but the real window lives in the aux game
    # blob, which only exists after mem_map(AUX).  So: ctor with a
    # placeholder BLK scratch window, map AUX, then redo the zero+snap
    # at the REAL address BEFORE any plant -- byte-identical to a ctor
    # at the real address (zeroed window, this_init = zeros), and the
    # plants that follow still drive reads only (no 487D10-style
    # plant-visible-to-state compare).
    m = Machine(side, pe, addrs[side], 'thiscall', BLK_LO, 0x10, [])

    m.uc.mem_map(g2.AUX_LO, g2.AUX_SZ)
    chitin = g2.aux_alloc(g2.CHITIN_SZ)
    game = g2.aux_alloc(g2.GAME_SZ)
    this_addr = game + pad + mcl
    m.this_addr = this_addr
    m.uc.mem_write(this_addr, b'\x00' * 0x10)
    m.this_init = bytes(m.uc.mem_read(this_addr, 0x10))
    g2.plant_g2(m, side, addrs, game, chitin,
                {'tstop': 0, 'tcast': 0}, offs=offs)

    # The deny-loop constants -- TRUE values (exe in-image bytes
    # 0x85186c/70/71/73; ours planted because ours' file image is not
    # what the emu mapping shows).
    if side == 'orig':
        suc, shr, den, ta = 0x85186C, 0x851870, 0x851871, 0x851873
    else:
        suc = addrs['suc_ours']
        shr = addrs['shr_ours']
        den = addrs['den_ours']
        ta = addrs['ta_ours']
    m.uc.mem_write(suc, bytes([0]))
    m.uc.mem_write(shr, bytes([4]))
    m.uc.mem_write(den, bytes([5]))
    m.uc.mem_write(ta, bytes([0]))

    # Entries preseeded on the HEAP, IDENTICAL order both sides (the
    # lane is compared: the delay dec at entry+0x16 is a measured
    # write).  Their LIST NODES go to AUX instead: the exe FreeNode
    # pushes node.pNext on its free ring -- an ours-never-makes write
    # that must not touch the compared heap (waiver in the docstring).
    # spr/pArea are scratch blobs (never dereferenced: MoveOntoArea and
    # GetArea are stubbed; spr is the recorded ppObj out-value and
    # MoveOntoArea this, identical values both sides).
    entries_h = []
    inodes = []
    for e in entries:
        body = (struct.pack('<i', e['id'])
                + e['resref'][:8].ljust(8, b'\x00')
                + struct.pack('<ii', *e['pt'])
                + bytes([e['facing'] & 0xFF])
                + b'\x00'                  # pack(2) pad byte at +0x15
                + struct.pack('<i', e['delay']))
        assert len(body) == 0x1A
        ent = m.preseed_heap(0x1B, body, 0)
        nd = g2.aux_alloc(0x10)
        entries_h.append(ent)
        inodes.append(nd)
    for i, nd in enumerate(inodes):        # chain pNext AND pPrev: both
        nxt = inodes[i + 1] if i + 1 < k else 0   # sides' unlink reads both
        prv = inodes[i - 1] if i else 0
        m.uc.mem_write(nd, struct.pack('<III', nxt, prv, entries_h[i]))

    spr = blk_alloc(0x20)
    p_area = blk_alloc(4)

    # The exe CList ctor sets m_nBlockSize = 10 at rel 0x18 (0x7fb239
    # called with `push 0xa` from CMoveList's owner, 0x59d06a-0x59d076).
    # ours' compat stores but never uses the value (compat/mfc_list.h:40
    # -- single-node news), so the plant mirrors the real ctor on both
    # sides without changing ours' shape.  It matters only on the alloc
    # path: when a removal drives the count to 0 the exe reinit clears
    # the free ring (rel 0x10) AND m_pBlocks (rel 0x14) -- measured
    # 'other' writes -- so the next AddTail -> NewNode 0x7fb2c1 ->
    # CPlex::Create 0x7fb7a8 news a 4 + 10*12-byte plex and hands back
    # its ring head after the back-to-front threading, i.e. the FIRST
    # threaded node plex + 4.  Carved so that address is mapped; rel
    # 0x10/0x14/0x18 all sit OUTSIDE the 0x10 window.
    plexP = g2.aux_alloc(4 + 12 * 10)

    # IN list fields (window rel 4/8/0xc) and the exe pool fields at
    # rel 0x10/0x14/0x18 (outside the window; the runtime
    # FreeNode/NewNode ring and plex traffic there is the waived pool
    # delta).
    w = m.uc.mem_write
    w(this_addr + 0x04, struct.pack('<I', inodes[0] if k else 0))
    w(this_addr + 0x08, struct.pack('<I', inodes[-1] if k else 0))
    w(this_addr + 0x0C, struct.pack('<I', k))
    w(this_addr + 0x10, struct.pack('<I', 0))
    w(this_addr + 0x14, struct.pack('<I', 0))
    w(this_addr + 0x18, struct.pack('<I', 10))

    m.add_stub({'name': 'CResRef::CopyToString', 'kind': 'code',
                'addr': addrs['cts_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    ga = {'name': 'CInfGame::GetArea', 'kind': 'code',
          'addr': addrs['ga_' + side], 'conv': 'thiscall',
          'nargs': 1, 'pop': 4, 'default': {'ret': p_area},
          'arg_masks': [0, 0]}    # this: game vs game+game_pad; arg0 is
          # the byval CString's m_pchData pushed as garbage by BOTH sides
          # (exe: `push ecx` 0x517374 carries the ecx the stubbed
          # CopyToString preserved, i.e. &entry.sResRef; ours: `push ecx`
          # 0x6a89fb carries native GetObjectGame's clobbered ecx).  With
          # the real ctor the temp would be a per-side fresh allocation,
          # so the value can never match -- masked, c475dc0 precedent.
    if inp['area'] == 'mixed':             # entry1 NULL -> AddBack,
        ga['rets'] = [0, p_area]           # entry2 ok -> success arm
    elif inp['area'] == 'null':
        ga['default'] = {'ret': 0}
    m.add_stub(ga)

    gd = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
          'addr': addrs['gd_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          'arg_masks': [None, None, 0xFF, 0, None]}
    if inp['deny'] == 'unknown':
        gd['default'] = {'ret': 3}         # skip arm, no ppObj write
    else:
        gd['default'] = {'writes': [(2, [spr])], 'ret': 0}
        if inp['deny'] == 'retry':
            gd['rets'] = [4]
        elif inp['deny'] == 'double-retry':
            gd['rets'] = [4, 5]
    m.add_stub(gd)

    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['rd_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})
    m.add_stub({'name': 'CGameSprite::MoveOntoArea', 'kind': 'code',
                'addr': addrs['moa_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0}})

    if side == 'orig':
        # VC6 CString copy ctor deep-path (AssignCopy->AllocBuffer even
        # for len 0); its only consumer is the stubbed GetArea temp, so
        # the no-op stub is faithful to what the arm observes.
        m.add_stub({'name': 'CString::CString(copy)', 'kind': 'code',
                    'addr': addrs['copyctor_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'operator delete(entry)', 'kind': 'code',
                    'addr': addrs['exedel_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
        # KERNEL32 IAT trio for the CString dtor 0x7fcc1a (unbound slots
        # hold IMPORT_BY_NAME RVAs; stdcall 1-arg needs pop 4 -- the
        # c47e970 lesson).  exe-only: ours never needs IAT stubs.
        for addr, ret in ((0x84713C, 0), (0x847140, 1), (0x847138, 2)):
            m.add_stub({'name': 'KERNEL32 IAT %#x' % addr, 'kind': 'iat',
                        'addr': addr, 'conv': 'cdecl', 'nargs': 1,
                        'pop': 4, 'inline_ok': True,
                        'default': {'ret': ret}})
        # KERNEL32 HeapAlloc (IAT 0x8471E8, pefile-confirmed): the alloc
        # path bottoms out NewNode -> CPlex::Create 0x7fb7a8 -> operator
        # new 0x7fc95b -> malloc 0x7e9772 -> `push 0; push [0xa19c20];
        # call [0x8471e8]` at 0x7e988f-0x7e989d.  Unbound, the slot holds
        # the IMPORT_BY_NAME RVA as a VA -> jumps into mid-instruction
        # 0x4a3a90 -> UC_ERR_READ_UNMAPPED (the c47e970 lesson, second
        # verse).  stdcall 3-arg needs pop 12; the ret is the carved
        # plex so the exe's pop -- the ring head after the back-to-front
        # threading -- lands at plexP + 4, the exact address ours'
        # scripted operator new hands its AddTail on this path.
        m.add_stub({'name': 'KERNEL32 HeapAlloc', 'kind': 'iat',
                    'addr': 0x8471E8, 'conv': 'cdecl', 'nargs': 3,
                    'pop': 12, 'inline_ok': True,
                    'default': {'ret': plexP}})
    else:
        # The node ours' AddTail must receive, mirroring the exe: while
        # the exe ring still holds the freed node (count > 0 removal),
        # its AddTail pops it back -- hand ours the same address.  A
        # count -> 0 removal instead reinit-clears ring+blocks, so the
        # exe's NewNode allocates a fresh plex and pops its LAST
        # threaded node plexP + 4 + 12*9 (4-byte plex header, 10 nodes)
        # -- exactly what the scripted HeapAlloc ret produces there.
        if inp['area'] == 'mixed':
            # call 1: the exe ring still holds the freed node0 (count > 0
            # removal), its AddTail pops it back -- hand ours the same
            # address.  call 2 (the third loop pass re-feeds node0 after
            # entry2's relink; see the walk note below): node0 was
            # re-freed into a ring that the count -> 0 reinit then
            # cleared, so the exe's NewNode allocates a fresh plex and
            # pops its FIRST threaded node, plexP + 4 (4-byte plex
            # header, 10 nodes threaded back-to-front: the walk starts
            # at plexP + 4 + 12*9 and pushes each node ONTO THE RING
            # FRONT, so m_pNodeFree ends at plexP + 4) -- exactly what
            # the scripted HeapAlloc ret produces there.
            opnew_rets = [inodes[0], plexP + 4]
        elif inp['area'] == 'null':
            opnew_rets = [plexP + 4]
        else:
            opnew_rets = []
        m.add_stub({'name': 'operator new', 'kind': 'code',
                    'addr': addrs['opnew_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0},
                    'rets': opnew_rets})
        # sized delete x2 sites: the unlinked node (0xc) and the entry
        # (0x1a) -- both no-ops, matching the exe 0x7fc984 stub.
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['opdel_ours'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
    return m


E1 = dict(id=0x1111, resref=b'AR1000\x00\x00', pt=(100, 80),
          facing=0, delay=0)
E2 = dict(id=0x2222, resref=b'AR4103\x00\x00', pt=(-300, 250),
          facing=1, delay=0)

W = dict(entries=[dict(E1)], deny='success', area='ok')

SETS = {
    # k=0: head NULL -> straight to the epilogue (0x517327 / 0x6a897f).
    'empty': dict(W, entries=[]),
    # delay 5 -> dec to 4, still > 0 -> skip (0x51734a / 0x6a899e).
    'delay_skip': dict(W, entries=[dict(E1, delay=5)]),
    # delay 1 -> dec to 0 -> falls through, expires THIS pass.
    'delay_one': dict(W, entries=[dict(E1, delay=1)]),
    # delay -1 -> the pre-dec jle skips the dec, expires immediately.
    'delay_neg': dict(W, entries=[dict(E1, delay=-1)]),
    # One entry, SUCCESS first try: remove + MoveOntoArea/ReleaseDeny.
    'single_success': dict(W),
    # GetArea -> NULL: AddBack path (remove then AddTail back).  The
    # only alloc-path set: the removal drives the count 1 -> 0, the
    # exe reinit clears ring+blocks, and its AddTail allocates a fresh
    # plex (see the waiver paragraph) while ours news its node.
    'area_null': dict(W, area='null'),
    # Two entries, SUCCESS both: the tail-advance and the bidirectional
    # unlink on the second node.
    'two_success': dict(W, entries=[dict(E1), dict(E2)]),
    # entry1 NULL -> AddBack, entry2 ok.  The saved-next walk then
    # re-feeds node0 for a third pass (AddBack relinked node1.pNext,
    # see the docstring walk note): counts 2 -> 1 (remove e1, ring
    # keeps node0) -> 2 (AddTail pops the just-freed node0) -> 1
    # (remove e2, success arm, no AddTail) -> 0 (remove e0, reinit) ->
    # 1 (AddTail alloc path, pops plex + 4).  ours' opnew rets hand
    # out node0 then plexP + 4 to mirror the exe ring pop and plex
    # pop.
    'addback_two': dict(W, entries=[dict(E1), dict(E2)], area='mixed'),
    # SHARED (4) once -> retry, then SUCCESS.
    'retry': dict(W, deny='retry'),
    # SHARED then DENIED (5) -> retry twice, then SUCCESS.
    'double_retry': dict(W, deny='double-retry'),
    # UNKNOWN deny -> sArea dtor only, NO ReleaseDeny/delete.  SINGLE
    # entry on purpose: the exe skips `mov ebx,edi` (0x517467) here, so
    # a second expiring entry would RemoveAt its stale freed node --
    # the documented kept divergence in src/CMoveList.cpp.
    'unknown_single': dict(W, deny='unknown'),
}
