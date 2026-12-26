"""CDimm::WriteSetUp(const CString& sFileName, CString& sResolvedFileName) @ 0x789480.

exe: chdir-dance. GetGameBaseFolder(0x7e9bf7) resolves the game base; if that
fails it destructs and returns 0 (EXCLUDED from these sets -- ours never calls
it, see the DEVIATION note in docs/evidence/789480.md). ResolveFileName
(0x781ac0, thiscall, receiver g_pChitin+0x1916) tries the alias list; on
failure WriteSetUp assigns sFileName into its temp, ReverseFind('\\')splits
the directory prefix (assert 0x780c00 on -1), and then _chdir/_mkdir-walks
(0x7e9d2a / 0x7e9ed0) to materialise the folder before assigning
sResolvedFileName.

ours: same resolve / op= / ReverseFind / assert / op= / op= skeleton, but per
the deliberate DEVIATION it never changes the cwd: it tests the folder with
static IsDirectory (compat GetFileAttributesA wrapper) and creates it with
CreateDirectoryA instead of _chdir/_mkdir. Those branch-driving callees are
inline_ok'd per side and steered by the fixture; the COMPARED surface is the
return value, the operator= sequence (3/2/1 across the paths, same shape both
sides), ResolveFileName (receiver masked, sFileName ref token + BOOL ret
compared) and ReverseFind ('\\' arg + ret compared).

The exe's walk loop and ours' walk loop are inert in every set: both sides'
Left results are stub-written (no bytes), so the inlined length read sees the
real default-constructed empty CString header (len 0) and skips the body.

set6 drives ReverseFind to -1: exe calls its assert AND CONTINUES (cdecl
0x780c00 returns), ours hits its noreturn UtilAssert cold block (int3 pad,
__LINE__ 0xbb0 vs exe 0x1a99 -- masked). Both sides get the noreturn stub, so
both terminate at the same callee with equal (masked) args; the exe's
post-assert continuation is intentionally truncated (UTIL_ASSERT artifact,
precedent Tasks 186/188/192/194/200).

ours' CString default ctor runs REAL (no stub): the walk reads the real
CString header of the op=-target and a stubbed ctor would leave m_pchData=0.
"""

import struct

CASE = {
    'name': 'CDimm::WriteSetUp(const CString&, CString&)',
    'short': 'WriteSetUp resolves a game-base-relative path and materialises its folder',
    'exe': 0x789480,
    'ours': ('map', '?WriteSetUp@CDimm@@QAEHABVCString@@AAV2@@Z'),
    'convention': 'thiscall',
    'this_class': 'CDimm',
    'this_size': 0x280,
    'members': (),
    'field_mapped': True,
    'returns': 'u32',
    'extra': {
        'reso_orig': 0x781AC0,
        'reso_ours': ('map', '?ResolveFileName@CAliasList@@QAEHABVCString@@AAV2@@Z'),
        'rfnd_orig': 0x7FAB40,
        'rfnd_ours': ('map', '?ReverseFind@CString@@QBEHD@Z'),
        'opeq_orig': 0x7FCD07,
        'opeq_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'left_orig': 0x7FAA72,
        'left_ours': ('map', '?Left@CString@@QBE?AV1@H@Z'),
        'dtor_orig': 0x7FCC1A,
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'asrt_orig': 0x780C00,
        'asrt_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'chdr_orig': 0x7E9D2A,
        'mkdr_orig': 0x7E9ED0,
        'gbfl_orig': 0x7E9BF7,
        'isdr_ours': ('map', '?IsDirectory@@YAHABVCString@@@Z'),
        'cda_ours': ('map', '?CreateDirectoryA@@YAHPBDPAX@Z'),
        'gpc_orig': 0x8CF6D8,
        'gpc_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    this = blk_alloc(0x280)
    chit = blk_alloc(0x400)
    # VC6 CString buffer: [nRefs][nDataLength][nAllocLength][chars...]
    fnblock = blk_alloc(0x20)
    cfn = blk_alloc(4)   # const CString& sFileName (m_pchData)
    sres = blk_alloc(4)  # CString& sResolvedFileName (untouched; op= is stubbed)

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x280, [
        ('sFileName', cfn, 4, 'ref'),
        ('sResolvedFileName', sres, 4, 'ref'),
    ])

    def W(a, v):
        m.uc.mem_write(a, struct.pack('<I', v))

    W(addrs['gpc_' + side], chit)
    # plant a real CString over sFileName's pointee
    W(cfn, fnblock + 12)
    W(fnblock, 1)          # nRefs
    W(fnblock + 4, 14)     # nDataLength
    W(fnblock + 8, 15)     # nAllocLength
    m.uc.mem_write(fnblock + 12, b'temp\\saves\\a.b\x00')

    # --- COMPARED callees -------------------------------------------------
    m.add_stub({
        'name': 'ResolveFileName', 'addr': addrs['reso_' + side],
        'kind': 'code', 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
        # receiver (g_pChitin+0x1916) and &sTemp dest are per-image stack/globals;
        # compare the sFileName ref token and the BOOL.
        'arg_masks': [0, None, 0], 'default': {'ret': inp['resolve']},
    })
    m.add_stub({
        'name': 'ReverseFind', 'addr': addrs['rfnd_' + side],
        'kind': 'code', 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
        'arg_masks': [0, None], 'default': {'ret': inp['nslash']},
    })
    # presence/count only: src pointers are per-image stack slots (3/2/1 calls)
    m.add_stub({
        'name': 'CString::operator=', 'addr': addrs['opeq_' + side],
        'kind': 'code', 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
        'arg_masks': [0, 0], 'default': {'ret': 0},
    })

    # --- shape-compatible, not compared -----------------------------------
    # Left is sret-thiscall (2 stack args) on BOTH sides; ours RVOs into the
    # dead sFileName param slot, exe into a stack temp -> inline_ok.
    m.add_stub({
        'name': 'CString::Left', 'addr': addrs['left_' + side],
        'kind': 'code', 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
        'inline_ok': True, 'default': {'ret': 0},
    })
    m.add_stub({
        'name': 'CString::~CString', 'addr': addrs['dtor_' + side],
        'kind': 'code', 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
        'inline_ok': True, 'default': {'ret': 0},
    })
    # exe __LINE__ 0x1a99 / ours 0xbb0, string literals differ -> all masked.
    # noreturn on both sides truncates the exe's post-assert continuation.
    m.add_stub({
        'name': 'CUtil::UtilAssert', 'addr': addrs['asrt_' + side],
        'kind': 'code', 'conv': 'cdecl', 'nargs': 4, 'pop': 16,
        'noreturn': True, 'arg_masks': [0, 0, 0, 0],
    })

    # --- exe-only deviation callees (steer the exe's branch decisions) ----
    m.add_stub({
        'name': 'GetGameBaseFolder', 'addr': addrs['gbfl_orig'],
        'kind': 'code', 'conv': 'cdecl', 'nargs': 2, 'pop': 0,
        'inline_ok': True, 'default': {'ret': inp['gbf']},
    })
    m.add_stub({
        'name': '_chdir', 'addr': addrs['chdr_orig'],
        'kind': 'code', 'conv': 'cdecl', 'nargs': 1, 'pop': 0,
        'inline_ok': True, 'default': {'ret': inp['chdir']},
    })
    m.add_stub({
        'name': '_mkdir', 'addr': addrs['mkdr_orig'],
        'kind': 'code', 'conv': 'cdecl', 'nargs': 1, 'pop': 0,
        'inline_ok': True, 'default': {'ret': inp['mkdir']},
    })

    # --- ours-only deviation callees --------------------------------------
    # ours' branch driver: IsDirectory(sDirName) 0..3 times per path.
    m.add_stub({
        'name': 'IsDirectory', 'addr': addrs['isdr_ours'],
        'kind': 'code', 'conv': 'cdecl', 'nargs': 1, 'pop': 0,
        'inline_ok': True,
        'rets': [inp['isdir1'], inp['isdir2'], inp['isdir3']],
    })
    m.add_stub({
        'name': 'CreateDirectoryA', 'addr': addrs['cda_ours'],
        'kind': 'code', 'conv': 'cdecl', 'nargs': 2, 'pop': 0,
        'inline_ok': True, 'default': {'ret': 1},
    })

    # ours' CString default ctor runs REAL on purpose (see module docstring).

    return m


SETS = {
    # resolve fails -> op=(sFileName) fallback, folder exists -> ret 1 (3 op=)
    'set1-resolve-fail-dir-ok': dict(
        resolve=0, nslash=5, gbf=1, chdir=0, mkdir=0,
        isdir1=1, isdir2=0, isdir3=0),
    # resolve ok -> no fallback assign, folder exists -> ret 1 (2 op=)
    'set2-resolve-ok-dir-ok': dict(
        resolve=1, nslash=5, gbf=1, chdir=0, mkdir=0,
        isdir1=1, isdir2=0, isdir3=0),
    # folder missing, created -> both sides ret 1 (2 op=)
    'set3-resolve-ok-create-ok': dict(
        resolve=1, nslash=5, gbf=1, chdir=1, mkdir=0,
        isdir1=0, isdir2=1, isdir3=0),
    # resolve fails AND folder created -> 3 op=, ret 1
    'set4-resolve-fail-create-ok': dict(
        resolve=0, nslash=5, gbf=1, chdir=1, mkdir=0,
        isdir1=0, isdir2=1, isdir3=0),
    # mkdir/CreateDirectory both report failure -> ret 0, only 1 op=
    'set5-resolve-ok-create-fail': dict(
        resolve=1, nslash=5, gbf=1, chdir=1, mkdir=0x20,
        isdir1=0, isdir2=0, isdir3=0),
    # no '\\' in the path -> both sides terminate at their assert
    'set6-resolve-ok-no-backslash': dict(
        resolve=1, nslash=-1, gbf=1, chdir=0, mkdir=0,
        isdir1=0, isdir2=0, isdir3=0),
}
