// primesearch: runs PRST over a list of candidate numbers until one turns out to be prime.
//
//   N = (P + c) * 2^M + 1     P and M are fixed by the job; c is the candidate.
//
// job.txt         line 1: title   line 2: M   line 3: expected number of tests   line 4: P (decimal)
// candidates.txt  one c per line (survivors of the sieve)
//
// Each PC works through the candidates in its own random order, so several PCs can share a job
// with no server and very little overlap. Progress is kept in results.csv; closing the window is safe.
#include <windows.h>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <fstream>
#include <random>
#include <set>
#include <sstream>
#include <string>
#include <vector>
#include <algorithm>
using namespace std;

static string slurp(const string& p) { ifstream f(p, ios::binary); stringstream s; s << f.rdbuf(); return s.str(); }
static bool exists(const string& p) { return GetFileAttributesA(p.c_str()) != INVALID_FILE_ATTRIBUTES; }
static int fail(const string& m) { printf("\nProblem: %s\nPress Enter to close.\n", m.c_str()); getchar(); return 1; }

static string add(string a, unsigned long long c) {            // decimal string + small number
    for (size_t i = a.size(); c && i-- > 0;) { c += a[i] - '0'; a[i] = char('0' + c % 10); c /= 10; }
    while (c) { a.insert(a.begin(), char('0' + c % 10)); c /= 10; }
    return a;
}
static int physicalCores() {
    DWORD n = 0; GetLogicalProcessorInformation(nullptr, &n);
    vector<SYSTEM_LOGICAL_PROCESSOR_INFORMATION> v(n / sizeof(SYSTEM_LOGICAL_PROCESSOR_INFORMATION) + 1);
    n = DWORD(v.size() * sizeof(v[0]));
    if (!GetLogicalProcessorInformation(v.data(), &n)) return 1;
    int c = 0; for (size_t i = 0; i < n / sizeof(v[0]); i++) c += v[i].Relationship == RelationProcessorCore;
    return max(1, c);
}
static string span(double s) {
    char b[64];
    if (s < 5400) snprintf(b, sizeof b, "%.0f minutes", s / 60); else if (s < 172800) snprintf(b, sizeof b, "%.1f hours", s / 3600);
    else snprintf(b, sizeof b, "%.1f days", s / 86400);
    return b;
}

struct Slot { HANDLE h = nullptr; unsigned long long c = 0; string dir; ULONGLONG t0 = 0; int fails = 0; };

