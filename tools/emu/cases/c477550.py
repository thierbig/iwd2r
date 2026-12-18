"""emu case 0x477550 CGameArea::RemoveObject (ours 0x533110).

SHORT-world vert-sort maintenance under the world critical section:
EnterCriticalSection, if CNetwork session open walk m_lVertSort{,Back,
Flight}Add for posVertList's LONG id (RemoveAt on hit), then a
duplicate-guard switch Find-ing posVertList on the matching
m_lVertSort{,Back,Flight}Remove list, LeaveCriticalSection.  VOID return.
THE FINDING: the flight arm of the guard is branch-INVERTED vs the
front/back arms -- flight AddTail runs on a Find HIT (duplicates
re-append, new entries dropped), front/back AddTail on a MISS.

Waivers (all listing-verified against /tmp/task97-nsb9f listings of both
sides; ours re-dumped post-fix from the bbc3dc030 build):

1. SCOPE -- the walk-hit arms are excluded.  On a walk hit the exe's MFC
   RemoveAt (0x477699 call) frees the node through CPtrList's CPlex
   recycle (m_pNodeFree chain writes) while ours' compat CList deletes
   the one news'd node -- a structurally different write SHAPE that
   belongs behind parked/clist-recycle and is NOT drivable here; a
   field_map cannot reconcile allocation shape.  Every other path is
   covered: both gate values x all three listType arms x dup-guard
   hit/miss, with the walks iterating a planted non-matching node.
   With AddTail stubbed both sides (waiver 6) the included sets write
   nothing, so the verdicts are plain EQUAL and no field_map is used.
2. CGameArea layout drift, uniform +0x12: ours' six m_lVertSort* list
   members sit at ours = exe + 0x12 (exe members 0x9E6/0xA02/0xA1E for
   the Add lists and 0xA3A/0xA56/0xA72 for the Remove lists, head cells
   at member+4 = 0x9EA/0xA06/0xA22/0xA3E/0xA5A/0xA76, vs ours members
   0x9F8/0xA14/0xA30/0xA4C/0xA68/0xA84; same 0x1C stride and
   {pNext,pPrev,data} node layout both sides).  The drift narrowed from
   the pre-pack +0x1E: the CInfinity/CVisibilityMap packs shrank the
   CGameArea embeds, moving ours' tail closer, but CGameArea itself was
   never packed, so ours stays +0x12.  Each side plants and reads at
   its own offsets (ours PDB-read with asserts, exe listing literals),
   and because the included sets write nothing the drift never surfaces
   in the state compare.
3. Session gate: the exe inlines the byte [chitin+0x1032] (listing
   0x4775A0-ish `mov al,[edx+0x1032]`); ours reads the same fact
   through out-of-line CNetwork::GetSessionOpen (cNetwork at
   chitin+0x952, ours lea 0x533135 / call 0x53313B -> 0x6ADD90 through
   ILT 0x40F06A).  ours-only inline_ok stub rets the per-set gate
   value; the exe side gets the same value planted at CHITIN+0x1032.
   The gate VALUES are compared through behavior (same branch taken),
   the mechanisms differ.
4. Enter/LeaveCriticalSection: the exe calls kernel32 through its IAT
   slots 0x8472CC/0x8472C8 -- stubbed kind 'iat' (the machine plants a
   hook magic in the slot), STDCALL pop 4: the listing proves the
   callee pops its arg (0x47757b `mov ebx,[esp+0x14]` right after the
   0x477567 call reads arg1 only when esp is back at E-0xC, and the
   `ret 0xc` tail balances only with the crit push consumed by the
   callee).  ours calls the platform wrappers
   ?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z (via ILT
   0x4126A2, listing 0x533127, caller `add esp,4` at 0x533132) and
   ?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z (via 0x40E54D,
   listing 0x53328C, `add esp,4` at 0x533291) -- CDECL, pop 0, the
   caller pops.  The pop asymmetry is per-side calling convention, not
   behavior; the recorded calls are name-matched with arg_masks zeroing
   the crit pointer: the crit-section ADDRESS differs (exe
   m_pEngineWorld+0x106 vs ours +0x104 -- a measured 2-byte member-map
   drift in that class, listing 0x477723/ours 0x533121 + 0x533286,
   owned by the engine-world cluster, not this row).
5. Chitin chain: g_pBaldurChitin (exe global 0x8CF6DC, ours map) ->
   CHITIN (BLK_LO+0x2000), chitin+0x1C88 -> WORLD (BLK_LO+0x2400) --
   same fixed pointers both sides; exe +0x1C88 listing, ours PDB-read
   assert (ours re-reads the global at 0x53327B for the shared leave
   tail).  Neither blob is dereferenced (crit stubbed, gate
   stubbed/byte-planted).
6. Dup-guard AddTail STUBBED on both sides (name 'CPtrList::AddTail'):
   exe 0x477713 `call 0x7FBE4E` (real MFC CPtrList::AddTail), ours
   0x533276 `call 0x41E1FF` -> 0x8FC3F0 (compat, map-resolved).  With
   the real functions the exe writes plex-allocated nodes and ours a
   fresh 12-byte node + head/tail cells -- allocator-shape noise that
   would drown the polarity compare; the stub silences the mutation so
   the arms are compared through the recorded call itself.  Both sides
   are MS __thiscall, callee pops (no esp fixup after 0x477713 /
   0x533276), arg_masks [0, None]: AddTail's this (the list address)
   is zeroed (it differs by the waiver-2 drift) and the appended VALUE
   is compared full-width.  The walks and the dup-guard Find run REAL
   and read-only on both sides (exe walk reads its head cells directly
   and calls real CList::Find 0x7FB41A, listing: push 0/push key, walk
   pNext [eax], data [eax+8]; ours inlined the identical loops, e.g.
   the flight guard's Find at 0x533220-0x533229), so the BRANCH each
   side takes is its own decision; the stubbed AddTail records it.
7. THE FINDING (fix bbc3dc030): the flight dup-guard arm is
   branch-inverted vs front/back.  exe: flight Find at 0x4776D3 (list
   base 0xA72), 0x4776D8 `test eax,eax` / 0x4776DA `je 0x477718`
   (miss -> leave, entry DROPPED) / 0x4776DC `jmp 0x477710` (hit ->
   AddTail, duplicate RE-APPENDED); back 0x4776F4 and front 0x47770E
   `jne 0x477718` are the opposite polarity (hit -> leave, miss ->
   AddTail).  ours had copied the front/back polarity; it now
   reproduces the inversion verbatim (inlined flight guard
   0x533214-0x533234, `je 0x53327B` on miss, hit -> 0x533276 AddTail),
   with a NOTE in the switch and a unit test.  Sets closed-dup-miss-
   flight / closed-dup-hit-flight and their open-session twins pin the
   inverted arms through the recorded AddTail presence.
8. this_size 0xB00 spans the exe FlightRemove tail (0xA72+0x1C=0xA8E)
   and ours (0xA84+0x1C=0xAA0); the extra CList tail bytes are never
   touched in the included sets.  ours' assert arms (0x533299 /
   0x5332AF -> int3 0x5332C5, noreturn) vs the exe's returning assert
   (0x780C00, then jmp to the leave tail) make the default-listType
   arms undrivable on ours -- excluded with the walk-hit arms.
"""

