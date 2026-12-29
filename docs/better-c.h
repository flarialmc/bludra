/* What the names in our better C mean (docs/BETTER.md, docs/status/spell.md). With this in front, the C of a function is C23 for GCC and Clang:
 *     gcc -std=gnu23 -fwrapv -fno-strict-aliasing -Wno-int-conversion -Wno-incompatible-pointer-types -include docs/better-c.h
 * What it does not define: the functions and data of the program (FUN_140001000, g_141234000), structures that somebody made, and the names of
 * library patterns from pkg/idioms, such as std::string::data, which are C++.
 *
 * Names of variables: a1 first parameter; s88 0x88 bytes below the return address, on the stack; in_s8 above it, passed by the caller; v53 first
 * set about 53 * 32 bytes behind the start of the function (w53 the same, far away); v53b another one from there; stack_88 bytes of the
 * frame that no variable covers; i j k m n count; other names say where the value goes or comes from. L53 is a label, counted like v53.
 * p->f_38 is the member at offset 0x38, one that nobody has named. A number that is stored there says how wide the store is: (byte)0, (i16)5,
 * (int)1; without that it has 8 bytes.
 * `// on unwind: f(&s40);`: if the next call throws and nobody here catches it, this runs on the way out. `// on unwind, handler FUN_140001000`: the same, but what it does has no
 * words here; read that function. Not shown: between two such calls an object may get the table of virtual functions of its base class back, as every destructor does.
 * `// what an exception destroys on its way out is not shown`: ARM64 only. Some call here has such code behind it. On x86-64 it is in the C, as `// on unwind: ...`.
 * `if (s50)` with the comment "f may have set it" behind s50: s50 is most likely a part of what lies in front of it on the stack, whose address f got, and need not have the number any more that was written here.
 * `f(x); // noexcept`: an exception from this call ends the program. Without the mark it may leave the function. A line at the top can say it for all or most calls.
 * On ARM64 a missing mark says nothing in two cases: the function has neither a mark nor such a line, because some are decompiled without looking for them; or the call is
 * in no range of the exception table of the function. An exception from such a call would end the program; the compiler leaves calls out of the table that it knows to throw nothing.
 * `f(x)` where f is a variable or a number calls through it. An address in front of nothing else, `&g_141234000`, is the place itself. */
#ifndef BETTER_C_H
#define BETTER_C_H
#include <math.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

/* Numbers. raw: so many bits of which nobody knows what they are; it calculates like an unsigned number. char has a sign. */
typedef int8_t i8;  typedef int16_t i16; typedef long long i64;
typedef uint8_t byte; typedef uint8_t u8; typedef uint16_t u16; typedef unsigned int uint; typedef unsigned long long u64;
typedef uint8_t raw; typedef uint8_t raw8; typedef uint16_t raw16; typedef unsigned int raw32; typedef unsigned long long raw64; typedef unsigned __int128 raw128;
#define RAW(bits) typedef struct { uint8_t bytes[bits / 8]; } raw##bits;
RAW(24) RAW(40) RAW(48) RAW(56) RAW(72) RAW(80) RAW(88) RAW(96) RAW(104) RAW(112) RAW(120) RAW(256)
#undef RAW
/* A function of which nothing is known: (*(code *)p)(a, b). */
typedef i64 code();

/* The same bits as another kind of number, as in shaders: asint(1.0f) is 0x3f800000. A cast, (int)1.0f, is the number 1. */
#define SAME_BITS(name, to, from) static inline to name(from x) { to r; memcpy(&r, &x, sizeof r); return r; }
SAME_BITS(asint, int, float) SAME_BITS(asuint, uint, float) SAME_BITS(asint64, i64, double) SAME_BITS(asuint64, u64, double)
SAME_BITS(asfloat, float, uint) SAME_BITS(asdouble, double, u64)

/* Parts and extensions, from Ghidra. Sizes are in bytes. CONCAT44(a, b): a above b. SUB84(x, 4): 4 of the 8 bytes of x, from byte 4 on.
 * ZEXT48(x): 4 bytes made 8 with zeros; SEXT48(x) by its sign. x._4_4_ is the part of 4 bytes at byte 4 of a variable: PART(x, 4, 4). */
