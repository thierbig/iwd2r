"""0x586F20 Icewind586B70::sub_586F20 -- fill the first free summoned-creature slot.

    if (!IcewindMisc::IsPC(sprite1)) return;              [stubbed, per-set ret]
    scan six entries behind the table pointer for the first with
    obj == 0 || id == 0; none free -> silent return;
    entry = { sprite2->GetId(), sprite1->GetId(), 1 }     [GetId ours-side stubbed inline_ok]

    (0x586F20 is sub_586D60's twin with the flag SET -- WSO's AddDismissed
    Summoned: the entry is not unsummoned at 0x586DC0; case dump-586F20 decides)

Stub contracts:
  * IcewindMisc::IsPC (exe 0x5851F0, ours named): cdecl, one pointer arg,
    per-set ret.  The real body vcalls the sprite's vtable slot 4 (listing
    0x5851F6) and compares a class byte against a data byte; the answer is
    an input, not something this case is about, so both sides take the stub.
  * CGameObject::GetId (ours only): the exe inlines both id reads as
    mov ecx,[reg+0x5c] (listings 0x586D9D / 0x586DAB); ours calls the
    accessor twice through the incremental-link thunk (listings
    0x851CDD / 0x851CED).  Mechanical on both sides, so ours' calls are
    stubbed inline_ok with per-call rets [creature, summoner] (call order:
    sprite2 first), matching the ids the exe reads from the planted sprite
    arg blocks at +0x5c (frozen exe CGameObject offset).

Layout reconciliation (no CASE field_map exists for Icewind586B70): the
exe's singleton holds the table pointer at this+4 into a 6 x 10-byte packed
array ({dword obj, dword id, byte flag}, stride 0xa; listings 0x586D76 /
0x586D8A); ours keeps std::vector<Entry> mEntries at this+0 with Entry
{int, int, bool} = 12 bytes (stride 0xc; ours 0x851CB5..0x851CCF).  Each
side plants its OWN table so the run-time writes still land at the same
this-offsets: ours' data begins at this+0x10 always, the exe's pointer is
this+0x10+2*k for a set whose first free entry is index k (10k + 0x10+2k ==
12k + 0x10).  The taken/free markers are planted at each side's own stride,
so both scans reach the same first-free index and the single three-field
fill compares with no remap lane.  Planted fixture bytes are pre-snapshot:
final_state replays run writes only.

EAX: the exe returns the scan's byte offset 10*k (listings 0x586DA0 /
0x586DA3) and ours returns whatever its last load left (mEntries.begin(),
listing 0x851CF8) -- both vestigial; the C++ signature is void and callers
ignore EAX, so 'returns': 'void' keeps EAX out of the contract.

Undriven arms, by design: none.  Both arms of the free test drive (set2
field0, set3/set5 field4), the loop bound drives (set5, index 5), and both
silent returns drive (set1 not-a-PC, set6 full table).

Precedents: c405f60 (per-set stub rets), c4029f0 (per-side layout via
per-side planting), c572960 (inline_ok stubs).

Expected verdict: EQUAL on all six sets ('returns': 'void'; no vptr, no
string, no image-global lanes; both sides' call list is one IsPC).
"""

CASE = {
    'name': 'Icewind586B70::sub_586F20',
    'short': 'Icewind586B70::sub_586F20',
    'exe': 0x586F20, 'ours': 'Icewind586B70::sub_586F20',
    'convention': 'thiscall', 'this_class': None, 'this_size': 0x60,
    'members': (), 'field_mapped': False,
    'extra': {'ispc_orig': 0x5851F0,
              'ispc_ours': ('map', '?IsPC@IcewindMisc@@SAEPAVCGameSprite@@@Z'),
              'getid_ours': ('map', '?GetId@CGameObject@@QAEHXZ')},
    'returns': 'void',
}

STORAGE = 0x10          # ours' mEntries data; the exe's when k in (None, 0)
CREATURE_ID = 0x3333    # sprite2's id -> entry+0
FLAG = 1                # dismissed-summon marker (0x586F75), vs 0 in 0x586D60
SUMMONER_ID = 0x2222    # sprite1's id -> entry+4


def _entries(inp):
    """Six entries at the exe's packing; k is the first free index (None = full)."""
    k, free_by = inp['k'], inp['free_by']
    out = []
    for j in range(6):
        if k is None or j != k:
            out.append((0x1111 + j, 0x2222 + j, 1))       # taken
        elif free_by == 'field0':
            out.append((0, 0x2222 + j, 1))                # free: obj == 0
        else:
            out.append((0x1111 + j, 0, 1))                # free: id == 0
    return out


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    s1 = blk_alloc(0x60)
    s2 = blk_alloc(0x60)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('sprite1', s1, 0x60, 'ref'), ('sprite2', s2, 0x60, 'ref')])
    m.set_arg('sprite1', 0x5c, struct.pack('<I', SUMMONER_ID))
    m.set_arg('sprite2', 0x5c, struct.pack('<I', CREATURE_ID))
    k = inp['k']
    base = STORAGE + (2 * k if (side == 'orig' and k is not None) else 0)
    if side == 'orig':
        m.set_this(4, struct.pack('<I', this + base))     # the table pointer field
    else:
        m.set_this(0, struct.pack('<I', this + base))     # mEntries._Myfirst
        m.set_this(4, struct.pack('<I', this + base + 12 * 6))
        m.set_this(8, struct.pack('<I', this + base + 12 * 6))
    stride = 10 if side == 'orig' else 12
    for j, (obj, ident, flag) in enumerate(_entries(inp)):
        m.set_this(base + stride * j,
                   struct.pack('<II', obj, ident) + bytes([flag]))
    m.add_stub({'name': 'IcewindMisc::IsPC', 'kind': 'code',
                'addr': addrs['ispc_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'default': {'ret': inp['ispc']}})
    if side == 'ours':
        m.add_stub({'name': 'CGameObject::GetId', 'kind': 'code',
                    'addr': addrs['getid_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'rets': [CREATURE_ID, SUMMONER_ID]})
    return m


SETS = {
    'set1-not-a-pc': dict(k=None, free_by=None, ispc=0),
    'set2-first-free-field0': dict(k=0, free_by='field0', ispc=1),
    'set3-first-free-field4': dict(k=0, free_by='field4', ispc=1),
    'set4-second-free': dict(k=1, free_by='field0', ispc=1),
    'set5-last-free': dict(k=5, free_by='field4', ispc=1),
    'set6-table-full': dict(k=None, free_by=None, ispc=1),
}
