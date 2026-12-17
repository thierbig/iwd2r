"""emu case 0x481EB0 CGameContainer::RemoveItem(bool) (ours 0x543830).

Container item removal: find the slot-th entry of m_lstItems, hand its
CItem* to CInfGame::AddDisposableItem, on map AR6051 also call
sub_480480(slot, item), unlink+free the node, then build a
CMessageContainerAddItem(container id, item copy, slot, TRUE) and queue
it through the chitin message handler.

Waivers (all listing-verified against /tmp listings of both sides):

1. The exe MFC list machinery runs REAL: CTypedPtrList FindIndex
   0x7FB6C0 (callee `ret 4`) walks the hand-built node, RemoveAt
   0x7FB3E3 does the head/tail surgery, and on the last node FreeNode
   0x7FBE35 chains the node onto m_pNodeFree, decrements the count, and
   (count==0) calls 0x7FB278, whose block walk (0x7FB7C8) is
   NULL-tolerant with m_pBlocks=0 and ends zeroing count/m_pNodeFree/
   tail/head -- so the exe list region converges to all zeros, exactly
   what ours' inline walk + inline head/tail surgery + ??3 stub leaves
   behind (ours writes [0x60C]/[0x610]/[0x614]; the recorded run writes
   replay onto all-zero snapshots, so zero-at-0x5B2 == zero-at-0x60C).
   No MFC list stubs exist here and nothing depends on the PARKED
   compat/mfc_list.h free-node recycle.
2. The CItem ctor/dtor get a plain entry stub on BOTH sides (ret this
   via ecx): the exe CItem ctor 0x4E7840 builds an embedded object
   collection (helper 0x7E79D2, element callback 0x7A8E20 writing
   vtable 0x85E6C8) that dereferences the live game-singleton global
   0x9060EC and reaches g_pBaldurChitin [0x8CF6D8] -> 0x7AB130 ->
   indirect call [0x8472CC]; the dtor 0x4E8180 (vtable 0x84CED0) runs
   the same helper with the same callback.  No fixture can plant that
   chain faithfully, and stubbing only the exe side would leave ours'
   real ctor writing its init values into a stack temp the exe side
   no longer writes -- so both sides are stubbed symmetrically and
   both payloads stay zero (identical-zero replays are invisible in
   the state compare).  The rest of the message payload is REAL:
   exe inline field writes + RTTI-guarded copy 0x4E8350 (runs real on
   the zero blobs -- fresh items carry an EMPTY CResRef, so its
   resource-manager branch at 0x4E83CB, which would call
   [chitin+0x542] -> 0x786df0, stays off) + inline CMessage dtor-free
   tail; ours real CMessageContainerAddItem ctor 0x66D510 (its
   internal CItem construction lands on the same stubbed ctor
   address).  vptr_norm zaps the message vptr writes (exe 0x847B40 /
   0x848F60, ours' own) since the images differ.
   KNOWN-DIVERGENCE ('ar6051-found'/'other-found'/'miss-empty' heap
   tail, kept on purpose): ours allocates 0xFC bytes for the message
   with slot word at +0xF8 and flag byte at +0xFA, the exe allocates
   0xFE with slot at +0xFA and flag at +0xFC.  Root cause, measured
   (build-PDB read + exe scan, 2026-12-09): ours sizeof(CItem) = 0xEC
   (cResRef at +8, m_nAbilities at +0x10, m_useSound at +0x20,
   m_numSounds at +0xE8) vs exe 0xEE (vptr at 0, cResRef at +0xC,
   m_nAbilities at +0x14, m_numSounds at +0xEC; operator new(0xEE)
   before the CItem ctor at 0x4EC9DF -> 0x7FC95B and 70+ other exe
   sites).  The exe's CResHelper<T,N> carries a CObject base (vptr
   slot at 0; the exe CItem ctor stores vtable 0x84CED0 at [this]) --
   ours' template in src/CRes.h has none, so every direct
   CResHelper-derived class sits four bytes low; CSound papers over it
   with an explicit CObject first base, CItem does not (its header
   comment still claims base 0x0004).  The remaining 2 bytes are 2-
   byte packing: exe CItem and CMessageContainerAddItem end on 2-
   boundaries (0xEE/0xFE), ours compile 4-aligned (0xEC/0xFC), so
   ours' slot word lands where the exe flag byte lands and vice
   versa.  Fixing this moves every direct CResHelper-derived class
   (CItem, CSpell, C2DArray, CAIIdList, CCreatureFile, CAreaFile,
   CGameFile, CStoreFile, CWorldMapFile, CVisualEffectFile, CMemINIRes,
   CAIPlayerScript, CAINonPlayerScript, ...) plus the CSound/CVid*
   compensation bases, and needs the packing audit to land alongside --
   ledgered as Needs a ruling in the task report, not a drive-by for
   this row.  src/CMessage.h annotations record the exe offsets
   (00FA/00FC), so no source change belongs to this finding.  The
   oracle MEASURES the drift; stubbing the payload constructors to
   force an EQUAL would step around exactly the difference the brief
   says to record.  MEASURED (oracle emu, 2026-12-09): three sets with
   call sequences EQUAL everywhere; the only state diffs are the
   measured heap cells at msg+0xF8..0xFC printed by the oracle (see
   docs/evidence/481EB0.md).
3. Slot zero-extension: ours zero-extends the WORD argument into a
   local before cwde ([ebp-0x104] at 0x543864), the exe consumes the
   raw dword ([esp+0x108]); identical for every slot < 0x8000, and all
   sets drive slot 0.  Slots >= 0x8000 would diverge (cwde sign-
   extends) and are not driven -- the header types the parameter SHORT,
   so the exe's raw-dword use of the low word is what the port already
   mirrors bit-for-bit below 0x8000.
4. sub_480480's pItem is the literal 0 on both sides (exe pushes 0 at
   0x481F37, ours pushes 0 at 0x5438D3); ours pushes its zero-extended
   slot copy == the raw 0.  The stub records both args and returns
   without executing (the callee only reads area/created objects).
5. The AR6051 gate: the exe compares two inline dwords of m_pArea+0x1F0
   against its linked pair 0x8D3988/0x8D398C, ours calls
   CResRef::operator== against the linked constant
   ?RESREF_AR6051@CGameContainer@@2VCResRef@@B (map-resolved -- ours
   side extra addresses must not be literals).  The fixture plants the
   SAME 8 bytes at m_pArea+0x1F0 on both sides and at each side's own
   constant (both may be file-zeros in a raw image; plants are host
   writes, invisible to the compare).  m_pArea is dereferenced with NO
   null check on both sides; ours' /GS cookie check runs real and
   passes.
   The chitin is placed per side as BLK_LO+0x2000+(0x4980-handler) so
   BOTH AddMessage `this` pointers land on one address (exe inlines
   lea ecx,[chitin+0x4980]; ours' real GetMessageHandler returns
   &m_cMessageHandler at its own, PDB-read offset).  The m_pObjectGame
   slot inside it is READ on both sides (exe inline [chitin+0x1C54],
   ours real GetObjectGame), so the game pointer goes there at each
   side's own offset -- no shift needed, both ADI calls record the same
   game blob address.

Host plants are invisible to every verdict: run_case compares run
writes replayed onto pre-plant snapshots, so only what the function
itself writes is judged.
"""