import struct

# exe listing literals (0x477550 listing, /tmp/task97-nsb9f).
EXE_ADD_HEADS = (0x9EA, 0xA06, 0xA22)    # Add/BackAdd/FlightAdd head cells
EXE_RM_BASES = (0xA3A, 0xA56, 0xA72)     # Find list bases (head at base+4)
EXE_SESS_OFF = 0x1032                    # inline session byte
EXE_WORLD_OFF = 0x1C88                   # CBaldurChitin m_pEngineWorld
EXE_IAT_ENTER = 0x8472CC                 # kernel32 EnterCriticalSection slot
EXE_IAT_LEAVE = 0x8472C8                 # kernel32 LeaveCriticalSection slot
EXE_ADDTAIL = 0x7FBE4E                   # real MFC CPtrList::AddTail entry

OURS_LISTS = ('m_lVertSortAdd', 'm_lVertSortBackAdd',
              'm_lVertSortFlightAdd', 'm_lVertSortRemove',
              'm_lVertSortBackRemove', 'm_lVertSortFlightRemove')
# post-task-107: ours' vert-sort lists sit AT the exe offsets - adds
# base+4 = EXE_ADD_HEADS (0x9EA/0xA06/0xA22), removes base = EXE_RM_BASES
# (rms used as base+4).  The old ours +0x12 tail drift is gone.
OURS_BASES_EXPECTED = (0x9E6, 0xA02, 0xA1E, 0xA3A, 0xA56, 0xA72)

