// What libc++ does in line, each in a small function, with the names that its C has to have: `//: NAME...`, each as often as it stands there. `h_...` looks like one of them and is none, so it has `//:` alone.
// truth.sh compiles this with the NDK, for processors of several kinds, and truth.py compares.
#include <atomic>
#include <memory>
#include <optional>
#include <string>
#include <string_view>
#include <vector>
#define C extern "C" __attribute__((visibility("default"), noinline))
using std::string;
struct Thing { virtual ~Thing(); int a, b; };
struct Two { string a, b; };
struct Three { long n; string a; std::shared_ptr<Thing> p; string b; };
C void use(const char *, size_t);
C void use_string(string *);
C int ask(int);
C void take(void *);

C void c_free(string *s) { s->~string(); } //: ~string
C void c_free_two(Two *t) { t->~Two(); } //: ~string ~string
C void c_free_three(Three *t) { t->~Three(); } //: ~string ~string release
C int c_free_then(string *s, int k) { s->~string(); return ask(k); } //: ~string
C void c_free_maybe(std::optional<string> *s) { s->~optional(); } //: ~string
C void c_free_many(std::vector<string> *v) { v->~vector(); } //: ~string
C size_t c_size(const string &s) { return s.size(); } //: size
C const char *c_data(const string &s) { return s.data(); } //: data
C bool c_empty(const string &s) { return s.empty(); } //: size
C void c_view(const string &s) { use(s.data(), s.size()); } //: data size
C void c_view_member(const Three &t) { use(t.b.data(), t.b.size()); } //: data size
C size_t c_sum(const Two &t) { return t.a.size() + t.b.size(); } //: size size
C char c_first(const string &s) { return s[0]; } //: data
C void c_view_if(const string &s, int k) { if (k) use(s.data(), s.size()); else use("", 0); } //: data size
C void c_local(int k) { string s; use_string(&s); use(s.data(), s.size()); ask(k); } //: data size ~string
C void c_release(std::shared_ptr<Thing> *p) { p->~shared_ptr(); } //: release
C void c_release_two(std::pair<std::shared_ptr<Thing>, std::shared_ptr<Thing>> *p) { p->~pair(); } //: release release
C int c_release_then(std::shared_ptr<Thing> *p, int k) { p->reset(); return ask(k); } //: release
C void c_share(std::shared_ptr<Thing> *to, const std::shared_ptr<Thing> &p) { new (to) std::shared_ptr<Thing>(p); } //: add
C void c_weak(std::weak_ptr<Thing> *to, const std::shared_ptr<Thing> &p) { new (to) std::weak_ptr<Thing>(p); } //: add_weak
struct Made { Made(int); ~Made(); int k; };
C Made *c_once(int k) { static Made m(k); return &m; } //: once
C int c_once_twice(int k) { static Made m(k); static Made n(k + 1); return m.k + n.k; } //: once once

// An `any` of EnTT: whether it holds an object of one type, or of one that has this type as a base class.
struct Node { char other[0x78]; struct Details *details; };
struct Base { unsigned type; const Node *(*node)(const void *); const void *(*cast)(const void *); };
struct Details { char other[0x18]; const Base *first, *last; };
struct Any { const void *value; char room[24]; unsigned type; unsigned char mode; const void *context; const Node *node; const void *(*resolve)(int, Any *, const void *); };
__attribute__((noinline)) const void *walk(const void *context, const Node *node, unsigned type, const void *p) {
  if (node && node->details) for (const Base *b = node->details->first; b != node->details->last; ++b) {
    const void *q = b->cast(p);
    if (b->type == type) return q;
    if (const void *r = walk(context, b->node(context), type, q)) return r;
  }
  return nullptr;
}
// By reference: then the compiler knows that all of it can be read, and does so before it asks.
template <int MODE = 2> inline const void *held(const Any &a) { return a.mode == MODE ? &a : a.value; }
template <bool SURE, unsigned ASKED, unsigned TYPE = ASKED, int MODE = 2, int WHAT = 0> inline const void *any_cast(Any &a) {
  const void *p = held<MODE>(a);
  if (a.type == TYPE && p) return p;
  if (!SURE && !a.resolve) return nullptr;
  const void *context = a.context;
  if (!a.node) a.resolve(WHAT, &a, nullptr);
  return walk(context, a.node, ASKED, held<MODE>(a));
}
C const void *c_any(Any &a) { return any_cast<true, 0x12345678>(a); } //: cast
C const void *c_any_try(Any &a) { return any_cast<false, 0x12345678>(a); } //: try_cast
C int c_any_read(Any &a) { return *(const int *)any_cast<true, 0x89abcdef>(a) + ask(3); } //: cast
C int c_any_try_read(Any &a, int k) { if (auto p = (const int *)any_cast<false, 0x89abcdef>(a)) return *p; return k; } //: try_cast
C int c_any_two(Any &a, Any &b) { int k = *(const int *)any_cast<true, 0x111111>(a); return k + *(const int *)any_cast<true, 0x222222>(b); } //: cast cast
__attribute__((noinline)) void fill(Any *a, const void *p) { a->value = p; a->type = ask(1); a->mode = ask(2); a->context = p; a->node = nullptr; a->resolve = p ? (const void *(*)(int, Any *, const void *))p : nullptr; }
C int c_any_here(const void *q) { Any a; fill(&a, q); auto p = (const int *)any_cast<false, 0x333333>(a); return p ? *p : 7; } //: try_cast
C const void *h_any_types(Any &a) { return any_cast<true, 0x12345678, 0x12345679>(a); } //:
C const void *h_any_mode(Any &a) { return any_cast<true, 0x12345678, 0x12345678, 1>(a); } //:
C const void *h_any_what(Any &a) { return any_cast<true, 0x12345678, 0x12345678, 2, 1>(a); } //:

// A buffer of its own, with the bit where a string has it and the pointer somewhere else, or the bit somewhere else.
struct Behind { unsigned char flag; char pad[23]; void *p; };
struct Front { void *p; unsigned char flag; };
struct Second { unsigned char flag; char pad[15]; void *p; };
C void h_free_behind(Behind *x) { if (x->flag & 1) operator delete(x->p); } //:
C void h_free_front(Front *x) { if (x->flag & 1) operator delete(x->p); } //:
C void h_free_second_bit(Second *x) { if (x->flag & 2) operator delete(x->p); } //:
C void h_free_turned(Second *x) { if (!(x->flag & 1)) operator delete(x->p); } //:
C void h_free_other(Second *x) { if (x->flag & 1) take(x->p); } //:
C void h_free_and_more(Second *x) { if (x->flag & 1) { operator delete(x->p); ask(1); } } //:
C void h_free_later(Second *x) { unsigned char f = x->flag; take(x); if (f & 1) operator delete(x->p); } //:
C const void *h_data_behind(const Behind *x) { return x->flag & 1 ? x->p : &x->pad[0]; } //:
C const void *h_data_second(const Second *x) { return x->flag & 1 ? x->p : &x->pad[1]; } //:
C size_t h_size_quarter(const Second *x) { return x->flag & 1 ? *(size_t *)((char *)x + 8) : x->flag >> 2; } //:
C size_t h_size_whole(const Second *x) { return x->flag & 1 ? *(size_t *)((char *)x + 8) : x->flag; } //:
C size_t h_size_turned(const Second *x) { return x->flag & 1 ? x->flag >> 1 : *(size_t *)((char *)x + 8); } //:
// Counts that are no shared_ptr: from 1 on, another entry of the table, somebody else behind it, one more thing to do.
struct Counted { virtual void one(); virtual void two(); virtual void last(); virtual void more(); std::atomic<long> n, w; };
C void h_count_from_one(Counted *c) { if (c && c->n.fetch_sub(1) == 1) c->last(); } //:
C void h_count_alone(Counted *c) { if (c && c->n.fetch_sub(1) == 0) c->last(); } //:
C void h_count_other(Counted *c) { if (c && c->n.fetch_sub(1) == 0) { c->last(); take(c); } } //:
C void h_count_two(Counted *c) { if (c && c->n.fetch_sub(2) == 0) { c->last(); take(c); } } //:
C long h_count_read(Counted *c) { long n = c->n.fetch_sub(1); if (n == 0) { c->last(); take(c); } return n; } //:
// A flag with the lowest bit that somebody else asks for.
unsigned char h_flag;
C int h_once_other(int k) { if (!(__atomic_load_n(&h_flag, __ATOMIC_ACQUIRE) & 1) && ask(k)) return 1; return 0; } //:
C int h_once_second_bit() { if (!(h_flag & 2) && ask((int)(long)&h_flag)) return 1; return 0; } //:
