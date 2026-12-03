/* Fixture for tests/test_emu.py -- models the src/*.h offset-comment style
   (base-relative comments in TBar, absolute comments in the derived TFoo,
   VC6 pack(2) spacing).  Parsed by tools/emu/layout.py; never compiled. */

class TBar {
public:
    /* 0000 */ BOOL m_flags;
    /* 0004 */ short m_barShort;
    virtual ~TBar();
};

/* Nested-drift shapes: ours' TNest grew an n_pad member (the VC6 TString vs
   MSVC std::string stand-in), so k_nest's later members sit at different
   intra offsets on the two sides -- TNest exe size 8, ours sizeof 12. */
class TNest {
public:
    /* 0000 */ char n_a;
    /* 0004 */ int n_b;
};

class TNester {
public:
    /* 0000 */ BOOL k_flags;
    /* 0004 */ TNest k_nest;
};

/* Derived-wins shape (0x52CCE0): the base block documents bytes past where
   ours' base ends (field_8), and the derived block re-documents one of those
   absolute exe offsets under its real name -- the derived comment is the
   authoritative layout for this class, so the join must let own members win
   the byte collision instead of the base's field_8 (which ours keeps at 6,
   inside the base, the way CProjectileBAM field_2A0/field_2A1 drifts). */
class TBase {
public:
    /* 0000 */ BOOL m_flags;
    /* 0004 */ short m_barShort;
    /* 0008 */ short field_8;
};

class TDrift : public TBase {
public:
    /* 0008 */ short m_over; // re-documented over base field_8's bytes
    /* 000C */ int m_tail;
};

class TFoo : public TBar {
public:
    /* 0008 */ char m_tag;
    /* 000A */ int m_count; // pack(2): int at an even offset
    /* 000E */ char m_bytes[4];
    /* 0012 */ TBar* m_bar;
    /* 0016 */ RESID m_exeOnly; // exe-only member, unknown type
    /* 001E */ TNester m_nester; // class-typed: joins recursively
    /* 002A */ TFooKind m_kind; // enum-typed, no 'enum ' prefix; LAST member
    static int s_classData; // static: never a data member
    int helper(); // method: no offset comment
    /* 002E */ virtual void* hook(int a); // commented method: skipped
};
