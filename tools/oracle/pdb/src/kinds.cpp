// Every kind of type record that a C++ compiler writes, without any library header.
// Each type is used by a function that survives, so that it reaches the PDB.
#define KEEP __declspec(noinline)
typedef unsigned char u8; typedef unsigned short u16; typedef unsigned int u32; typedef unsigned long long u64;
typedef __int64 i64;
volatile int sink;

// ---- plain types
struct Plain { bool a; char b; signed char c; unsigned char d; wchar_t e; char16_t f; char32_t g; short h; unsigned short i; int j; unsigned k;
  long l; unsigned long m; __int64 n; unsigned __int64 o; float p; double q; long double r; void *s; decltype(nullptr) t; };
#ifdef __cpp_char8_t
struct Eight { char8_t a; const char8_t *b; };
KEEP int eight(Eight *e) { return e->a; }
#endif

// ---- inheritance
struct Empty {};
struct Empty2 {};
struct Base { int x; virtual int first(int) { return x; } virtual void second() = 0; virtual ~Base() {} int plain() const { return x; } static int stat(int a) { return a; } };
struct Second { double y; virtual int third(char) { return 3; } virtual int third(int, int) { return 4; } virtual Second *self() { return this; } };
struct NoTable { char c; short s; };
struct Single : Base { char z; void second() override { x++; } };
struct Multi : Base, Second, NoTable { int m; void second() override { m++; } int third(char) override { return m; } Multi *self() override { return this; } virtual void own() { m--; } };
struct WithEmpty : Empty { int a; };
struct TwoEmpty : Empty, Empty2 { char a; };
struct OnlyEmpty : Empty {};
struct EmptyLast : NoTable, Empty { int q; };
struct LateTable : NoTable { int before; virtual void late() { before++; } };
struct VBase { int vb; virtual int vf() { return vb; } };
struct VBase2 { char vc; };
struct Left : virtual VBase { int l; virtual int lf() { return l; } };
struct Right : virtual VBase { int r; int vf() override { return r; } };
struct Diamond : Left, Right { int d; int vf() override { return d; } int lf() override { return d + 1; } };
struct VPlain : virtual NoTable { int v; };
struct VMany : virtual VBase, virtual VBase2, NoTable { i64 w; };
struct VDeep : Diamond, virtual VBase2 { short deep; };
struct VSelf : VPlain, virtual Empty { char s; };
struct VFinal final : VDeep { int f; int vf() override { return f; } };
class Private : private NoTable, protected Second { int hidden; protected: int prot; public: int pub; Private() : hidden(1), prot(2), pub(3) {} KEEP int sum() { return hidden + prot + pub + c; } friend struct Friendly; };
struct Friendly { int look(Private &p) { return p.hidden; } };

// ---- methods
class Methods {
public:
  Methods(); Methods(int); Methods(const Methods &); Methods(Methods &&); ~Methods();
  Methods &operator=(const Methods &); Methods &operator=(Methods &&);
  int get() const; int get() volatile; int get(int) const volatile; int ref() &; int ref() &&; int ref() const &;
  static Methods make(int); static int count; static const int LIMIT = 77; static constexpr double RATIO = 1.5;
  operator int() const; explicit operator bool() const; int operator[](int) const; int operator()(int, char, float);
  template<class T> T conv(T t) const { return t; }
  int __vectorcall vec(double, float); int __cdecl cd(int, ...); int noex() noexcept;
  friend bool operator==(const Methods &, const Methods &);
private:
  int v; mutable int m; const int k; int &r;
};
int Methods::count = 5;
static int shared_int;
KEEP Methods::Methods() : v(0), m(0), k(1), r(shared_int) {}
KEEP Methods::Methods(int a) : v(a), m(0), k(1), r(shared_int) {}
KEEP Methods::Methods(const Methods &o) : v(o.v), m(1), k(2), r(o.r) {}
KEEP Methods::Methods(Methods &&o) : v(o.v), m(2), k(3), r(o.r) { o.v = 0; }
KEEP Methods::~Methods() { count--; }
KEEP Methods &Methods::operator=(const Methods &o) { v = o.v; return *this; }
KEEP Methods &Methods::operator=(Methods &&o) { v = o.v; o.v = 0; return *this; }
KEEP int Methods::get() const { return v; }
KEEP int Methods::get() volatile { return v + 1; }
KEEP int Methods::get(int a) const volatile { return v + a; }
KEEP int Methods::ref() & { return v; }
KEEP int Methods::ref() && { return v + 1; }
KEEP int Methods::ref() const & { return v + 2; }
KEEP Methods Methods::make(int a) { return Methods(a); }
KEEP Methods::operator int() const { return v; }
KEEP Methods::operator bool() const { return v != 0; }
KEEP int Methods::operator[](int i) const { return v + i; }
KEEP int Methods::operator()(int a, char b, float c) { return v + a + b + (int)c; }
KEEP int __vectorcall Methods::vec(double a, float b) { return v + (int)a + (int)b; }
KEEP int __cdecl Methods::cd(int a, ...) { return v + a; }
KEEP int Methods::noex() noexcept { return v; }
KEEP bool operator==(const Methods &a, const Methods &b) { return a.v == b.v; }

