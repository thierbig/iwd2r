# Emulation case for 0x55A890 (IcewindCProjectileTargetMap::CollectDueStrikes).
# GENERATED FILE - do not edit casually; see docs/evidence/55A890.md.
#
# exe: std::list<LONG> CollectDueStrikes(std::map<LONG, CPoint>& scan) — sret-thiscall.
# Loop-1 walks m_targets (VC6 ring at [this+0xC]); scan.find(id) miss resets the
# node tick counter inline. Loop-2 walks scan; m_targets.find hit pushes the id
# on the due list (operator new 0xC per node + inline link + 0x517000 copy of
# the key). The return block allocates the return-list sentinel S (another
# operator new), splices due into it, and copies the list object to *sret.
# ours: same logic on MSVC rb-trees; the returned list is NRVO'd straight into
# *sret (no S, no splice, no dtor/delete).
#
# Stubbing model (exe side): every container primitive is a callable action
# stub walking the planted orders — begin 0x5F9AA0 (thiscall, pops its &out
# arg; sites with an extra pushed arg leave it for splice's ret 0xC),
# finds 0x55B520/0x55B900, iter ++ 0x55B590/0x55BAF0, NewNode 0x55BB90
# (self-links the due-list sentinel Dh, recorded), splice 0x5867D0 / dtor
# 0x55BB40 / delete 0x7FC984 no-ops (NRVO-vs-copy divergence: ours never
# splices, so a no-op splice leaves exe L-nodes pointing at Dh exactly like
# ours), copy4 0x517000 real-shape (NULL-guarded 4-byte copy, recorded), and
# operator new 0x7FC95B (ret 4) scripted rets L1..Lk,S in exe allocation
# order. The insert path (exe 0x55BBC0/0x4C4B70, ours new(0x1C)+0x87fa20) is
# deliberately UNdeclared on both sides: all sets are update-only, so any
# execution trips an unknown-call error. ours' find helper (0x87d750, unnamed
# COMDAT — no map symbol to bind) runs REAL against planted MSVC trees; only
# ours' operator new is stubbed (rets Dh,L1..Lk in ours allocation order); ours' ??3
# is left undeclared as a loud tripwire.
#
# Node alignment: one 0x1C heap block mb per m_targets entry, allocated in the
# same order on both sides (BLK_PTR[0]=BLK_LO makes addresses identical). The
# exe pseudo-node at mb+4 (key@+0xC, ticks@+0x10, strikes@+0x14) lands its
# runtime writes on the same addresses as ours' MSVC node at mb+0
# (key@0x10, ticks@0x14, strikes@0x18), so ticks reset/strike increments
# byte-compare. sret (ESP0+0x40) and the exe stack sentinel S (ESP0+0x60) are
# 'ref'/'stack' regions — exempt from content compare (NRVO divergence lives
# there); the compared evidence is the Dh/L-node write set (links, id value,
# size bump) plus tick/strike counters.

import struct

CASE = {
    'name': 'IcewindCProjectileTargetMap::CollectDueStrikes',
    'short': 'ProjTargetMap::CollectDueStrikes',
    'exe': 0x55A890,
    'ours': 'IcewindCProjectileTargetMap::CollectDueStrikes',
    'convention': 'thiscall',
    'this_class': 'IcewindCProjectileTargetMap',
    'this_size': 0x38,
    'members': ('m_strikeInterval', 'm_maxStrikesPerTarget'),
    'field_mapped': True,
    'returns': 'ptr',
    'extra': {
        'begin_orig': 0x5F9AA0,
        'find_tgt_orig': 0x55B520,
        'find_scan_orig': 0x55B900,
        'inc_tgt_orig': 0x55B590,
        'inc_scan_orig': 0x55BAF0,
        'newnode_orig': 0x55BB90,
        'copy4_orig': 0x517000,
        'splice_orig': 0x5867D0,
        'dtor_orig': 0x55BB40,
        'new_orig': 0x7FC95B,
        'del_orig': 0x7FC984,
        'new_ours': ('map', '??2@YAPAXI@Z'),
    },
}