int main(int argc, char** argv) {
    char me[MAX_PATH]; GetModuleFileNameA(nullptr, me, MAX_PATH);
    string here = string(me).substr(0, string(me).find_last_of("\\/")); SetCurrentDirectoryA(here.c_str());
    HANDLE only = CreateMutexA(nullptr, TRUE, "primesearch-one-at-a-time");
    if (only && GetLastError() == ERROR_ALREADY_EXISTS) return fail("primesearch is already running in another window.");

    int cores = physicalCores(), n = max(1, cores - 1), limit = 0;
    for (int i = 1; i + 1 < argc; i += 2) {
        if (!strcmp(argv[i], "-n")) n = max(1, min(256, atoi(argv[i + 1])));
        if (!strcmp(argv[i], "-limit")) limit = atoi(argv[i + 1]);   // stop after this many tests (for trying it out)
    }
    if (!exists("prst.exe") || !exists("libgmp-gw1.dll")) return fail("prst.exe or libgmp-gw1.dll is missing from this folder.");
    ifstream job("job.txt"); string title, sM, sE, P;
    getline(job, title); getline(job, sM); getline(job, sE); getline(job, P);
    auto trim = [](string& s) { while (!s.empty() && isspace((unsigned char)s.back())) s.pop_back(); };
    trim(title); trim(sM); trim(sE); trim(P);
    if (P.empty() || sM.empty()) return fail("job.txt is missing or damaged.");
    double expected = max(1.0, atof(sE.c_str()));
    vector<unsigned long long> cand; { ifstream f("candidates.txt"); unsigned long long c; while (f >> c) cand.push_back(c); }
    if (cand.empty()) return fail("candidates.txt is missing or empty.");
    if (exists("FOUND.txt")) { printf("This job is already finished:\n\n%s\nPress Enter to close.\n", slurp("FOUND.txt").c_str()); getchar(); return 0; }

    unsigned seed = 0; { ifstream f("order.txt"); f >> seed; }
    if (!seed) { seed = random_device{}() | 1; ofstream("order.txt") << seed << "\n"; }
    mt19937 rng(seed); for (size_t i = cand.size(); i-- > 1;) swap(cand[i], cand[rng() % (i + 1)]);

    set<unsigned long long> done; double busy = 0;
    { ifstream f("results.csv"); string l; while (getline(f, l)) { unsigned long long c; char r[64]; double s;
        if (sscanf(l.c_str(), "%llu,%63[^,],%lf", &c, r, &s) == 3) { done.insert(c); busy += s; } } }
    if (!exists("results.csv")) ofstream("results.csv") << "candidate,result,seconds,finished\n";

    HANDLE group = CreateJobObjectA(nullptr, nullptr);          // closing this window also stops the workers
    JOBOBJECT_EXTENDED_LIMIT_INFORMATION li{}; li.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE;
    SetInformationJobObject(group, JobObjectExtendedLimitInformation, &li, sizeof li);
    SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED); // stay awake while searching
    CreateDirectoryA("work", nullptr);

    printf("%s\n%zu digits. On average a prime takes about %.0f tests, but it is pure luck.\n", title.c_str(), size_t((double)P.size() + atof(sM.c_str()) * 0.30103), expected);
    printf("Running %d tests at a time (this PC has %d cores), at low priority.\n", n, cores);
    printf("Close this window whenever you like. It picks up where it left off next time.\n\n");
    if (!done.empty()) printf("Welcome back: %zu tests already done here.\n", done.size());

    vector<Slot> slot(n); set<unsigned long long> taken; size_t next = 0; int session = 0; ULONGLONG start = GetTickCount64(); double sessionBusy = 0;
    auto prepare = [&](Slot& s, unsigned long long c, bool fresh) {
        s.c = c; taken.insert(c);
        if (fresh) {
            WIN32_FIND_DATAA fd; HANDLE h = FindFirstFileA((s.dir + "\\*").c_str(), &fd);
            if (h != INVALID_HANDLE_VALUE) { do { if (!(fd.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY)) DeleteFileA((s.dir + "\\" + fd.cFileName).c_str()); } while (FindNextFileA(h, &fd)); FindClose(h); }
            ofstream(s.dir + "\\n.txt", ios::binary) << add(P, c) << "*2^" << sM << "+1\n";
            ofstream(s.dir + "\\c.txt") << c << "\n";
        }
    };
    auto launch = [&](Slot& s) {
        STARTUPINFOA si{}; si.cb = sizeof si; PROCESS_INFORMATION pi{};
        string cmd = "\"" + here + "\\prst.exe\" -batch n.txt -fermat -t 1", dir = here + "\\" + s.dir;
        if (!CreateProcessA(nullptr, &cmd[0], nullptr, nullptr, FALSE, CREATE_NO_WINDOW | IDLE_PRIORITY_CLASS | CREATE_SUSPENDED, nullptr, dir.c_str(), &si, &pi)) return false;
        AssignProcessToJobObject(group, pi.hProcess); ResumeThread(pi.hThread); CloseHandle(pi.hThread); s.h = pi.hProcess; s.t0 = GetTickCount64(); return true;
    };
    auto fill = [&](Slot& s) {
        while (next < cand.size() && (done.count(cand[next]) || taken.count(cand[next]))) next++;
        if (next >= cand.size()) return false;
        prepare(s, cand[next++], true); return launch(s);
    };
    for (int i = 0; i < n; i++) {                                // resume half-finished tests first
        Slot& s = slot[i]; s.dir = "work\\" + to_string(i); CreateDirectoryA(s.dir.c_str(), nullptr);
        unsigned long long c = 0; bool have = false; { ifstream f(s.dir + "\\c.txt"); have = bool(f >> c); }
        if (have) have = find(cand.begin(), cand.end(), c) != cand.end();
        if (have && !done.count(c) && !taken.count(c)) { prepare(s, c, false); if (!launch(s)) return fail("could not start prst.exe."); }
    }
    for (auto& s : slot) if (!s.h && !fill(s)) return fail("could not start prst.exe.");

    for (;;) {
        vector<HANDLE> hs; vector<int> who; for (int i = 0; i < n; i++) if (slot[i].h && hs.size() < MAXIMUM_WAIT_OBJECTS) { hs.push_back(slot[i].h); who.push_back(i); }
        if (hs.empty()) return fail("every candidate in this job has been tested.");
        DWORD w = WaitForMultipleObjects(DWORD(hs.size()), hs.data(), FALSE, 1000);
        if (w >= WAIT_OBJECT_0 && w < WAIT_OBJECT_0 + hs.size()) {
            Slot& s = slot[who[w - WAIT_OBJECT_0]]; CloseHandle(s.h); s.h = nullptr;
            double secs = (GetTickCount64() - s.t0) / 1000.0; string r = slurp(s.dir + "\\result.txt"), verdict;
            size_t p = r.find("RES64: ");
            if (r.find("is a probable prime") != string::npos || r.find("is prime") != string::npos) verdict = "PRIME";
            else if (p != string::npos) verdict = r.substr(p + 7, 16);
            if (verdict.empty()) {                                // crashed or was interrupted: try the same number again
                if (++s.fails > 5) return fail("prst.exe keeps stopping early. See the work folder.");
                Sleep(1000); if (!launch(s)) return fail("could not restart prst.exe."); continue;
            }
            s.fails = 0; time_t t = time(nullptr); char when[32]; strftime(when, sizeof when, "%Y-%m-%d %H:%M:%S", localtime(&t));
            { ofstream f("results.csv", ios::app); f << s.c << "," << verdict << "," << secs << "," << when << "\n"; }
            done.insert(s.c); session++; busy += secs; sessionBusy += secs;
            if (verdict == "PRIME") {
                stringstream m; m << title << "\nPrime found with candidate c = " << s.c << "\nN = (P + " << s.c << ") * 2^" << sM << " + 1\nFound " << when << " after " << done.size() << " tests on this PC.\n"
                    "This is a probable prime until it has been proved. Send this file back.\n";
                ofstream("FOUND.txt") << m.str(); CloseHandle(group); SetThreadExecutionState(ES_CONTINUOUS);
                printf("\n\n*** FOUND ONE! ***\n\n%s\n", m.str().c_str()); for (int i = 0; i < 5; i++) { Beep(700 + 150 * i, 200); }
                printf("Press Enter to close.\n"); getchar(); return 0;
            }
            if (limit && session >= limit) { printf("\nStopped after %d tests, as asked.\n", session); return 0; }
            if (!fill(s) ) continue;
        }
        double up = (GetTickCount64() - start) / 1000.0, each = done.empty() ? 0 : busy / done.size();
        if (session) printf("\r%zu tests done | %.0f s per test | average wait for a prime: %s | running %s      ", done.size(), each, span(expected * each / n).c_str(), span(up).c_str());
        else printf("\rFirst tests running... %s      ", span(up).c_str());
        fflush(stdout);
    }
}