// ---- bit fields
struct Bits { unsigned a : 3; unsigned b : 5; int c : 7; unsigned d : 17; unsigned e : 1; };
struct BitGaps { unsigned a : 3; unsigned : 5; unsigned b : 4; unsigned : 0; unsigned c : 9; char tail; };
struct BitMixed { char pre; bool f : 1; bool g : 1; u8 h : 6; u16 i : 9; u64 j : 33; u64 k : 31; short post; };
struct BitLong { u64 low : 20; u64 mid : 24; u64 high : 20; i64 whole; signed char s : 4; };
struct BitTypes { u8 a : 4; u16 b : 4; u32 c : 4; u64 d : 4; };
struct BitFull { unsigned all : 32; unsigned more : 1; };
enum Color : u8 { Red, Green, Blue = 7 };
struct BitEnum { Color c : 3; Color d : 3; unsigned e : 2; };
struct BitLate { unsigned : 8; unsigned a : 8; unsigned : 8; unsigned b : 8; };
union BitUnion { struct { unsigned lo : 16; unsigned hi : 16; }; unsigned all; struct { unsigned s : 1; unsigned e : 8; unsigned m : 23; } f; unsigned one : 1; };

// ---- unions and nameless members
union Simple { int i; float f; char c[4]; void *p; };
struct Nameless { int tag; union { int i; double d; struct { short lo, hi; }; struct { char a; union { char b; short bs; }; } in; }; int after; };
struct Nested { struct Inner { int a; struct Deep { char b; } deep; enum Kind { One, Two } kind; } inner; Inner list[3]; union { Inner u; int raw[5]; } both; };
struct TwoUnions { union { int a; char b; }; union { short c; i64 d; }; };
struct UnionFirst { union { struct { int x, y; }; int xy[2]; struct { i64 whole; }; }; char end; };
struct UnionTail { char head; union { struct { int a, b, c; } p; struct { char d; } q; }; };
struct Overlap { union { struct { char a; int b; char c; }; struct { int d; char e; int f; }; }; };
union UnionMethods { int a; char b; int get() { return a; } UnionMethods() : a(0) {} };
struct Variant { int which; union Data { int i; struct { int len; const char *ptr; } s; Variant *next; } data; };

// ---- layout
#pragma pack(push, 1)
struct Packed1 { char a; int b; short c; i64 d; char e; };
struct Packed1Bits { char a; unsigned b : 5; unsigned c : 20; short d; };
#pragma pack(pop)
#pragma pack(push, 2)
struct Packed2 { char a; int b; char c; i64 d; };
#pragma pack(pop)
#pragma pack(push, 4)
struct Packed4 { char a; double b; int c; };
#pragma pack(pop)
struct alignas(32) Aligned { int a; };
struct AlignedIn { char c; Aligned a; char d; };
struct alignas(16) Tail16 { int a; char b; };
struct Flexible { int n; char data[]; };
struct FlexInt { short n; int data[]; };
struct ZeroMid { int n; int none[0]; };
struct Arrays { int a[3]; char b[2][5]; const char *c[4]; Plain d[2]; Bits e[3]; int (*f)[7]; void (*g[2])(int); short h[2][3][4]; };

// ---- enums
enum Old { OldA, OldB = 5, OldC };
enum class Scoped { A = -1, B = 0, C = 0x7fffffff };
enum class Small : i64 { Min = (-9223372036854775807LL - 1), Zero = 0, Max = 9223372036854775807LL };
enum class Big : u64 { None = 0, Top = 0xffffffffffffffffULL, High = 0x8000000000000000ULL };
enum class Short : short { N = -32768, P = 32767 };
enum class Byte : signed char { N = -128, P = 127 };
enum class Flag : bool { No, Yes };
enum Numbers { N0 = 0, N1 = 0x7fff, N2 = 0x8000, N3 = 0xffff, N4 = 0x10000, N5 = -1, N6 = -128, N7 = -32769 };
enum Forward : int;
enum { NamelessA = 3, NamelessB = 4 };
enum Lonely { Only };
struct Enums { Old a; Scoped b; Small c; Big d; Short e; Byte f; Flag g; Numbers h; Forward *i; decltype(NamelessA) j; Lonely k; Color l; };

// ---- never completed
struct Never;
class NeverClass;
union NeverUnion;
enum class NeverEnum : u16;
struct Holder { Never *a; NeverClass &b; NeverUnion **c; NeverEnum d; Never *(*make)(NeverClass *); };

// ---- pointers of all kinds
struct Pointers {
  int *a; const int *b; int *const c; const int *const d; volatile int *e; const volatile int *f; int *volatile g;
  int &h; const int &i; int &&j; int **k; const char *const *l; int *__restrict m; int __unaligned *n; const int __unaligned *o;
  int (*p)(int, char); int (&q)(int, char); int (**r)(void); void (*s)(...); int (*t)(const char *, ...);
  int (__vectorcall *u)(float); int (*v)[5]; int (&w)[5]; void (*x)(int (*)(int), void (*)(void)); int *__ptr32 y; int *__sptr __ptr32 z;
};
struct MemberPointers {
  int Base::*a; int (Base::*b)(int); void (Base::*c)(); int (Base::*d)() const;
  int Multi::*e; void (Multi::*f)(); int Left::*g; int (Left::*h)(); int Diamond::*i; int (Diamond::*j)();
  int Never::*k; int (Never::*l)(int, Never *); const int NoTable::*m; int (Empty::*n)(int (Base::*)(int)); int (Base::**o)(int); int (Methods::*p)() volatile;
};

// ---- templates
template<class T> struct Box { T value; Box<T> *next; T get() const { return value; } template<class U> struct Pair { T a; U b; }; };
template<class T, int N> struct Array { T data[N]; static const int size = N; int len() { return N; } };
template<class... Ts> struct Pack {};
template<class T, class... Ts> struct Pack<T, Ts...> : Pack<Ts...> { T head; };
template<template<class> class C, class T> struct Apply { C<T> inner; };
template<bool B, char C, u64 V, i64 W> struct Values { int v; };
template<int (*F)(int)> struct ByFunction { int go(int a) { return F(a); } };
template<const int *P> struct ByPointer { int go() { return *P; } };
template<int NoTable::*M> struct ByMember { int go() { return 1; } };
template<class T> struct Outer { struct In { T t; enum E { X, Y } e; }; In in; typedef T type; };
template<> struct Box<void> { void *any; };
extern const int global_const; const int global_const = 12;
KEEP int twice(int a) { return a * 2 + sink; }
template<class T> KEEP T biggest(T a, T b) { return a > b ? a : b; }
template<class F> KEEP int call(F f) { return f(sink); }
namespace outer { namespace inner { struct Here { int a; KEEP int go() { return a + sink; } }; enum class E { P, Q }; int counter; } inline namespace v2 { struct InV2 { inner::Here h; }; } typedef inner::Here Alias; }
namespace { struct Hidden { int h; virtual int go() { return h; } }; enum class HiddenEnum { A }; KEEP int hidden_function(Hidden *h, HiddenEnum) { return h->go(); } int hidden_data[4] = { 1, 2, 3, 4 }; }
struct Hidden2 { Hidden h; };

// ---- typedefs, constants, data
typedef struct { int a, b; } NamedByTypedef;
typedef struct Tagged_ { int a; } Tagged, *TaggedPtr;
typedef int (*Callback)(void *, NamedByTypedef *);
using Vec3 = float[3];
struct UsesTypedef { NamedByTypedef a; TaggedPtr b; Callback c; Vec3 d; u32 e; outer::Alias f; };
const char text[] = "some text"; const wchar_t wide[] = L"wide";
static const double table[3] = { 1, 2, 3 };
constexpr int CONST_INT = -5; constexpr u64 CONST_BIG = 0xfedcba9876543210ULL; constexpr float CONST_FLOAT = 2.5f;
__declspec(thread) int per_thread = 3;
Diamond global_diamond; Multi *global_pointer; Array<Bits, 3> global_array;
extern "C" __declspec(dllexport) int exported(int a, const char *b) { return a + *b; }

// ---- functions
KEEP int no_args() { return sink; }
KEEP void many(int a, double b, char c, float d, i64 e, void *f, short g, bool h) { sink = a + (int)b + c + (int)d + (int)e + (f != 0) + g + h; }
KEEP Plain returns_struct(int a) { Plain p = {}; p.j = a; return p; }
KEEP NoTable returns_small(int a) { NoTable n; n.c = (char)a; n.s = (short)a; return n; }
KEEP int takes_struct(Plain p, NoTable n, Bits b) { return p.j + n.c + b.a; }
#ifdef __clang__
#define START(p, f) __builtin_ms_va_start(*(__builtin_ms_va_list *)(p), f)
#else
extern "C" void __cdecl __va_start(char **, ...);
#define START(p, f) __va_start(p, f)
#endif
KEEP int variadic(const char *f, ...) { char *ap; START(&ap, f); return *(int *)ap + *f; }
KEEP int locals(int n, char *name) {
  int total = 0; char buffer[64]; Bits bits = {}; static int calls = 0; static const char *const names[2] = { "a", "b" };
  struct Local { int a; int twice() { return a * 2; } } local = { n };
  for (int i = 0; i < n; i++) { int square = i * i; buffer[i & 63] = (char)square; if (square > 10) { double half = square / 2.0; total += (int)half; } bits.a = i; }
  calls++;
  auto add = [&](int k) { total += k; return total; };
  auto copy = [n, name](int k) mutable { n += k; return n + name[0]; };
  return add(3) + copy(4) + local.twice() + buffer[3] + bits.a + calls + names[n & 1][0];
}
KEEP int lots(int k) { switch (k) { case 0: return twice(4); case 1: return no_args(); case 2: return 11; case 3: return sink * 3; case 4: return sink - 9; case 5: return twice(sink); case 6: return 1; case 9: return 77; default: return -1; } }
KEEP int jumps(int k) { if (k > 100) goto out; sink++; out: return k; }
KEEP auto deduced(int a) { struct InAuto { int q; int go() { return q; } }; return InAuto{ a }; }
#define USE(T, n) KEEP int use_##n(T *p) { return p ? (int)sizeof(*p) + sink : 0; }
USE(Plain, a) USE(WithEmpty, b) USE(TwoEmpty, c) USE(OnlyEmpty, d) USE(EmptyLast, e) USE(LateTable, f) USE(VPlain, g) USE(VMany, h) USE(VDeep, i) USE(VSelf, j) USE(VFinal, k)
USE(Bits, l) USE(BitGaps, m) USE(BitMixed, n) USE(BitLong, o) USE(BitTypes, p) USE(BitFull, q) USE(BitEnum, r) USE(BitLate, s) USE(BitUnion, t)
USE(Simple, u) USE(Nameless, v) USE(Nested, w) USE(TwoUnions, x) USE(UnionFirst, y) USE(UnionTail, z) USE(Overlap, aa) USE(UnionMethods, ab) USE(Variant, ac)
USE(Packed1, ad) USE(Packed1Bits, ae) USE(Packed2, af) USE(Packed4, ag) USE(Aligned, ah) USE(AlignedIn, ai) USE(Tail16, aj) USE(Flexible, ak) USE(FlexInt, al) USE(ZeroMid, am) USE(Arrays, an)
USE(Enums, ao) USE(Holder, ap) USE(Pointers, aq) USE(MemberPointers, ar) USE(UsesTypedef, as) USE(Hidden2, at)
typedef Box<int>::Pair<char> BoxPair; typedef Pack<int, char, double> Pack3; typedef Apply<Box, short> ApplyBox; typedef Values<true, 'x', 0xffffffffffffffffULL, -7> Vals; typedef Outer<Outer<int>> OuterOuter; typedef Pack<> Pack0;
USE(BoxPair, ba) USE(Pack3, bb) USE(ApplyBox, bc) USE(Vals, bd) USE(OuterOuter, be) USE(Pack0, bf) USE(Box<void>, bg) USE(outer::InV2, bh) USE(Box<Never *>, bi)
typedef Box<int (*)(const char *, ...)> BoxFn; typedef Box<int (Base::*)(int)> BoxPmf; typedef Array<Array<Color, 2>, 3> ArrArr; typedef Box<outer::inner::E> BoxE; typedef Box<HiddenEnum> BoxHidden;
USE(BoxFn, bj) USE(BoxPmf, bk) USE(ArrArr, bl) USE(BoxE, bm) USE(BoxHidden, bn)

#ifdef WITH_MAIN
int main(int argc, char **argv) {
#else
extern "C" int __cdecl start(void *, unsigned, void *) { int argc = sink; char **argv = 0;
#endif
  Single s; Multi m; Diamond d; Methods a, b(3), c(b), e((Methods &&)a); VFinal vf; Hidden h; Private p; Friendly fr; Right rr; Left ll;
  Base *bp = argc > 1 ? (Base *)&s : (Base *)&m; Second *sp = &m; VBase *vb = &d; global_pointer = &m;
  bp->second(); sink += bp->first(1) + sp->third('a') + sp->third(1, 2) + vb->vf() + d.lf() + m.m + s.plain() + Base::stat(3);
  a = b; b = (Methods &&)c; const Methods &cr = a; volatile Methods &vr = b; const volatile Methods &cvr = b;
  sink += cr.get() + vr.get() + cvr.get(1) + a.ref() + ((Methods &&)a).ref() + cr.ref() + Methods::make(4) + (bool)a + a[1] + a(1, 'c', 2.f) + a.vec(1, 2) + a.cd(1, 2, 3) + a.noex() + (a == b) + a.conv<short>(3) + (int)a.conv(2.5);
  sink += hidden_function(&h, HiddenEnum::A) + hidden_data[argc & 3] + p.sum() + fr.look(p) + vf.vf() + rr.vf() + ll.lf();
  Box<int> bi = { 1, 0 }; Array<char, 9> ac; ByFunction<twice> bf; ByPointer<&global_const> bptr; 
#ifndef NO_BYMEMBER
  ByMember<(int NoTable::*)0> bm; sink += bm.go();
#endif
  outer::inner::Here here = { 2 };
  sink += bi.get() + ac.len() + bf.go(3) + bptr.go() + here.go() + outer::inner::counter + biggest(1, 2) + (int)biggest(1.0, 2.0) + biggest<char>('a', 'b');
  sink += call([](int q) { return q + 1; }) + call([=](int q) { return q + argc; }) + call([&](auto q) { return (int)q + sink; });
  many(1, 2, 3, 4, 5, 0, 7, true); sink += returns_struct(3).j + returns_small(4).s + takes_struct(Plain(), NoTable(), Bits()) + variadic("%d", 4) + locals(7, (char *)"abc") + lots(argc) + jumps(argc) + deduced(4).go() + no_args();
  sink += (int)table[argc & 1] + per_thread + CONST_INT + (int)CONST_BIG + (int)CONST_FLOAT + text[1] + wide[0] + global_diamond.d + global_array.data[0].a + exported(1, "a") + NamelessB;
  sink += use_a(0) + use_b(0) + use_c(0) + use_d(0) + use_e(0) + use_f(0) + use_g(0) + use_h(0) + use_i(0) + use_j(0) + use_k(0) + use_l(0) + use_m(0) + use_n(0) + use_o(0) + use_p(0) + use_q(0) + use_r(0) + use_s(0) + use_t(0) + use_u(0) + use_v(0) + use_w(0) + use_x(0) + use_y(0) + use_z(0);
  sink += use_aa(0) + use_ab(0) + use_ac(0) + use_ad(0) + use_ae(0) + use_af(0) + use_ag(0) + use_ah(0) + use_ai(0) + use_aj(0) + use_ak(0) + use_al(0) + use_am(0) + use_an(0) + use_ao(0) + use_ap(0) + use_aq(0) + use_ar(0) + use_as(0) + use_at(0);
  sink += use_ba(0) + use_bb(0) + use_bc(0) + use_bd(0) + use_be(0) + use_bf(0) + use_bg(0) + use_bh(0) + use_bi(0) + use_bj(0) + use_bk(0) + use_bl(0) + use_bm(0) + use_bn(0);
#ifdef __cpp_char8_t
  sink += eight(0 + (Eight *)argv);
#endif
  m.own(); return sink;
}
