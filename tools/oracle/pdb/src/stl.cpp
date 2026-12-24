// Containers and other library types, in functions that are not inlined.
#include <any>
#include <array>
#include <atomic>
#include <chrono>
#include <condition_variable>
#include <deque>
#include <filesystem>
#include <functional>
#include <future>
#include <iostream>
#include <list>
#include <map>
#include <memory>
#include <mutex>
#include <optional>
#include <queue>
#include <regex>
#include <set>
#include <sstream>
#include <string>
#include <string_view>
#include <thread>
#include <tuple>
#include <unordered_map>
#include <unordered_set>
#include <variant>
#include <vector>
#define KEEP __declspec(noinline)
struct Item { std::string name; int count; std::vector<std::shared_ptr<Item>> parts; std::optional<double> price; bool operator<(const Item &o) const { return count < o.count; } };
struct World { std::unordered_map<std::string, std::unique_ptr<Item>> items; std::map<int, std::vector<Item>> levels; std::set<Item> sorted; std::deque<Item *> queue; std::list<std::pair<int, Item>> pairs;
  std::array<std::atomic<int>, 4> counts; std::mutex lock; std::function<int(const Item &, std::string_view)> rule; std::variant<int, std::string, Item> last; std::tuple<int, char, std::string> triple; std::any any;
  std::chrono::steady_clock::time_point start; std::filesystem::path where; std::weak_ptr<Item> weak; std::condition_variable wake; std::priority_queue<int> best; std::unordered_set<std::u16string> seen; std::vector<bool> bits; };
KEEP int add(World &w, std::string name, int n) { std::lock_guard<std::mutex> g(w.lock); auto it = std::make_unique<Item>(); it->name = name; it->count = n; it->parts.push_back(std::make_shared<Item>()); it->price = n * 1.5; w.levels[n].push_back(*it); w.sorted.insert(*it); w.queue.push_back(it.get()); w.pairs.emplace_back(n, *it); w.last = *it; w.items[name] = std::move(it); return (int)w.items.size(); }
KEEP int visit(World &w) { int t = 0; for (auto &[k, v] : w.items) t += v->count + (int)k.size(); std::visit([&](auto &&x) { t += (int)sizeof(x); }, w.last); w.any = t; w.best.push(t); w.bits.push_back(true); w.seen.insert(u"x"); if (w.rule) t += w.rule(*w.queue.front(), "abc"); return t; }
KEEP std::string text(const World &w) { std::ostringstream o; for (auto &l : w.levels) o << l.first << ":" << l.second.size() << " "; if (std::regex_search(o.str(), std::regex("[0-9]+:"))) o << w.where.string(); return o.str(); }
KEEP int fails(int a) { try { if (a > 3) throw std::runtime_error("too big"); if (a < 0) throw a; return a; } catch (const std::exception &e) { return (int)std::string(e.what()).size(); } catch (int i) { return i * 2; } }
int main(int argc, char **argv) { World w; w.rule = [argc](const Item &i, std::string_view s) { return i.count + (int)s.size() + argc; }; w.where = argv[0]; add(w, "one", 1); add(w, "two", 2); std::cout << visit(w) << text(w) << fails(argc) << std::endl; auto f = std::async([] { return 3; }); std::thread t([&] { w.counts[1]++; }); t.join(); std::sort(argv, argv + argc); return f.get(); }
