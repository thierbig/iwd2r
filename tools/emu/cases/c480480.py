"""differential emu case: CGameContainer::sub_480480 (heart-item slot var).

exe 0x480480: take the heart CItem (explicit pItem, or FindIndex(nSlotNum)
into m_lstItems when pItem==NULL); if the item's resref with its last char
zeroed equals static RESREF_60HEART ("60HEART"), SetAt the saved last char
(the heart digit) into the LAST char of static HC_SLOT_NAME ("HCx"), then
look "HC<n>" up in the area's named-creature variable hash:
  - pItem != NULL, found: write CVariable::m_intValue = this->m_id.
  - pItem != NULL, miss: AddKey a fresh CVariable (ctor + m_intValue = m_id).
  - pItem == NULL, found and m_intValue == m_id: RemoveKey(sName, FALSE, 0).

stub policy: the exe runs REAL FindIndex/GetResRef/CResRef compare/_strncpy/
SetAt/CString copy ctor; its area hash is a FAKE vtable (VT_PAGE) whose
FindKey(+4)/AddKey(+0)/RemoveKey(+0x1C) slots are stubs.  Ours runs the REAL
CNamedCreatureVariableHash methods through its real vftable -- the whole
point of the case.

kept divergences (documented, no src change):
  - compat CString eagerly deep-copies (no refcounting), so ours SetAt's a
    local copy of HC_SLOT_NAME while the exe SetAt's the STATIC in place
    (nRefs==1 -> CopyBeforeWrite no-op).  The lookup key VALUE ("HC5") is
    identical through ours' real hash code; the exe-side static mutation and
    ours' temp traffic live outside the CASE['image'] watches (raw memory
    outside watches is not compared).
  - alloc/free accounting: the exe leaks by design here (no dtors, lazy
    nRefs==1 CStrings -> NO exe-side allocator activity at all), while ours
    mallocs/frees every temp on each return path (one-sided inline_ok
    import stubs satisfy NO-EXE-LEAKS: ours still frees on every path).

fixture tricks:
  - both static-init guard schemes pre-satisfied (exe byte 0x8d3980 = 7;
    ours TSS0/TSS1 = 1 against a fake TLS block epoch = 1 at its place in the block,
    fs:[0x2c] -> fake ThreadLocalStoragePointer) so no dynamic-initializer
    or _Init_thread_header code runs on either side.
  - the exe's shipped KERNEL32!InterlockedIncrement (0x847138) and
    InterlockedDecrement (0x847140) IAT slots hold pre-load garbage; both
    stubbed kind 'iat' so MFC's byval CString copy ctor (0x480712) and the
    dtor in the AddKey-arm CVariable ctor (0x7fcc2e) can run.
  - all 512 hash buckets planted = ENTRY (hit sets) or 0 (miss sets)
    so ours' real Hash() needs no replication.
  - ours' hash entry doubles as the exe FindKey stub return: same address
    (inside the emu heap region), same CVariable layout (inline char[32]
    m_name at +0, m_intValue +0x28, pNext +0x54), so the 'item-found'
    m_intValue store is compared through the heap write-seq / final-state
    lane on both sides.  The entry name is planted inline as "HC5" so ours'
    REAL FindKey matches it; the exe FindKey is stubbed and never reads it.
"""
import struct
from pathlib import Path


NODE_PAGE = 0x30000000      # CList node: pNext, pPrev, data
ITEM_PAGE = 0x31000000      # CItem: resref at exe +0xC / ours probed
# The hash entry (== exe FindKey return == ours' bucket hit) lives INSIDE
# the emu heap region, so the m_intValue store both sides make lands in the
# standard heap write-seq / final-state lane at the same address -- no
# image watch needed (ours-side watch addresses must be symbolic, and a
# fixture page has no symbol).
AREA_PAGE = 0x33000000      # CGameArea: m_namedCreatures (exe +0xADA / ours probed)
BUCKETS_PAGE = 0x34000000   # 512 hash-bucket dwords
SB_PAGE = 0x35000000        # HC_SLOT_NAME: CString header at +0xF4, text at +0x100
# ours' MSVC magic-static (TSS) prologue derefs fs:[0x2c] (ThreadLocalStorage-
# Pointer array) and then the thread TLS block: fake both in SB spare space.
TLS_PTR_ARRAY = SB_PAGE + 0x400
TLS_BLOCK = SB_PAGE + 0x800
VT_PAGE = 0x38000000        # exe fake hash vtable
M_BASE = 0x39000000         # ours malloc scratch, 24 pages

