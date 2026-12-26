"""0x5D23D0 CInfinity::SetMessageScreen.

Differential checks for the message-screen bitmap swap:
  * resref guard: the 8-byte by-value CResRef param (callee ret 0x10) is
    dword-compared against the CResHelper subobject's current cResRef
    (0x5d23e6/0x5d23ec + 0x5d23fb/0x5d23fe); equal => the whole SetResRef
    block is skipped, but the trailing Request at the join still fires
    (0x5d24c1 stores m_bDoubleSize, 0x5d24c7..0x5d24d1 re-tests pRes and
    calls CRes::Request)
  * SetResRef arms (the exe inlines CResHelper<CResBitmap,1>::SetResRef,
    ours calls it out-of-line via ILT 0x4203bf — stub names match either
    way): CancelRequest when pRes && old cResRef != "" && bLoading
    (0x5d2404..0x5d242e); cDimm.GetResObject(resref, 1, 1) with cDimm at
    CChitin+0x542 (0x5d2471), handle => pRes=handle, bLoading=1,
    CRes::Request (0x5d2499..0x5d24ab), then cResRef = param
    (0x78AC30); NULL => pRes=0 and cResRef = "" (0x78AD40)
  * trailing CRes::Request whenever the FINAL pRes is non-NULL — the
    guard-skip arm proves it runs even with no SetResRef work (ours lacked
    this call until the src fix)
  * duration: nDuration == -1 pins m_nMessageEndTime = 0xffffffff
    (0x5d250f), else GetTickCount() + nDuration (0x5d24f0..0x5d24f9);
    both arms set m_bRenderMessage = 1 and m_strMessageText = param;
    field_286 (WORD) increments in all arms

exe callees stubbed: CDimm::GetResObject 0x786DF0, CRes::Request 0x77E610,
CRes::CancelRequest 0x77E370, GetTickCount via IAT 0x847300 (ours:
?GetResObject@CDimm@@QAEPAVCRes@@ABVCResRef@@GH@Z, ?Request@CRes@@QAEHXZ,
?CancelRequest@CRes@@QAEHXZ, ?GetTickCount@@YAIXZ).  The CResRef
operator!=/==/= bodies run REAL on both sides (pure memory ops, no
records).  GetResObject's &resref arg is masked to 0 in the records: the
exe passes a sub-esp home copy, ours passes &param — the pointer values
legitimately differ on the stack lane, the two type/warn 1s compare.  exe
field_4A2C read: [g_pBaldurChitin+0x4A2C] (0x5d23d9); ours reads its own
CBaldurChitin offset (live from the build PDB — the two layouts diverge
here, both seeded with the same fixture value at their own offset).
g_pChitin and g_pBaldurChitin point at one fixture block, as at runtime.
"""

import struct
from pathlib import Path

# fake CRes handle handed out by the GetResObject stub; only NULL-tested
# and recorded by the Request/CancelRequest stubs, never dereferenced
RES_H = 0x11080400

CASE = {
    'name': 'CInfinity::SetMessageScreen',
    'short': 'message screen: resref guard, SetResRef arms, trailing Request, duration',
    'exe': 0x5D23D0,
    'ours': 'CInfinity::SetMessageScreen',
    'convention': 'thiscall',
    'this_class': 'CInfinity',
    'this_size': 0x290,
    'members': ('m_strMessageText', 'm_bRenderMessage', 'field_286', 'm_nMessageEndTime'),
    'field_mapped': True,
    'extra': {
        'gchitin_orig': 0x8CF6D8,    # exe ?g_pChitin@@3PAVCChitin@@A
        'gbaldur_orig': 0x8CF6DC,    # exe ?g_pBaldurChitin@@3PAVCBaldurChitin@@A
        'getres_orig': 0x786DF0,     # exe CDimm::GetResObject
        'request_orig': 0x77E610,    # exe CRes::Request
        'cancel_orig': 0x77E370,     # exe CRes::CancelRequest
        'gtc_orig': 0x847300,        # exe GetTickCount IAT slot
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'getres_ours': ('map', '?GetResObject@CDimm@@QAEPAVCRes@@ABVCResRef@@GH@Z'),
        'request_ours': ('map', '?Request@CRes@@QAEHXZ'),
        'cancel_ours': ('map', '?CancelRequest@CRes@@QAEHXZ'),
        'gtc_ours': ('map', '?GetTickCount@@YAIXZ'),
    },
    'returns': 'void',
}