#define BYTES_1 uint8_t
#define BYTES_2 uint16_t
#define BYTES_3 uint32_t
#define BYTES_4 uint32_t
#define BYTES_5 u64
#define BYTES_6 u64
#define BYTES_7 u64
#define BYTES_8 u64
#define BYTES_16 raw128
/* A float in there stands for its bits. */
static inline raw128 better_whole(raw128 x) { return x; }
static inline raw128 better_float(double x) { return asuint((float)x); }
static inline raw128 better_double(double x) { return asuint64(x); }
#define BITS(x, n) _Generic((x), float: (n) == 4 ? better_float : better_double, double: (n) == 4 ? better_float : better_double, default: better_whole)(x)
#define MASKED(x, n) (BITS(x, n) & (((raw128)1 << (8 * (n) - 1) << 1) - 1))
#define CONCAT(a, b, n, m, all) ((all)(MASKED(a, n) << (8 * (m)) | MASKED(b, m)))
#define CONCAT11(a, b) CONCAT(a, b, 1, 1, u16)
#define CONCAT12(a, b) CONCAT(a, b, 1, 2, uint)
#define CONCAT13(a, b) CONCAT(a, b, 1, 3, uint)
#define CONCAT21(a, b) CONCAT(a, b, 2, 1, uint)
#define CONCAT22(a, b) CONCAT(a, b, 2, 2, uint)
#define CONCAT31(a, b) CONCAT(a, b, 3, 1, uint)
#define CONCAT17(a, b) CONCAT(a, b, 1, 7, u64)
#define CONCAT26(a, b) CONCAT(a, b, 2, 6, u64)
#define CONCAT35(a, b) CONCAT(a, b, 3, 5, u64)
#define CONCAT44(a, b) CONCAT(a, b, 4, 4, u64)
#define CONCAT53(a, b) CONCAT(a, b, 5, 3, u64)
#define CONCAT62(a, b) CONCAT(a, b, 6, 2, u64)
#define CONCAT71(a, b) CONCAT(a, b, 7, 1, u64)
#define CONCAT88(a, b) CONCAT(a, b, 8, 8, raw128)
#define SUB(x, from, n) ((BYTES_##n)MASKED((raw128)(x) >> (8 * (from)), n))
#define SUB41(x, k) SUB(x, k, 1)
#define SUB42(x, k) SUB(x, k, 2)
#define SUB81(x, k) SUB(x, k, 1)
#define SUB82(x, k) SUB(x, k, 2)
#define SUB84(x, k) SUB(x, k, 4)
#define SUB161(x, k) SUB(x, k, 1)
#define SUB162(x, k) SUB(x, k, 2)
#define SUB164(x, k) SUB(x, k, 4)
#define SUB168(x, k) SUB(x, k, 8)
#define ZEXT14(x) ((uint)(u8)(x))
#define ZEXT18(x) ((u64)(u8)(x))
#define ZEXT28(x) ((u64)(u16)(x))
#define ZEXT48(x) ((u64)(uint)(x))
#define ZEXT116(x) ((raw128)(u8)(x))
#define ZEXT416(x) ((raw128)(uint)(x))
#define ZEXT816(x) ((raw128)(u64)(x))
#define SEXT48(x) ((i64)(int)(x))
#define SEXT816(x) ((__int128)(i64)(x))
#define PART(x, at, n) (*(BYTES_##n *)((char *)&(x) + (at)))

/* Does the calculation leave the numbers of so many bytes? CARRY: a + b, unsigned. SCARRY: a + b, signed. SBORROW: a - b, signed. */
#define CARRY1(a, b) ((uint)(u8)(a) + (u8)(b) > 0xff)
#define CARRY2(a, b) ((uint)(u16)(a) + (u16)(b) > 0xffff)
#define CARRY4(a, b) ((uint)(a) + (uint)(b) < (uint)(a))
#define CARRY8(a, b) ((u64)(a) + (u64)(b) < (u64)(a))
#define OVER(what, t, a, b) ({ t r_; what((t)(a), (t)(b), &r_); })
#define SCARRY1(a, b) OVER(__builtin_add_overflow, i8, a, b)
#define SCARRY2(a, b) OVER(__builtin_add_overflow, i16, a, b)
#define SCARRY4(a, b) OVER(__builtin_add_overflow, int, a, b)
#define SCARRY8(a, b) OVER(__builtin_add_overflow, i64, a, b)
#define SBORROW1(a, b) OVER(__builtin_sub_overflow, i8, a, b)
#define SBORROW2(a, b) OVER(__builtin_sub_overflow, i16, a, b)
#define SBORROW4(a, b) OVER(__builtin_sub_overflow, int, a, b)
#define SBORROW8(a, b) OVER(__builtin_sub_overflow, i64, a, b)
#define ABS(x) fabs(x)
#define SQRT(x) sqrt(x)

/* Count bits in the indicated width. For zero both scans give the width.
 * Calling the compiler's leading or trailing zero count on zero is undefined. */