import struct

EXE_LST = 0x5AE          # /* 05AE */ CTypedPtrList m_lstItems (exe)
EXE_MPA = 0x12           # exe m_pArea
EXE_MID = 0x5C           # exe m_id
EXE_HANDLER = 0x4980     # CBaldurChitin m_cMessageHandler (exe)
EXE_MPGAME = 0x1C54      # CBaldurChitin m_pObjectGame (exe)
AREA_RR = 0x1F0          # CGameArea area resref (both sides)
MID_V = 0x1357
RR_V = 'AR6051\0\0'

CASE = {
    'name': 'CGameContainer::RemoveItem',
    'short': 'container RemoveItem: found-slot removal + container-add message',
    'exe': 0x481EB0,
    'ours': ('map', '?RemoveItem@CGameContainer@@QAEXF@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameContainer',
    'this_size': 0x8F0,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'dl_ours': ('map', '??3@YAXPAXI@Z'),
        'itemctor_orig': 0x4E7840,
        'itemctor_ours': ('map', '??0CItem@@QAE@XZ'),
        'itemdtor_orig': 0x4E8180,
        'itemdtor_ours': ('map', '??1CItem@@UAE@XZ'),
        'adi_orig': 0x5BF4B0,
        'adi_ours': ('map', '?AddDisposableItem@CInfGame@@QAEXPAVCItem@@@Z'),
        's480_orig': 0x480480,
        's480_ours': ('map', '?sub_480480@CGameContainer@@QAEXFPAVCItem@@@Z'),
        'addmsg_orig': 0x4F7500,
        'addmsg_ours': ('map',
                        '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'rr_orig': 0x8D3988,
        'rr_ours': ('map', '?RESREF_AR6051@CGameContainer@@2VCResRef@@B'),
    },
    'returns': 'void',
}

_GEO = {}           # side -> container/chitin offsets


def _geo(side, pe):
    """Container m_pArea / m_id / m_lstItems and chitin m_pObjectGame /
    m_cMessageHandler, per side.  Exe: listing-verified literals (the
    vanilla image never moves).  Ours: the build PDB, read live, so a
    main-side layout move alarms here instead of landing the shared
    addresses wrong -- asserts pin the listing-verified values."""
    if side not in _GEO:
        if side == 'orig':
            _GEO[side] = {'mpa': EXE_MPA, 'mid': EXE_MID,
                          'head': EXE_LST + 4, 'tail': EXE_LST + 8,
                          'count': EXE_LST + 0xC,
                          'mpgame': EXE_MPGAME, 'handler': EXE_HANDLER}
        else:
            from pathlib import Path
            import layout
            pdb = Path(pe.path).with_suffix('.pdb')
            cc = layout.our_offsets(pdb, 'CGameContainer')
            ch = layout.our_offsets(pdb, 'CBaldurChitin')
            assert cc['m_pArea'][0] == 0x12, hex(cc['m_pArea'][0])
            assert cc['m_id'][0] == 0x5C, hex(cc['m_id'][0])
            lst = cc['m_lstItems'][0]      # embedded CPtrList base: vptr
            # now matches the exe (head/tail/count at +4/+8/+0xC; lea 0x47BFCA)
            assert lst == 0x5AE, hex(lst)
            _GEO[side] = {'mpa': cc['m_pArea'][0], 'mid': cc['m_id'][0],
                          'head': lst + 4, 'tail': lst + 8,
                          'count': lst + 0xC,
                          'mpgame': ch['m_pObjectGame'][0],
                          'handler': ch['m_cMessageHandler'][0]}
    return _GEO[side]


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, Machine, blk_alloc)
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    area = blk_alloc(0x400)                # fake CGameArea
    game = blk_alloc(0x40)                 # fake CInfGame
    item = blk_alloc(0x10)                 # the CItem* in the list node
    node = blk_alloc(12)                   # exe CPtrList node {next,prev,data}
    blk_alloc(0x100)                       # payload scratch (stack-exempt)
    slot = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('slot', slot, 4, 'val')])
    m.set_arg('slot', 0, struct.pack('<I', inp.get('slot', 0)))
    geo = _geo(side, pe)

    # chitin trick: see waiver 5.
    target = BLK_LO + 0x2000 + EXE_HANDLER
    chitin = target - geo['handler']
    assert BLK_LO <= chitin < BLK_LO + 0x8000, hex(chitin)
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + geo['mpgame'], struct.pack('<I', game))
    m.uc.mem_write(chitin + geo['handler'], struct.pack('<I', target))

    m.set_this(geo['mpa'], struct.pack('<I', area))
    m.set_this(geo['mid'], struct.pack('<i', MID_V))

    # AR6051 gate drive: same 8 bytes at the area resref (compared) and
    # at each side's own linked constant.
    m.uc.mem_write(addrs['rr_' + side], RR_V.encode())
    m.uc.mem_write(area + AREA_RR, inp.get('area', RR_V).encode())

    if inp.get('items'):
        m.uc.mem_write(node, struct.pack('<III', 0, 0, item))
        m.uc.mem_write(this + geo['head'], struct.pack('<I', node))
        m.uc.mem_write(this + geo['tail'], struct.pack('<I', node))
        m.uc.mem_write(this + geo['count'], struct.pack('<I', 1))
        # m_pNodeFree / m_pBlocks stay 0 on the exe: FreeNode's recycle
        # and 0x7FB278's NULL-tolerant block walk both tolerate it
        # (waiver 1), and ours has no such fields.

    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': 'bump_new',
                'ret': 0, 'inline_ok': True})
    if side == 'ours':
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['dl_ours'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'action': 'plain',
                    'ret': 0, 'inline_ok': True})
    m.add_stub({'name': 'CItem::CItem', 'kind': 'code',
                'addr': addrs['itemctor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'action': 'plain',
                'ret': 'ecx', 'inline_ok': True})
    m.add_stub({'name': 'CItem::~CItem', 'kind': 'code',
                'addr': addrs['itemdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'action': 'plain',
                'ret': 0, 'inline_ok': True})
    for nm, key, nargs, pop in (
            ('CInfGame::AddDisposableItem', 'adi', 1, 4),
            ('CGameContainer::sub_480480', 's480', 2, 8),
            ('CMessageHandler::AddMessage', 'addmsg', 2, 8)):
        m.add_stub({'name': nm, 'kind': 'code',
                    'addr': addrs[key + '_' + side], 'conv': 'thiscall',
                    'nargs': nargs, 'pop': pop, 'action': 'plain',
                    'ret': 0})
    return m


SETS = {
    # found slot 0 on the AR6051 gate: AddDisposableItem + sub_480480 +
    # RemoveAt + container-add message (exe alloc 0xFE vs ours 0xFC --
    # waiver 2's KNOWN-DIVERGENCE).
    'ar6051-found': dict(area=RR_V, items=True, slot=0),
    # found slot but the area gate misses: AddDisposableItem + RemoveAt +
    # message, no sub_480480.
    'other-found': dict(area='AR0000\0\0', items=True, slot=0),
    # slot beyond the list end: removal skipped, message only.
    'miss-empty': dict(area=RR_V, items=False, slot=0),
}