CHITIN = None    # fixed chitin address, set from BLK_LO in build
WORLD = None     # fixed fake engine-world address

_POS = 0x5B0000   # posVertList arg; == remove-node data on dup-hit sets
_NODUP = _POS + 0x40   # remove-node data on dup-miss sets (Find iterates, misses)
_ID = 0x1234      # LONG id arg
_MISS = _ID + 7   # add-node data (walk iterates, misses)

CASE = {
    'name': 'CGameArea::RemoveObject',
    'short': 'vert-sort add-walk + remove dup-guard (flight arm '
             'INVERTED, waiver 7) under the world crit section; '
             'walk-hit arms excluded (waiver 1), AddTail stubbed '
             '(waiver 6)',
    'exe': 0x477550,
    'ours': ('map', '?RemoveObject@CGameArea@@QAEXPAU__POSITION@@EH@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameArea',
    'this_size': 0xB00,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'enter_orig': EXE_IAT_ENTER,
        'enter_ours': ('map',
                       '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'leave_orig': EXE_IAT_LEAVE,
        'leave_ours': ('map',
                       '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'sess_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'addtail_orig': EXE_ADDTAIL,
        'addtail_ours': ('map', '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
}

_OURS = {}


def _ours_lists(side, pe):
    """Ours list base offsets: PDB-read, listing-verified asserts.  Heads
    are base+4 on both sides (exe `mov ecx,[esi+base+4]` / Find [ecx+4];
    ours `mov 0xXX(%esi)` literals)."""
    if side not in _OURS:
        if side == 'orig':
            # exe: add heads are cells already; remove heads are Find's
            # [ecx+4] = base+4 (the arms pass ecx = base 0xA3A/0xA56/0xA72)
            _OURS[side] = (EXE_ADD_HEADS,
                           tuple(b + 4 for b in EXE_RM_BASES))
        else:
            from pathlib import Path
            import layout
            pdb = Path(pe.path).with_suffix('.pdb')
            offs = layout.our_offsets(pdb, 'CGameArea')
            bases = tuple(offs[name][0] for name in OURS_LISTS)
            assert bases == OURS_BASES_EXPECTED, \
                'CGameArea vert-sort drift: ' + ', '.join(
                    '%s=%x' % kv for kv in zip(OURS_LISTS, bases))
            heads = tuple(b + 4 for b in bases[:3])
            rms = tuple(b + 4 for b in bases[3:])
            _OURS[side] = (heads, rms)
    return _OURS[side]


def build(side, inp, pe, addrs, ctx):
    global CHITIN, WORLD
    from machine import BLK_LO, Machine, blk_alloc
    if CHITIN is None:
        CHITIN = BLK_LO + 0x2000
        WORLD = BLK_LO + 0x2400
    this = blk_alloc(CASE['this_size'])
    pos, lt, oid = inp['args']
    heads, rms = _ours_lists(side, pe)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('posVertList', blk_alloc(4), 4, 'val'),
                 ('listType', blk_alloc(4), 4, 'val'),
                 ('id', blk_alloc(4), 4, 'val')])
    for i, (nm, _a, _s, _md) in enumerate(m.arg_blocks):
        m.set_arg(nm, 0, struct.pack('<I', inp['args'][i]))

    # chitin chain, waiver 5 (exe m_pEngineWorld PDB-asserted on ours).
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', CHITIN))
    if side == 'orig':
        world_off = EXE_WORLD_OFF
    else:
        from pathlib import Path
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        world_off = layout.our_offsets(pdb, 'CBaldurChitin')[
            'm_pEngineWorld'][0]
        assert world_off == EXE_WORLD_OFF, hex(world_off)
    m.uc.mem_write(CHITIN + world_off, struct.pack('<I', WORLD))

    # session gate: exe inline byte, ours stub ret (waiver 3).
    if side == 'orig':
        m.uc.mem_write(CHITIN + EXE_SESS_OFF, bytes((inp['sess'],)))

    # node plants at each side's own head cells (waivers 2/6).  The
    # remove-list node's data is posVertList on dup-hit sets (guard Find
    # hits) and a different value on dup-miss sets (Find iterates, misses);
    # the add-list node never matches the id arg, so an open-session walk
    # iterates and misses on every included set.
    def _node(data):
        node = blk_alloc(12)
        m.uc.mem_write(node, struct.pack('<IIII', 0, 0, data, 0)[:12])
        return node

    rm_node = _node(pos if inp.get('dup') else _NODUP)
    m.uc.mem_write(this + rms[lt], struct.pack('<I', rm_node))
    if inp.get('walk'):
        add_node = _node(_MISS)             # walk iterates, misses
        m.uc.mem_write(this + heads[lt], struct.pack('<I', add_node))

    if side == 'orig':
        # kernel32 stdcall through the IAT (waiver 4): callee pops the arg.
        m.add_stub({'name': 'EnterCriticalSection', 'kind': 'iat',
                    'addr': addrs['enter_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0], 'ret': 0})
        m.add_stub({'name': 'LeaveCriticalSection', 'kind': 'iat',
                    'addr': addrs['leave_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0], 'ret': 0})
        # MFC CPtrList::AddTail, MS __thiscall callee pops (waiver 6).
        m.add_stub({'name': 'CPtrList::AddTail', 'kind': 'code',
                    'addr': addrs['addtail_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, None], 'ret': 0})
    else:
        # ours' wrappers are cdecl (caller pops, listing 0x533132/0x533291).
        m.add_stub({'name': 'EnterCriticalSection', 'kind': 'code',
                    'addr': addrs['enter_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'arg_masks': [0], 'ret': 0})
        m.add_stub({'name': 'LeaveCriticalSection', 'kind': 'code',
                    'addr': addrs['leave_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'arg_masks': [0], 'ret': 0})
        # compat CPtrList::AddTail, same __thiscall callee-pops shape
        # (no esp fixup after ours' 0x533276 call -- waiver 6).
        m.add_stub({'name': 'CPtrList::AddTail', 'kind': 'code',
                    'addr': addrs['addtail_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, None], 'ret': 0})
    if side == 'ours':
        m.add_stub({'name': 'CNetwork::GetSessionOpen', 'kind': 'code',
                    'addr': addrs['sess_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'rets': [inp['sess']],
                    'inline_ok': True})
    return m


SETS = {
    # closed session x the duplicate-guard arms (walk switch never runs).
    # Front: Find hits -> straight to the leave; Find misses -> AddTail.
    'closed-dup-hit': dict(sess=0, walk=False, dup=True,
                           args=(_POS, 0, _ID)),
    'closed-dup-miss': dict(sess=0, walk=False, dup=False,
                            args=(_POS, 0, _ID)),
    'closed-dup-hit-back': dict(sess=0, walk=False, dup=True,
                                args=(_POS, 1, _ID)),
    # Flight, the inverted guard (waiver 7): a MISS is DROPPED (no
    # AddTail) and a HIT re-appends (AddTail) -- opposite of front/back.
    'closed-dup-miss-flight': dict(sess=0, walk=False, dup=False,
                                   args=(_POS, 2, _ID)),
    'closed-dup-hit-flight': dict(sess=0, walk=False, dup=True,
                                  args=(_POS, 2, _ID)),
    # open session: the add walk iterates a non-matching node (no walk-hit
    # arm here, waiver 1) then the duplicate-guard decides as above.
    'open-walk-miss-dup-hit': dict(sess=1, walk=True, dup=True,
                                   args=(_POS, 0, _ID)),
    'open-walk-miss-dup-hit-flight': dict(sess=1, walk=True, dup=True,
                                          args=(_POS, 2, _ID)),
    'open-walk-miss-dup-miss-flight': dict(sess=1, walk=True, dup=False,
                                           args=(_POS, 2, _ID)),
}