#define BETTER_COUNTS(n, t) \
  static inline t popcount##n(t x) { return (t)__builtin_popcountll(x); } \
  static inline t clz##n(t x) { return x ? (t)(__builtin_clzll(x) - (64 - (n))) : (t)(n); } \
  static inline t ctz##n(t x) { return x ? (t)__builtin_ctzll(x) : (t)(n); }
BETTER_COUNTS(8, u8)
BETTER_COUNTS(16, u16)
BETTER_COUNTS(32, uint)
BETTER_COUNTS(64, u64)
#undef BETTER_COUNTS

/* Both shifts stay below the operand width, including a full turn. */
#define BETTER_TURNS(n, t) \
  static inline t rotl##n(t x, u64 y) { \
    uint k = y % (n); \
    return (t)(((u64)x << k) | ((u64)x >> (((n) - k) % (n)))); \
  } \
  static inline t rotr##n(t x, u64 y) { return rotl##n(x, 0ULL - y); }
BETTER_TURNS(8, u8)
BETTER_TURNS(16, u16)
BETTER_TURNS(32, uint)
BETTER_TURNS(64, u64)
#undef BETTER_TURNS
static inline u8 bswap8(u8 x) { return x; }
static inline u16 bswap16(u16 x) { return __builtin_bswap16(x); }
static inline uint bswap32(uint x) { return __builtin_bswap32(x); }
static inline u64 bswap64(u64 x) { return __builtin_bswap64(x); }

/* x / n where the compiler knew that nothing is left over: the number of elements between two pointers. It wrote a shift and a multiplication with
 * the inverse of n, which gives the same if nothing is left over; if something is, this does what the machine does. */
static inline i64 exact_div(i64 x, u64 n) {
  int k = __builtin_ctzll(n);
  u64 d = n >> k, inverse = d;
  for (int i = 0; i < 6; i++) inverse *= 2 - d * inverse;
  return (i64)((u64)(x >> k) * inverse);
}

/* Windows: teb is the environment block of the thread (gs:[0]), tls where the variables of the thread begin that belong to this program. */
#if defined(_WIN32) || defined(__x86_64__)
static inline u64 better_teb(void) { u64 p; __asm__("movq %%gs:0x30, %0" : "=r"(p)); return p; }
extern uint _tls_index;
#define teb better_teb()
#define tls ((*(i64 **)(teb + 0x58))[_tls_index])
#endif

/* Where the function goes back to: the compiler of Microsoft has it. */
#ifndef _MSC_VER
#define _ReturnAddress() __builtin_return_address(0)
#endif

/* An argument that nobody has set: the called function does not read it. Any value will do. */
#define undefined 0

/* The larger and the smaller number, without and with a sign. */
#define PICK(t, a, o, b) ({ t a_ = (t)(a), b_ = (t)(b); a_ o b_ ? a_ : b_; })
#define umax(a, b) PICK(u64, a, >, b)
#define umin(a, b) PICK(u64, a, <, b)
#define smax(a, b) PICK(i64, a, >, b)
#define smin(a, b) PICK(i64, a, <, b)

/* One step that no other thread can see half done; they give the value from before. The type of p says how many bytes. */
#define atomic_fetch_add(p, n) __atomic_fetch_add(p, n, __ATOMIC_SEQ_CST)
#define atomic_fetch_sub(p, n) __atomic_fetch_sub(p, n, __ATOMIC_SEQ_CST)
#define atomic_fetch_and(p, n) __atomic_fetch_and(p, n, __ATOMIC_SEQ_CST)
#define atomic_fetch_or(p, n) __atomic_fetch_or(p, n, __ATOMIC_SEQ_CST)
#define atomic_fetch_xor(p, n) __atomic_fetch_xor(p, n, __ATOMIC_SEQ_CST)
#define atomic_exchange(p, v) __atomic_exchange_n(p, v, __ATOMIC_SEQ_CST)
/* Stores n if *p is `was`; the result is what was there before. */
#define atomic_compare_exchange(p, was, n) ({ __typeof__(*(p)) before_ = (was); __atomic_compare_exchange_n(p, &before_, n, 0, __ATOMIC_SEQ_CST, __ATOMIC_SEQ_CST); before_; })

/* An assertion that stays in the finished program: if `ok` is 0, the program stops here, with a store to address 0. The machine code stores a fixed word through a pointer that is
 * zero and that nobody ever sets. */
#define crash_unless(ok) do { if (!(ok)) *(volatile uint *)0 = 0xdeadc0de; } while (0)

/* Writes a text with instructions for numbers: no more than the n bytes of it, and nothing behind them. */
#define builtin_strncpy(to, text, n) memcpy(to, text, n)
#endif
