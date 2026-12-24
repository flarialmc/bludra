/* C, whose records differ: no classes, functions without prototypes, tags that were never completed. */
#define KEEP __declspec(noinline)
struct node { struct node *next; union { int i; float f; } v; unsigned flag : 1, kind : 3; };
typedef struct point { int x, y; } point_t;
typedef struct { char *s; struct opaque *o; enum mode { OFF, ON = 4 } m; } blob;
enum mode global_mode = ON; static struct node nodes[3]; int counters[2][2]; volatile int csink;
int old_style(a, b) int a; char *b; { return a + *b; }
KEEP int no_proto() { return csink; }
KEEP int walk(struct node *n) { int t = 0; while (n) { t += n->flag ? n->v.i : (int)n->v.f; n = n->next; } return t; }
KEEP point_t move(point_t p, int d) { p.x += d; p.y -= d; return p; }
KEEP int uses(blob *b, int (*cb)()) { return b->m == ON ? cb(b->s) : 0; }
KEEP int c_entry(int n) { blob b = { "x", 0, ON }; point_t p = { n, 2 }; nodes[0].next = &nodes[1]; p = move(p, 3); return old_style(1, "b") + no_proto() + walk(nodes) + p.x + uses(&b, no_proto) + global_mode + counters[1][n & 1]; }
