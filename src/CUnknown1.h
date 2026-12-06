#ifndef CUNKNOWN1_H_
#define CUNKNOWN1_H_

// NOTE: There is unknown object with non-inlined (albeit empty) constructor and
// destructor in `CChitin`. Probably related to GameSpy functionality.
class CUnknown1 {
public:
    CUnknown1();
    ~CUnknown1();

    // The exe ctor 0x78aa20 is empty and the class spans CChitin+0x1900..
    // +0x1902, so it is two bytes of state with no known accesses.
    unsigned char field_0[2];
};

#endif /* CUNKNOWN1_H_ */