def _u32(mch, a):
    return struct.unpack('<I', mch.uc.mem_read(a, 4))[0]


def _w(mch, a, v):
    mch.uc.mem_write(a, struct.pack('<I', v & 0xFFFFFFFF))


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, ESP0, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    sret = ESP0 + 0x40
    scan = blk_alloc(0x10)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('sret', sret, 0x10, 'ref'), ('scan', scan, 0x10, 'ref')])

    ents = sorted(inp['mt'])
    scan_ids = sorted(inp['scan'])
    interval = inp['interval']
    maxper = inp['maxper']
    in_scan = set(scan_ids)
    due = [e for e in ents
           if e[0] in in_scan and interval and e[1] % interval == 0
           and e[2] < maxper]

    # Identical allocation order on both sides keeps every runtime write at
    # the same address (BLK_PTR[0] = BLK_LO pins the heap base).
    mbs = [blk_alloc(0x1C) for _ in ents]
    pnodes = [blk_alloc(0x1C) for _ in scan_ids]
    nil_m = blk_alloc(0x18)
    nil_s = blk_alloc(0x18)
    Dh = blk_alloc(0xC)
    Ls = [blk_alloc(0xC) for _ in due]
    Mh = blk_alloc(0x18)
    S = ESP0 + 0x60

    off = ctx['off'][side]
    m.set_this(off['m_strikeInterval'], struct.pack('<I', interval))
    m.set_this(off['m_maxStrikesPerTarget'], struct.pack('<I', maxper))

    u32 = lambda a: _u32(m, a)
    w = lambda a, v: _w(m, a, v)

    if side == 'orig':
        # VC6 ring for m_targets: sentinel pointer at this+0xC; pseudo-node
        # mm = mb+4 {next@0, prev@4, key@0xC, ticks@0x10, strikes@0x14}.
        m.uc.mem_write(this + 0xC, struct.pack('<I', Mh))
        order = [mb + 4 for mb in mbs] + [Mh]
        for i, mm in enumerate(order[:-1]):
            w(mm + 0, order[i + 1])
            w(mm + 4, order[i - 1] if i else Mh)
            w(mm + 0xC, ents[i][0])
            w(mm + 0x10, ents[i][1])
            w(mm + 0x14, ents[i][2])
        first_m = order[0] if ents else Mh
        w(Mh + 0, first_m)
        w(Mh + 4, first_m)
        w(Mh + 8, len(ents))
        # VC6 ring for scan: sentinel pointer in both [scan+0] (begin source)
        # and [scan+4] (end slot for the find miss-check); pseudo-node
        # p = pn+4 {next@0, key@0xC}.
        Ps = nil_s
        porder = [pn + 4 for pn in pnodes] + [Ps]
        for i, p in enumerate(porder[:-1]):
            w(p + 0, porder[i + 1])
            w(p + 0xC, scan_ids[i])
        first_p = porder[0] if pnodes else Ps
        w(scan + 0, Ps)
        w(scan + 4, Ps)
        w(Ps + 0, first_p)
        w(Ps + 4, first_p)
        dorder = Ls + [Dh]
    else:
        # MSVC rb-tree, right-spine: nil {_L=leftmost, _R=rightmost,
        # _P=root, color=1@0xC, isnil=1@0xD}; nodes {_L/_R=nil-or-child,
        # _P=prev-or-nil, color=1@0xC, isnil=0@0xD, key@0x10,
        # ticks@0x14, strikes@0x18}.
        m.set_this(off['m_targets'], struct.pack('<I', nil_m))
        m.uc.mem_write(scan + 0, struct.pack('<I', nil_s))
        order = mbs + [nil_m]
        for i, mb in enumerate(mbs):
            w(mb + 0x0, nil_m)
            w(mb + 0x4, order[i - 1] if i else nil_m)
            w(mb + 0x8, order[i + 1])
            w(mb + 0xC, 1)
            w(mb + 0xD, 0)
            w(mb + 0x10, ents[i][0])
            w(mb + 0x14, ents[i][1])
            w(mb + 0x18, ents[i][2])
        w(nil_m + 0x0, mbs[0] if mbs else nil_m)
        w(nil_m + 0x4, mbs[0] if mbs else nil_m)
        w(nil_m + 0x8, mbs[-1] if mbs else nil_m)
        w(nil_m + 0xC, 1)
        w(nil_m + 0xD, 1)
        sorder = pnodes + [nil_s]
        for i, pn in enumerate(pnodes):
            w(pn + 0x0, nil_s)
            w(pn + 0x4, sorder[i - 1] if i else nil_s)
            w(pn + 0x8, sorder[i + 1])
            w(pn + 0xC, 1)
            w(pn + 0xD, 0)
            w(pn + 0x10, scan_ids[i])
        w(nil_s + 0x0, pnodes[0] if pnodes else nil_s)
        w(nil_s + 0x4, pnodes[0] if pnodes else nil_s)
        w(nil_s + 0x8, pnodes[-1] if pnodes else nil_s)
        w(nil_s + 0xC, 1)
        w(nil_s + 0xD, 1)
        dorder = []

    if side == 'orig':
        def begin(mch, raw):
            # raw = [receiver, &out, (extra arg left for splice)]
            if raw[0] == this + 8:
                v = order[0]
            elif raw[0] == scan:
                v = (pnodes[0] + 4) if pnodes else Ps
            else:
                v = dorder[0]
            mch.uc.mem_write(raw[1], struct.pack('<I', v))
            return v, None

        def find_m(mch, raw):
            key = u32(raw[2])
            v = Mh
            for mm, e in zip([mb + 4 for mb in mbs], ents):
                if e[0] == key:
                    v = mm
                    break
            mch.uc.mem_write(raw[1], struct.pack('<I', v))
            return v, None

        def find_s(mch, raw):
            key = u32(raw[2])
            v = Ps
            for pn, sid in zip([p + 4 for p in pnodes], scan_ids):
                if sid == key:
                    v = pn
                    break
            mch.uc.mem_write(raw[1], struct.pack('<I', v))
            return v, None

        def inc_m(mch, raw):
            cur = u32(raw[0])
            v = order[order.index(cur) + 1]
            mch.uc.mem_write(raw[0], struct.pack('<I', v))
            return 0, None

        def inc_s(mch, raw):
            cur = u32(raw[0])
            v = porder[porder.index(cur) + 1]
            mch.uc.mem_write(raw[0], struct.pack('<I', v))
            return 0, None

        def newnode(mch, raw):
            # Due-list sentinel Dh: self-link, recorded (ours' list ctor
            # self-links Dh via the real operator-new body).
            mch.uc.mem_write(Dh, struct.pack('<II', Dh, Dh))
            mch._rec_write(Dh, 4, Dh)
            mch._rec_write(Dh + 4, 4, Dh)
            return Dh, None

        def copy4(mch, raw):
            # 0x517000: NULL-guarded 4-byte copy dst<-src, recorded.
            dst, src = raw[0], raw[1]
            if dst:
                v = u32(src)
                mch.uc.mem_write(dst, struct.pack('<I', v))
                mch._rec_write(dst, 4, v)
            return 0, None

        def noop(mch, raw):
            return 0, None

        m.add_stub({'name': 'list_begin', 'kind': 'code', 'addr': addrs['begin_orig'],
                    'conv': 'thiscall', 'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'action': begin})
        m.add_stub({'name': 'map_find_mtargets', 'kind': 'code', 'addr': addrs['find_tgt_orig'],
                    'conv': 'thiscall', 'nargs': 2, 'pop': 8, 'inline_ok': True,
                    'action': find_m})
        m.add_stub({'name': 'map_find_scan', 'kind': 'code', 'addr': addrs['find_scan_orig'],
                    'conv': 'thiscall', 'nargs': 2, 'pop': 8, 'inline_ok': True,
                    'action': find_s})
        m.add_stub({'name': 'map_iter_inc_mtargets', 'kind': 'code', 'addr': addrs['inc_tgt_orig'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'action': inc_m})
        m.add_stub({'name': 'map_iter_inc_scan', 'kind': 'code', 'addr': addrs['inc_scan_orig'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'action': inc_s})
        m.add_stub({'name': 'due_newnode', 'kind': 'code', 'addr': addrs['newnode_orig'],
                    'conv': 'thiscall', 'nargs': 2, 'pop': 8, 'inline_ok': True,
                    'action': newnode})
        m.add_stub({'name': 'copy4', 'kind': 'code', 'addr': addrs['copy4_orig'],
                    'conv': 'cdecl', 'nargs': 2, 'pop': 0, 'inline_ok': True,
                    'action': copy4})
        m.add_stub({'name': 'list_splice', 'kind': 'code', 'addr': addrs['splice_orig'],
                    'conv': 'thiscall', 'nargs': 3, 'pop': 12, 'inline_ok': True,
                    'action': noop})
        m.add_stub({'name': 'list_dtor', 'kind': 'code', 'addr': addrs['dtor_orig'],
                    'conv': 'thiscall', 'nargs': 2, 'pop': 12, 'inline_ok': True,
                    'action': noop})
        m.add_stub({'name': 'operator_delete', 'kind': 'code', 'addr': addrs['del_orig'],
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'inline_ok': True,
                    'action': noop})
        # Exe allocation order: L1..Lk (due push_back, loop-2) then S (return
        # sentinel, after loop-2). S lives on the stack -> its self-links are
        # exempt; L nodes are compared.
        m.add_stub({'name': 'operator_new', 'kind': 'code', 'addr': addrs['new_orig'],
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'inline_ok': True,
                    'rets': Ls + [S]})
    else:
        # Only operator new is stubbed; find helper / successor walks /
        # push_back run real against the planted trees. ??3 and the insert
        # path (new(0x1C) + insert helper) are undeclared tripwires.
        m.add_stub({'name': 'operator new', 'kind': 'code', 'addr': addrs['new_ours'],
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'inline_ok': True,
                    'rets': [Dh] + Ls})

    return m


SETS = {
    # 1: both containers empty - both loops exit on the first end-compare.
    'set1-empty-empty': dict(mt=(), scan=(), interval=4, maxper=2),
    # 2: reset arm only - target present but untargeted by scan.
    'set2-reset-only': dict(mt=((0x11, 7, 1),), scan=(), interval=4, maxper=2),
    # 3: in scan but ticks % interval != 0 - remainder skip.
    'set3-miss-interval': dict(mt=((0x21, 3, 0),), scan=(0x21,), interval=4, maxper=2),
    # 4: ticks=0 boundary - 0 % 4 == 0, strikes 0 < 2 -> due.
    'set4-due-boundary-ticks0': dict(mt=((0x31, 0, 0),), scan=(0x31,), interval=4, maxper=2),
    # 5: at cap - strikes == maxper -> not due.
    'set5-at-cap': dict(mt=((0x41, 4, 2),), scan=(0x41,), interval=4, maxper=2),
    # 6: cap-minus-one with ticks hit - due, exercises the strike increment.
    'set6-cap-minus-one': dict(mt=((0x51, 4, 1),), scan=(0x51,), interval=4, maxper=1),
    # 7: two due entries - exercises L1+L2 push_back order and the tree walk.
    'set7-two-ordered': dict(mt=((0x61, 0, 0), (0x62, 8, 0)), scan=(0x61, 0x62),
                             interval=4, maxper=9),
    # 8: reset arm (ticks!=0 stays) plus one due entry in the same run.
    'set8-reset-and-due-combo': dict(mt=((0x71, 5, 3), (0x72, 4, 0)), scan=(0x72,),
                                     interval=4, maxper=5),
}
