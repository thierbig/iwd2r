"""0x5170F0 CMoveList::Marshal(CGameArea*) -- deny-gated transfer of the
marshal list into the area's out-list, one timed effect per entry.

exe listing /tmp/t97d/5170f0.asm (end 0x51720b, ret 4); ours
CMoveList::Marshal compiled at 0x6ACAC0 (listing
/tmp/t97d/ours-marshal.asm); evidence docs/evidence/5170F0.md.  Shape,
from the listings: ClearItemEffect(&eff, 0xba) once up front, then
while (head = [this+4] != NULL): entry = [head+8], head = [head];
facing [entry+0x14], delay [entry+0x16]; CResRef::GetResRef(entry+4,
&buf); buf word overwritten from static 0x8491aa (=1);
CGameEffect::DecodeEffect(&eff, [entry], &entry->pt, &resbuf) cdecl
with resbuf {-1,-1}; then the deny loop 0x51716c: GetDeny(id=[entry],
TA, &ppObj, -1) on the game's CGameObjectArray (exe inline
[[0x8cf6dc]+0x1c54]+0x372c, ours the g2 accessor pair, unwatched) --
ret SHARED(4)/DENIED(5) je-retry, SUCCESS(0) falls through, anything
else skips the whole tail (0x5171fc / ours 0x6acc2c); success:
id = [ppObj+0x5c] (exe inline 0x5171b0; ours CGameObject::GetId,
ours-only inline_ok stub), AddTail(area-list, id) NATIVE exe
(0x7fbe4e + NewNode 0x7fb2c1) / inline node stores ours (allocation
is ours' operator new, ours-only inline_ok stub scripted to the
preseeded free ring), AddEffect vcall [vt+0x78](efx,
EFFECT_LIST_TIMED, 1, 0), ReleaseDeny(id, TA, -1).

Geometry: this = the CMoveList IN list planted at area+0x100 (head
+4, tail +8, count +0xc, free +0x10, 0x9c4 window) and the OUT list
exe reads as pArea+0xaaa (`add ecx,0xaaa` 0x5171b8) vs ours
pArea+<live CGameArea::field_AAA> -- the pArea arg is pushed BY VALUE
(mode 'val', read at push time), so each side gets its own pArea
(area for exe, area+0xaaa-off_aaa for ours) and BOTH sides' list
fields land at the same absolute addresses inside the compared this
window.  IN nodes and the OUT free ring are preseeded heap-side
(identical order both sides): exe's AddTail/NewNode consumes the free
ring at runtime while ours operator-new's the node -- scripted to
hand out the ring's nodes in order -- so consumed node+0 is
overwritten to 0 by BOTH sides and the wrapping free pointer (back to
node 1 after k consumes) equals ours' untouched plant under the
symmetric this_init re-snapshot taken AFTER planting (build-time
writes are invisible to the compare; machine._build snapshots first).

Stubs: ClearItemEffect/GetResRef/DecodeEffect/GetDeny/ReleaseDeny
(code hooks at the real addresses, ours reached through the
incremental-link thunks into map-resolved symbols), AddEffect as a
shared STUB_PAGE vstub planted at [spr_vtbl+0x78]; GetId and operator
new ours-only inline_ok (excluded from the call compare).  GetDeny
arg_masks [None,None,0xff,0,None]: ours loads the TA byte into cl of
the accessor-returned ecx (garbage upper bits, ours listing 0x6acb62)
while exe xor/movzls clean (0x517177).

No terminal-DENIED set: BOTH sides je-retry on DENIED (0x51719c /
0x6acb80), so a permanent 5 never terminates.  'retry'/'double-retry'
script rets then exhaust to SUCCESS-with-write; 'unknown' (default
ret 3, no ppObj write) drives the skip arm with no
AddTail/AddEffect/ReleaseDeny.

Precedents: c405f60 (GetDeny/ReleaseDeny stubs, g2 constants, W/SETS
shape), c432a10 (operator new stub), g2.py seam (c580b30/c578ab0
rule).

Expected verdict: EQUAL per set -- 'returns' is 'void', the measured
writes are the IN/OUT list nodes and list fields at identical
absolute addresses plus the node id ([spr+0x5c] plant vs GetId ret,
same value).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CMoveList::Marshal',
    'short': 'CMoveList::Marshal',
    'exe': 0x5170F0,
    'ours': 'CMoveList::Marshal',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x9C4,
    'members': (),
    'field_mapped': False,
    'extra': {
        'clearitem_orig': 0x4A2E00,
        'clearitem_ours': ('map', '?ClearItemEffect@CGameEffect@@SAXPAUItem_effect_st@@G@Z'),
        'grr_orig': 0x78AEB0,
        'grr_ours': ('map', '?GetResRef@CResRef@@QBEXPAE@Z'),
        'decode_orig': 0x48C800,
        'decode_ours': ('map', '?DecodeEffect@CGameEffect@@SAPAV1@PAUItem_effect_st@@ABVCPoint@@H1@Z'),
        'gd_orig': 0x599C70,
        'gd_ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rd_orig': 0x59A010,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'gid_ours': ('map', '?GetId@CGameObject@@QAEHXZ'),
        'opnew_ours': ('map', '??2@YAPAXI@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        # Ours compares its status constants from named static const
        # BYTE globals; resolve live (fix 2 -- never a build literal).
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'shr_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'den_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
        'elt_ours': ('map', '?EFFECT_LIST_TIMED@CGameAIBase@@2EB'),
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

    # OUT-list offset: exe reads pArea+0xaaa inline (frozen listing
    # literal, `add ecx,0xaaa` at 0x5171b8); ours reads
    # pArea+<live CGameArea::field_AAA>.  Per-side pArea values (mode
    # 'val') put the list at the same absolute address on both sides.
    if side == 'ours':
        off_aaa = layout.nested_offset(pdb, 'CGameArea', ('field_AAA',))
    else:
        off_aaa = 0xAAA
    assert off_aaa + 0x18 <= 0xB00

    area = blk_alloc(0xB00)
    areaptr = blk_alloc(4)
    l_out = area + 0xAAA                  # OUT list, both sides
    l_in = area + 0x100                   # the CMoveList (this window)
    p_area = area if side == 'orig' else area + 0xAAA - off_aaa

    m = Machine(side, pe, addrs[side], 'thiscall', l_in, 0x9C4,
                [('pArea', areaptr, 4, 'val')])

    # G2 seam: GetDeny this = the array at game+0x372c on BOTH sides.
    m.uc.mem_map(g2.AUX_LO, g2.AUX_SZ)
    chitin = g2.aux_alloc(g2.CHITIN_SZ)
    game = g2.aux_alloc(g2.GAME_SZ)
    offs = g2.ours_g2_offsets(pdb) if side == 'ours' else None
    g2.plant_g2(m, side, addrs, game, chitin,
                {'tstop': 0, 'tcast': 0}, offs=offs)

    # The constants both sides compare against -- TRUE values (exe
    # in-image bytes 0x85186c/70/71/73, 0x8485e8; ours planted because
    # ours' file image is not what the emu mapping shows).
    if side == 'orig':
        suc, shr, den, ta = 0x85186C, 0x851870, 0x851871, 0x851873
        elt = 0x8485E8
    else:
        suc, shr, den, ta = (addrs['suc_ours'], addrs['shr_ours'],
                             addrs['den_ours'], addrs['ta_ours'])
        elt = addrs['elt_ours']
    m.uc.mem_write(suc, bytes([0]))
    m.uc.mem_write(shr, bytes([4]))
    m.uc.mem_write(den, bytes([5]))
    m.uc.mem_write(ta, bytes([0]))
    m.uc.mem_write(elt, bytes([1]))

    m.set_arg('pArea', 0, struct.pack('<I', p_area))

    addfx = STUB_PAGE + 0x300             # AddEffect vstub, both sides
    efx = STUB_PAGE + 0x400               # DecodeEffect ret value

    # Preseeded heap, IDENTICAL order both sides: sprite vtable (slot
    # +0x78 -> the AddEffect vstub), sprite (+0 vtable, +0x5c id),
    # then per entry its entry blob (pack(2) CMoveListEntry, 0x1a) and
    # its IN node, then the OUT free ring (pre-linked, wraps to node 1).
    vcontent = bytearray(0x7F)
    vcontent[0x78:0x7C] = struct.pack('<I', addfx)
    vtbl = m.preseed_heap(0x80, bytes(vcontent), 0)
    spr = m.preseed_heap(0x70, b'\x00' * 0x60, 0)
    m.uc.mem_write(spr, struct.pack('<I', vtbl))
    m.uc.mem_write(spr + 0x5C, struct.pack('<I', inp['sprite_id'] & 0xFFFFFFFF))
    inodes = []
    for e in entries:
        body = (struct.pack('<i', e['id'])
                + e['resref'][:8].ljust(8, b'\x00')
                + struct.pack('<ii', *e['pt'])
                + bytes([e['facing'] & 0xFF])
                + b'\x00'                  # pack(2) pad byte at +0x15
                + struct.pack('<i', e['delay']))
        assert len(body) == 0x1A
        entry = m.preseed_heap(0x1B, body, 0)
        inodes.append(m.preseed_heap(0x0D,
                                     struct.pack('<III', 0, 0, entry), 0))
    outnodes = [m.preseed_heap(0x0D, struct.pack('<III', 0, 0, 0), 0)
                for _ in range(k)]
    for i, nd in enumerate(inodes):        # IN chain (read-only walk)
        m.uc.mem_write(nd, struct.pack(
            '<I', inodes[i + 1] if i + 1 < k else 0))
    for i, nd in enumerate(outnodes):      # free ring wraps to node 1
        m.uc.mem_write(nd, struct.pack(
            '<I', outnodes[i + 1] if i + 1 < k else outnodes[0]))

    # IN list fields (this-window rel 4/8/0xc/0x10) and OUT free at
    # rel 0x9b8 (exe consumes the ring at runtime; ours never writes).
    w = m.uc.mem_write
    w(l_in + 0x04, struct.pack('<I', inodes[0] if k else 0))
    w(l_in + 0x08, struct.pack('<I', inodes[-1] if k else 0))
    w(l_in + 0x0C, struct.pack('<I', k))
    w(l_in + 0x10, struct.pack('<I', 0))
    w(l_out + 0x10, struct.pack('<I', outnodes[0] if k else 0))
    # Symmetric re-snapshot: Machine._build snaps the compare buffers
    # at construction, so both sides re-snapshot AFTER planting.
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    m.add_stub({'name': 'CGameEffect::ClearItemEffect', 'kind': 'code',
                'addr': addrs['clearitem_' + side], 'conv': 'cdecl',
                'nargs': 2, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CResRef::GetResRef', 'kind': 'code',
                'addr': addrs['grr_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameEffect::DecodeEffect', 'kind': 'code',
                'addr': addrs['decode_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'default': {'ret': efx}})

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
    if side == 'ours':
        m.add_stub({'name': 'CGameObject::GetId', 'kind': 'code',
                    'addr': addrs['gid_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': inp['sprite_id'] & 0xFFFFFFFF}})
        # operator new scripted to the preseeded free ring, exactly k
        # rets (exhaustion would hand ours' null arm eax=0 and fault).
        m.add_stub({'name': 'operator new', 'kind': 'code',
                    'addr': addrs['opnew_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}, 'rets': list(outnodes)})
    m.add_stub({'name': 'CGameSprite::AddEffect', 'kind': 'code',
                'addr': addfx, 'conv': 'thiscall',
                'nargs': 4, 'pop': 16, 'default': {'ret': 0}})
    return m


W = dict(
    entries=[
        dict(id=0x1111, resref=b'AR1000\x00\x00', pt=(100, 80),
             facing=0, delay=0),
    ],
    sprite_id=0xBEEF,
    deny='success',
)

SETS = {
    # k=0: head NULL -> exit right after ClearItemEffect (0x51710e).
    'empty': dict(W, entries=[]),
    # One entry, SUCCESS first try: the full AddTail/AddEffect path.
    'single': dict(W),
    # Two entries, SUCCESS both; edge fields (negative id, facing
    # 255, delay -1/INT_MAX, INT_MIN/INT_MAX destination, id INT_MAX).
    'two-success': dict(W, entries=[
        dict(id=0x1111, resref=b'AR1000\x00\x00', pt=(100, 80),
             facing=255, delay=-1),
        dict(id=-1, resref=b'AR4103\x00\x00',
             pt=(-2147483648, 2147483647), facing=1, delay=0x7FFFFFFF),
    ], sprite_id=0x7FFFFFFF),
    # SHARED (4) once -> retry, then SUCCESS.
    'retry': dict(W, deny='retry'),
    # SHARED then DENIED (5) -> retry twice, then SUCCESS.
    'double-retry': dict(W, deny='double-retry'),
    # Unknown status (3): skip arm -- no AddTail/AddEffect/ReleaseDeny.
    'unknown': dict(W, deny='unknown'),
}