# fixture keys: cur (member cResRef bytes), new (param CResRef bytes),
# bloading (member bLoading), pres (member pRes), gres (GetResObject ret),
# gtc (GetTickCount), txt (strText), dur (nDuration), f42c (field_4A2C).
SETS = {
    's1_fresh_success':   dict(cur=b'\0'*8, new=b'MPAINT01', bloading=0, pres=0,
                               gres=RES_H, gtc=1000, txt=0x2A, dur=500, f42c=0),
    's2_guardskip_req':   dict(cur=b'MPAINT07', new=b'MPAINT07', bloading=1, pres=RES_H,
                               gres=0, gtc=1000, txt=0x2A, dur=500, f42c=0),
    's3_cancel_missing':  dict(cur=b'OLDMESG1', new=b'MPAINT02', bloading=1, pres=RES_H,
                               gres=0, gtc=1000, txt=0x55, dur=500, f42c=0),
    's4_success_noend':   dict(cur=b'\0'*8, new=b'MPAINT03', bloading=0, pres=0,
                               gres=RES_H, gtc=1000, txt=0x77, dur=-1, f42c=0),
    's5_empty_new':       dict(cur=b'OLDMESG1', new=b'\0'*8, bloading=1, pres=RES_H,
                               gres=0, gtc=4242, txt=0x99, dur=300, f42c=0),
    's6_noloading_gtc':   dict(cur=b'OLDMESG1', new=b'MPAINT02', bloading=0, pres=RES_H,
                               gres=RES_H, gtc=77777, txt=0x2B, dur=250, f42c=7),
}

JUNK = {}


def build(side, inp, pe, addrs, ctx):
    import layout
    from machine import BLK_LO, BLK_PTR, HEAP_LO, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    # Identical allocation order both sides => identical this/arg pointers.
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    inf = blk_alloc(size)
    chit = blk_alloc(0x4A60)          # covers cDimm(+0x542) and field_4A2C
    lo = blk_alloc(8)                 # param CResRef home (read by 'val' pushes)
    v1 = blk_alloc(4)
    v2 = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', inf, size, [
        ('resref lo', lo, 4, 'val'), ('resref hi', lo + 4, 4, 'val'),
        ('strText', v1, 4, 'val'), ('nDuration', v2, 4, 'val'),
    ])

    if side == 'ours':
        # ours-side offsets all live from the build PDB (never pinned)
        pdb = Path(pe.path).with_suffix('.pdb')
        oo = layout.our_offsets
        vb = layout.nested_offset(pdb, 'CInfinity', ('m_vbMessageScreen',))
        vbo = oo(pdb, 'CVidBitmap')       # inherited helper members flatten in
        o_bloading = vb + vbo['bLoading'][0]
        o_pres = vb + vbo['pRes'][0]
        o_resref = vb + vbo['cResRef'][0]
        o_dbl = vb + vbo['m_bDoubleSize'][0]
        io = oo(pdb, 'CInfinity')
        o_txt = io['m_strMessageText'][0]
        o_rend = io['m_bRenderMessage'][0]
        o_f286 = io['field_286'][0]
        o_end = io['m_nMessageEndTime'][0]
        cdimm = oo(pdb, 'CChitin')['cDimm'][0]
        f42c = oo(pdb, 'CBaldurChitin')['field_4A2C'][0]
    else:
        # exe CInfinity offsets from the 0x5D23D0 listing
        o_bloading, o_pres, o_resref, o_dbl = 0x266, 0x26A, 0x26E, 0x27C
        o_txt, o_rend, o_f286, o_end = 0x280, 0x284, 0x286, 0x288
        cdimm = 0x542            # lea ecx,[edx+0x542] 0x5d2471
        f42c = 0x4A2C            # mov ebx,[eax+0x4a2c] 0x5d23d9

    m.uc.mem_write(inf + o_bloading, pack('<i', inp['bloading']))
    m.uc.mem_write(inf + o_pres, pack('<I', inp['pres']))
    m.uc.mem_write(inf + o_resref, inp['cur'].ljust(8, b'\0')[:8])
    m.uc.mem_write(chit + f42c, pack('<i', inp['f42c']))
    m.uc.mem_write(lo, inp['new'].ljust(8, b'\0')[:8])
    m.uc.mem_write(v1, pack('<I', inp['txt']))
    m.uc.mem_write(v2, pack('<I', inp['dur'] & 0xFFFFFFFF))
    m.uc.mem_write(addrs['gchitin_' + side], pack('<I', chit))
    m.uc.mem_write(addrs['gbaldur_' + side], pack('<I', chit))

    m.add_stub({'name': 'CDimm::GetResObject', 'kind': 'code',
                'addr': addrs['getres_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'arg_masks': [32, 0, 32, 32],
                'default': {'ret': inp['gres']}})
    m.add_stub({'name': 'CRes::Request', 'kind': 'code',
                'addr': addrs['request_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 1}})
    m.add_stub({'name': 'CRes::CancelRequest', 'kind': 'code',
                'addr': addrs['cancel_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'GetTickCount', 'kind': 'iat' if side == 'orig'
                else 'code', 'addr': addrs['gtc_' + side],
                'conv': 'stdcall' if side == 'orig' else 'cdecl',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp['gtc']}})
    return m