MID = 0x1234                # CGameContainer::m_id on both sides

CASE = {
    'name': 'CGameContainer::sub_480480',
    'short': 'sub_480480',
    'exe': 0x480480,
    'ours': ('map', '?sub_480480@CGameContainer@@QAEXFPAVCItem@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameContainer',
    'this_size': 0x640,     # exe needs this+0x5AE (m_lstItems); ours ctx lifts
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'image': [
        {'name': 'heart_resref', 'orig': 0x8D3968,
         'ours': ('map', '?RESREF_60HEART@?1??sub_480480@CGameContainer@@'
                         'QAEXFPAVCItem@@@Z@4VCResRef@@B'),
         'size': 8},
    ],
    'extra': {
        'fk': VT_PAGE + 4,          # exe fake FindKey slot
        'ak': VT_PAGE + 0,          # exe fake AddKey slot
        'rk': VT_PAGE + 0x1C,       # exe fake RemoveKey slot
        'vft': ('map', '??_7CNamedCreatureVariableHash@@6B@'),
        'heartstat': ('map', '?RESREF_60HEART@?1??sub_480480@CGameContainer@@'
                             'QAEXFPAVCItem@@@Z@4VCResRef@@B'),
        'hcstat': ('map', '?HC_SLOT_NAME@?1??sub_480480@CGameContainer@@'
                          'QAEXFPAVCItem@@@Z@4VCString@@B'),
        'tss0': ('map', '?$TSS0@?1??sub_480480@CGameContainer@@'
                        'QAEXFPAVCItem@@@Z@4HA'),
        'tss1': ('map', '?$TSS1@?1??sub_480480@CGameContainer@@'
                        'QAEXFPAVCItem@@@Z@4HA'),
        'tlsidx': ('map', '__tls_index'),
        'tlsfirst': ('map', '__tls_start'),
        'epoch': ('map', '__Init_thread_epoch'),
        # ours routes CRT memset/memcpy through import thunks; malloc/free/
        # toupper are real imports ours' hash normalize loops call
        'mset': ('import', 'memset'),
        'mcpy': ('import', 'memcpy'),
        'sncpy': ('import', 'strncpy'),
        'wcmp': ('import', '_stricmp'),
        'mall': ('import', 'malloc'),
        'mfree': ('import', 'free'),
        'mtoup': ('import', 'toupper'),
    },
}

def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, HEAP_LO, Machine, TIB_LO, blk_alloc
    # CVariable at +0, m_intValue +0x28, pNext +0x54
    ENTRY = HEAP_LO + 0x2000
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    # every extra key is consumed by exactly one side (fk/ak/rk -> exe stubs,
    # everything else -> ours), so one flat namespace is enough
    a = lambda n: addrs[n]
    pdb = Path(pe.path).with_suffix('.pdb')

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    slotb = blk_alloc(4)
    itemb = blk_alloc(4)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size,
                [('nSlotNum', slotb, 4, 'val'),
                 ('pItem', itemb, 4, 'val')])
    for base in (NODE_PAGE, ITEM_PAGE, AREA_PAGE, BUCKETS_PAGE,
                 SB_PAGE, VT_PAGE):
        m.uc.mem_map(base, 0x1000)
    m.uc.mem_map(M_BASE, 24 * 0x1000)
    M = lambda i: M_BASE + i * 0x1000

    # arg values (blk_alloc zeroes the blocks -- plant them explicitly or
    # every set silently runs the slot=0/item=NULL path)
    m.uc.mem_write(slotb, pack('<I', inp['slot']))
    m.uc.mem_write(itemb, pack('<I', inp['item']))

    # ours live layout asserts -- drift must fail loudly, never silently
    # miss a plant (c42fa60/c42f750 pattern).
    if side == 'ours':
        import layout
        oo = layout.our_offsets(pdb, 'CGameContainer')
        io = layout.our_offsets(pdb, 'CItem')
        go = layout.our_offsets(pdb, 'CGameArea')
        vo = layout.our_offsets(pdb, 'CVariable')
        eo = layout.our_offsets(pdb, 'CNamedCreatureVariableHashEntry')
        ho = layout.our_offsets(pdb, 'CNamedCreatureVariableHash')
        assert oo['m_pArea'][0] == 0x12
        assert oo['m_id'][0] == 0x5C
        # CGameContainer packed to the exe layout: m_lstItems is now at the
        # exe offset 0x5AE (head/tail/count at +4/+8/+0xC)
        assert oo['m_lstItems'][0] == 0x5AE
        assert layout.nested_offset(pdb, 'CGameContainer',
                                    ('m_lstItems', 'm_pNodeHead')) == 0x5B2
        assert layout.nested_offset(pdb, 'CGameContainer',
                                    ('m_lstItems', 'm_nCount')) == 0x5BA
        assert io['cResRef'][0] == 12
        assert vo['m_name'][0] == 0 and vo['m_name'][1] == 32  # inline char[32]
        assert vo['m_intValue'][0] == 0x28
        assert eo['m_pNext'][0] == 0x54
        assert ho['m_nTableEntries'][0] == 4
        assert ho['m_hashEntries'][0] == 8
        lst = oo['m_lstItems'][0]
        crr = io['cResRef'][0]
        named = go['m_namedCreatures'][0]
    else:
        # exe layout (verified against 0x480480 listing + FindIndex 0x7FB6C0)
        lst, crr, named = 0x5AE, 0xC, 0xADA

    # ---- statics --------------------------------------------------------
    if side == 'orig':
        m.uc.mem_write(0x8D3980, pack('<B', 7))    # static-init guard: 3 bits
        m.uc.mem_write(0x8D3968, b'60HEART\0')     # RESREF_60HEART (watched)
        m.uc.mem_write(0x8D2558, pack('<I', 2))    # HC_SLOT_NAME GetLength()-1
        m.uc.mem_write(0x8D3990, pack('<I', SB_PAGE + 0x100))
        m.uc.mem_write(0x8C5CF8, bytes(0x20))      # dead _strncpy source
    else:
        m.uc.mem_write(a('heartstat'), b'60HEART\0')
        m.uc.mem_write(a('hcstat'), pack('<I', SB_PAGE + 0x100))
        m.uc.mem_write(a('tss0'), pack('<I', 1))   # static-init guards, bit0
        m.uc.mem_write(a('tss1'), pack('<I', 1))
        # fake TLS: the TSS prologue does fs:[0x2c] -> pointer array -> block
        # (index = live __tls_index) -> [block + its place in .tls] is the init epoch; the
        # guards compare TSS <= epoch for the FAST path, so epoch = 1.
        m.uc.mem_write(TIB_LO + 0x2C, pack('<I', TLS_PTR_ARRAY))
        idx = struct.unpack('<I', m.uc.mem_read(a('tlsidx'), 4))[0]
        m.uc.mem_write(TLS_PTR_ARRAY + 4 * idx, pack('<I', TLS_BLOCK))
        m.uc.mem_write(TLS_BLOCK + a('epoch') - a('tlsfirst'), pack('<I', 1))
    # HC_SLOT_NAME: MFC CStringData header sits at ptr-12 (identical layout
    # on both sides: compat/mfc_string.h CStringData = nRefs/nDataLength/
    # nAllocLength at -12/-8/-4).  nRefs=1 keeps all exe CStrings lazy
    # (CopyBeforeWrite no-op -> no exe allocator activity), and ours'
    # GetLength reads the same nDataLength.
    m.uc.mem_write(SB_PAGE + 0x100 - 12, pack('<iii', 1, 3, 15))
    m.uc.mem_write(SB_PAGE + 0x100, b'HCx\0')

    # ---- list node + item ------------------------------------------------
    m.uc.mem_write(NODE_PAGE, pack('<III', 0, 0, inp['nodedata']))
    resref = (b'60HEART' + bytes([inp['digit']]) if inp['heart']
              else b'ABCD1234')
    m.uc.mem_write(ITEM_PAGE + crr, resref)

    # ---- this: CGameContainer --------------------------------------------
    m.uc.mem_write(this + lst + 4, pack('<I', NODE_PAGE))    # m_pNodeHead
    m.uc.mem_write(this + lst + 0xC, pack('<I', 1))          # m_nCount
    area_off = oo['m_pArea'][0] if side == 'ours' else 0x12
    id_off = oo['m_id'][0] if side == 'ours' else 0x5C
    m.uc.mem_write(this + area_off, pack('<I', AREA_PAGE))   # m_pArea
    m.uc.mem_write(this + id_off, pack('<I', MID))           # m_id

    # ---- area: named-creature hash ----------------------------------------
    buckets = ENTRY if inp['found'] else 0
    m.uc.mem_write(BUCKETS_PAGE, pack('<I', buckets) * 512)
    if side == 'orig':
        m.uc.mem_write(VT_PAGE + 0, pack('<I', a('ak')))
        m.uc.mem_write(VT_PAGE + 4, pack('<I', a('fk')))
        m.uc.mem_write(VT_PAGE + 0x1C, pack('<I', a('rk')))
        m.uc.mem_write(AREA_PAGE + named, pack('<I', VT_PAGE))
    else:
        m.uc.mem_write(AREA_PAGE + named, pack('<I', a('vft')))
        m.uc.mem_write(AREA_PAGE + named + 4, pack('<I', 512))
        m.uc.mem_write(AREA_PAGE + named + 8, pack('<I', BUCKETS_PAGE))

    # ---- hash entry (exe FindKey return == ours' found entry) -------------
    # m_name is an inline char[32] on both sides (exe CVariable size 0x54,
    # int at +0x28): the name bytes sit IN the entry, no pointer.
    m.uc.mem_write(ENTRY, (b'HC' + bytes([inp['digit']])).ljust(0x20, b'\0'))
    m.uc.mem_write(ENTRY + 0x28,
                   pack('<I', MID if inp['match'] else MID + 1))
    m.uc.mem_write(ENTRY + 0x54, pack('<I', 0))               # m_pNext

    # ---- stubs -----------------------------------------------------------
    if side == 'orig':
        m.add_stub({'name': 'FindKey', 'kind': 'code', 'addr': a('fk'),
                    'conv': 'thiscall', 'nargs': 2, 'pop': 4,
                    'arg_masks': [0, 0],
                    'rets': [ENTRY if inp['found'] else 0],
                    'inline_ok': True})
        m.add_stub({'name': 'RemoveKey', 'kind': 'code', 'addr': a('rk'),
                    'conv': 'thiscall', 'nargs': 4, 'pop': 0xC,
                    'arg_masks': [0, 0, 0, 0], 'rets': [1],
                    'inline_ok': True})
        m.add_stub({'name': 'AddKey', 'kind': 'code', 'addr': a('ak'),
                    'conv': 'thiscall', 'nargs': 2, 'pop': 4,
                    'arg_masks': [0, 0], 'rets': [1],
                    'inline_ok': True})
        # the shipped IAT slot for KERNEL32!InterlockedIncrement (0x847138)
        # holds pre-load garbage (0x4a37d2, mid-function .text) -- the real
        # loader patches it.  kind 'iat' rewrites the slot to a stub magic.
        # MFC's CString copy ctor hits it sharing HC_SLOT_NAME (nRefs 1 -> 2);
        # kernel32's is STDCALL (callee pops the arg -- pop 4, or every later
        # esp-relative load runs shifted by 4); the count is never re-read
        # on this path, so rets [1].
        m.add_stub({'name': 'InterlockedIncrement', 'kind': 'iat',
                    'addr': 0x847138, 'conv': 'stdcall', 'nargs': 1, 'pop': 4,
                    'arg_masks': [None], 'rets': [1], 'inline_ok': True})
        # twin of the above: the CString dtor inlined at 0x452c60's tail
        # (0x7fcc1a -> call [0x847140] at 0x7fcc2e) releases the byval copy;
        # planted header nRefs 1 -> II 2 -> real ID reads 2, returns 1 ->
        # "jg 0x7fcc42" skips the free, exactly what rets [1] reproduces.
        m.add_stub({'name': 'InterlockedDecrement', 'kind': 'iat',
                    'addr': 0x847140, 'conv': 'stdcall', 'nargs': 1, 'pop': 4,
                    'arg_masks': [None], 'rets': [1], 'inline_ok': True})
    else:
        m.add_stub({'name': 'malloc', 'kind': 'iat', 'addr': a('mall'),
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'arg_masks': [None],
                    'rets': [M(i) for i in range(24)],
                    'inline_ok': True})
        m.add_stub({'name': 'free', 'kind': 'iat', 'addr': a('mfree'),
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'arg_masks': [None], 'action': 'free',
                    'inline_ok': True})
        m.add_stub({'name': 'toupper', 'kind': 'iat', 'addr': a('mtoup'),
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'arg_masks': [None], 'action': 'toupper',
                    'inline_ok': True})
        m.add_stub({'name': 'memcpy', 'kind': 'iat', 'addr': a('mcpy'),
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0,
                    'arg_masks': [None, None, None], 'action': 'copy',
                    'inline_ok': True})
        # CVariable::SetName (ours 0x814d90) is strncpy(m_name, str, 0x20)
        # -- same (dest, src, n) shape as memcpy, and the fixture source is
        # NUL-padded, so the 'copy' action is exact here.
        m.add_stub({'name': 'strncpy', 'kind': 'iat', 'addr': a('sncpy'),
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0,
                    'arg_masks': [None, None, None], 'action': 'copy',
                    'inline_ok': True})
        m.add_stub({'name': 'memset', 'kind': 'iat', 'addr': a('mset'),
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0,
                    'arg_masks': [None, None, None], 'action': 'fill',
                    'inline_ok': True})
        # ours' REAL FindKey/RemoveKey walk compares names case-
        # insensitively through the ucrt _stricmp import (fixes
        # e592724a5/a15aa9588/eb76b0498); the exe's walk is stubbed
        # (inline_ok FindKey/RemoveKey above), so this is single-side
        # -- inline_ok keeps both call streams clean.  The 'stricmp'
        # action computes the real comparison with canonical -1/0/1
        # retvals (c550f70 'compare' precedent).
        m.add_stub({'name': '_stricmp', 'kind': 'iat', 'addr': a('wcmp'),
                    'conv': 'cdecl', 'nargs': 2, 'pop': 0,
                    'action': 'stricmp', 'arg_cstr': [True, True],
                    'inline_ok': True})
    return m

W = dict(slot=0, item=0, digit=ord('5'), heart=1, found=1, match=1,
         nodedata=ITEM_PAGE)
SETS = {
    'default': W,                                             # NULL item -> RemoveKey
    'item-addkey': dict(W, item=ITEM_PAGE, found=0),          # Path B -> AddKey
    'item-found': dict(W, item=ITEM_PAGE),                    # Path B -> var=id
    'null-findindex-miss': dict(W, slot=3),                   # FindIndex NULL
    'null-node-null': dict(W, nodedata=0),                    # node data NULL
    'null-removekey': dict(W, digit=ord('0')),                # lookup "HC0"
    'null-id-mismatch': dict(W, match=0),                     # var != m_id
    'not-heart': dict(W, heart=0),                            # resref miss, early
}
