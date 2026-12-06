/* agent_eval.c -- the evaluation log: per-life facts for scoring.
 *
 * When the trusted launcher asks for it (AG_HS_F_EVAL), the engine writes
 * one JSON line per life event to "eval.jsonl" in the private episode root.
 * The launcher appends those lines to a file its own controller names after
 * the worker has exited (sys/unix/agent_runner.c, --eval-out), so the log
 * never crosses the player channel and the agent never holds the pen.
 *
 * The log records raw facts, not a score: when the hero first reaches each
 * level, each new peak experience level, each achievement the engine
 * records, reaching the Oracle, saves, and how the life ended (a death, a
 * quit, or the per-life turn cap).  The scorer (sdk/nhsdk/bench.py) turns
 * them into numbers, so a formula can change without touching the engine.
 *
 * Events are found by polling the engine's own records once per pass of
 * moveloop_core() (u.ulevelpeak, u.uachieved[], the VISITED level flags),
 * so no game code path needs a hook of its own.  A turn stamp is the turn
 * counter at the poll, at most one turn after the event.  Records that end
 * a life (death, cap) poll first, so nothing reached on the last turn is
 * missed.
 *
 * Every line carries "ev" and "turn".  Kinds:
 *   start    a new game: seed, turn cap, version and git commit, role,
 *            race, gender, alignment, starting experience level
 *   restore  a restored game: the same, plus the life so far (deepest
 *            level, peak experience level, achievements)
 *   level    first arrival on a level: dnum, dlevel, dungeon, depth and
 *            the special level's name ("oracle", "minetn-3", ...) or null
 *   xl       a new peak experience level
 *   ach      an achievement: its number and a stable name
 *   oracle   first time inside the Oracle's centre room (Delphi)
 *   saving / saved   around a save; the life continues after a restore
 *   end      the life is over: how ("died", "quit", "cap", ...), the
 *            killer text, what the hero was helpless from, a counted
 *            command or occupation still running, where, deepest
 *            level, experience level and its peak, hit points, hunger
 *            and every achievement
 */

#include "hack.h"
#include "winagent.h"

#include <errno.h>
#include <fcntl.h>
#include <unistd.h>

#define EV_LINE_MAX 4096

static int ev_fd = -1;
static boolean ev_failed = FALSE;
static boolean ev_begun = FALSE;
static boolean ev_closed = FALSE;   /* an "end" record has been written */
static int ev_xl = 0;               /* peak experience level logged */
static int ev_ach = 0;              /* entries of u.uachieved[] logged */
static boolean ev_oracle = FALSE;
static unsigned char ev_seen[MAXLINFO];

/* Stable names for 'enum achivements' (include/you.h), by number. */
static const char *const ev_ach_names[N_ACH] = {
    "",
    "bell", "gehennom", "candelabrum", "book", "invocation", "amulet",
    "endgame", "astral", "ascended", "mines_prize", "soko_prize", "medusa",
    "blind", "nudist", "mines", "minetown", "shop", "temple", "oracle",
    "novel", "sokoban", "bigroom",
    "rank1", "rank2", "rank3", "rank4", "rank5", "rank6", "rank7", "rank8",
    "tune",
};

/* Stable names for the ways a game ends (the order of hack.h's DIED ...
 * ASCENDED). */
static const char *const ev_how_names[] = {
    "died", "choked", "poisoned", "starved", "drowned", "burned",
    "dissolved", "crushed", "stoned", "slimed", "genocided", "panicked",
    "tricked", "quit", "escaped", "ascended",
};

static const char *const ev_hunger_names[] = {
    "satiated", "not_hungry", "hungry", "weak", "fainting", "fainted",
    "starved",
};

/* ---- a bounded JSON line ------------------------------------------- */

struct ev_line {
    char buf[EV_LINE_MAX];
    size_t len;
    boolean overflow;
};

static void
ev_raw(struct ev_line *ln, const char *s)
{
    size_t n = strlen(s);

    if (ln->overflow || ln->len + n >= sizeof ln->buf - 2) {
        ln->overflow = TRUE;
        return;
    }
    memcpy(ln->buf + ln->len, s, n);
    ln->len += n;
}

static void
ev_str(struct ev_line *ln, const char *s)
{
    char esc[8];

    ev_raw(ln, "\"");
    for (; s && *s; ++s) {
        unsigned char c = (unsigned char) *s;

        if (c == '"' || c == '\\') {
            esc[0] = '\\', esc[1] = (char) c, esc[2] = '\0';
            ev_raw(ln, esc);
        } else if (c < 0x20 || c >= 0x7f) {
            /* engine text is ASCII; anything else is replaced, never
             * passed through as a broken byte */
            Snprintf(esc, sizeof esc, "\\u%04x", (unsigned) c);
            ev_raw(ln, esc);
        } else {
            esc[0] = (char) c, esc[1] = '\0';
            ev_raw(ln, esc);
        }
    }
    ev_raw(ln, "\"");
}

static void
ev_key(struct ev_line *ln, const char *key)
{
    ev_raw(ln, ",");
    ev_str(ln, key);
    ev_raw(ln, ":");
}

static void
ev_kstr(struct ev_line *ln, const char *key, const char *val)
{
    ev_key(ln, key);
    if (val)
        ev_str(ln, val);
    else
        ev_raw(ln, "null");
}

static void
ev_knum(struct ev_line *ln, const char *key, long long val)
{
    char num[32];

    ev_key(ln, key);
    Snprintf(num, sizeof num, "%lld", val);
    ev_raw(ln, num);
}

static void
ev_kunum(struct ev_line *ln, const char *key, unsigned long long val)
{
    char num[32];

    ev_key(ln, key);
    Snprintf(num, sizeof num, "%llu", val);
    ev_raw(ln, num);
}

static void
ev_begin(struct ev_line *ln, const char *ev)
{
    ln->len = 0;
    ln->overflow = FALSE;
    ev_raw(ln, "{\"ev\":");
    ev_str(ln, ev);
    ev_knum(ln, "turn", (long long) svm.moves);
}

static boolean
ev_enabled(void)
{
    return agent_mode() && agent_trusted_eval() && !ev_failed;
}

static void
ev_open(void)
{
    char path[BUFSZ];
    const char *root = agent_trusted_writable_root();

    if (ev_fd >= 0 || ev_failed)
        return;
    if (!root || strlen(root) + sizeof "/eval.jsonl" > sizeof path) {
        ev_failed = TRUE;
        agent_private_diag("eval: episode root path too long");
        return;
    }
    Snprintf(path, sizeof path, "%s/eval.jsonl", root);
    ev_fd = open(path, O_WRONLY | O_CREAT | O_APPEND | O_CLOEXEC, 0600);
    if (ev_fd < 0) {
        ev_failed = TRUE;
        agent_private_diag("eval: cannot open the evaluation log");
    }
}

static void
ev_emit(struct ev_line *ln)
{
    size_t off = 0;

    if (ln->overflow) {
        /* never write a truncated record; say so in the log instead */
        ln->len = 0;
        ln->overflow = FALSE;
        ev_raw(ln, "{\"ev\":\"overflow\"");
        ev_knum(ln, "turn", (long long) svm.moves);
    }
    ev_raw(ln, "}\n");
    ev_open();
    if (ev_fd < 0)
        return;
    while (off < ln->len) {
        ssize_t n = write(ev_fd, ln->buf + off, ln->len - off);

        if (n < 0 && errno == EINTR)
            continue;
        if (n <= 0) {
            ev_failed = TRUE;
            agent_private_diag("eval: write to the evaluation log failed");
            return;
        }
        off += (size_t) n;
    }
}

/* ---- facts --------------------------------------------------------- */

static void
ev_character(struct ev_line *ln)
{
    uint64_t seed;

    if (agent_trusted_seed(&seed))
        ev_kunum(ln, "seed", (unsigned long long) seed);
    else
        ev_kstr(ln, "seed", (const char *) 0);
    ev_kunum(ln, "turn_cap", (unsigned long long) agent_trusted_turn_cap());
    {
        char vbuf[64];

        Snprintf(vbuf, sizeof vbuf, "%d.%d.%d", VERSION_MAJOR, VERSION_MINOR,
                 PATCHLEVEL);
        ev_kstr(ln, "version", vbuf);
        ev_kstr(ln, "git", nomakedefs.git_sha);
    }
    ev_kstr(ln, "role", gu.urole.name.m);
    ev_kstr(ln, "race", gu.urace.noun);
    ev_kstr(ln, "gender", genders[flags.female ? 1 : 0].adj);
    ev_kstr(ln, "align", aligns[1 - u.ualignbase[A_ORIGINAL]].adj);
}

static void
ev_achievements(struct ev_line *ln)
{
    int i;
    boolean first = TRUE;

    ev_key(ln, "achievements");
    ev_raw(ln, "[");
    for (i = 0; i < N_ACH && u.uachieved[i]; ++i) {
        int a = abs(u.uachieved[i]);

        if (a <= 0 || a >= N_ACH)
            continue;
        if (!first)
            ev_raw(ln, ",");
        ev_str(ln, ev_ach_names[a]);
        first = FALSE;
    }
    ev_raw(ln, "]");
}

/* The highest experience level this life has had.  u.ulevelpeak is only
 * raised by gaining a level, so it reads 0 before the first gain. */
static int
ev_peak(void)
{
    return u.ulevel > u.ulevelpeak ? u.ulevel : u.ulevelpeak;
}

static void
ev_where(struct ev_line *ln)
{
    ev_knum(ln, "dnum", (long long) u.uz.dnum);
    ev_knum(ln, "dlevel", (long long) u.uz.dlevel);
    ev_knum(ln, "depth", (long long) depth(&u.uz));
    ev_knum(ln, "maxdepth", (long long) deepest_lev_reached(FALSE));
    ev_knum(ln, "xl", (long long) u.ulevel);
    ev_knum(ln, "maxxl", (long long) ev_peak());
}

/* ---- polling ------------------------------------------------------- */

static void
ev_level_seen_init(void)
{
    int i;

    for (i = 0; i < MAXLINFO; ++i)
        ev_seen[i] = (svl.level_info[i].flags & VISITED) ? 1 : 0;
}

static void
ev_check_level(void)
{
    xint16 ledger;
    struct ev_line ln;
    s_level *sp;

    if (!u.uz.dlevel)
        return; /* between levels */
    ledger = ledger_no(&u.uz);
    if (ledger < 0 || ledger >= MAXLINFO || ev_seen[ledger])
        return;
    ev_seen[ledger] = 1;
    sp = Is_special(&u.uz);
    ev_begin(&ln, "level");
    ev_knum(&ln, "dnum", (long long) u.uz.dnum);
    ev_knum(&ln, "dlevel", (long long) u.uz.dlevel);
    ev_kstr(&ln, "dungeon", svd.dungeons[u.uz.dnum].dname);
    ev_knum(&ln, "depth", (long long) depth(&u.uz));
    ev_kstr(&ln, "special", sp ? sp->proto : (const char *) 0);
    ev_emit(&ln);
}

static void
ev_check_progress(void)
{
    struct ev_line ln;

    if (ev_peak() > ev_xl) {
        ev_xl = ev_peak();
        ev_begin(&ln, "xl");
        ev_knum(&ln, "xl", (long long) ev_xl);
        ev_emit(&ln);
    }
    while (ev_ach < N_ACH && u.uachieved[ev_ach]) {
        int a = abs(u.uachieved[ev_ach]);

        ++ev_ach;
        if (a <= 0 || a >= N_ACH)
            continue;
        ev_begin(&ln, "ach");
        ev_knum(&ln, "id", (long long) a);
        ev_kstr(&ln, "name", ev_ach_names[a]);
        ev_emit(&ln);
    }
    if (!ev_oracle && Is_oracle_level(&u.uz) && isok(u.ux, u.uy)
        && *in_rooms(u.ux, u.uy, DELPHI)) {
        ev_oracle = TRUE;
        ev_begin(&ln, "oracle");
        ev_emit(&ln);
    }
}

static void
ev_start(void)
{
    struct ev_line ln;

    ev_begun = TRUE;
    if (agent_restore_mode()) {
        /* the life so far is in the save; carry on from it without
         * logging old events twice */
        ev_level_seen_init();
        ev_xl = ev_peak();
        for (ev_ach = 0; ev_ach < N_ACH && u.uachieved[ev_ach]; ++ev_ach)
            ;
        ev_oracle = FALSE; /* not in the save; logging it again is harmless */
        ev_begin(&ln, "restore");
        ev_character(&ln);
        ev_where(&ln);
        ev_achievements(&ln);
        ev_emit(&ln);
    } else {
        (void) memset(ev_seen, 0, sizeof ev_seen);
        ev_xl = ev_peak();
        ev_ach = 0;
        ev_begin(&ln, "start");
        ev_character(&ln);
        ev_knum(&ln, "xl", (long long) ev_xl);
        ev_emit(&ln);
    }
}

void
agent_eval_poll(void)
{
    if (!ev_enabled() || ev_closed)
        return;
    if (!ev_begun)
        ev_start();
    ev_check_level();
    ev_check_progress();
}

/* ---- ends of a life ------------------------------------------------ */

static void
ev_end_record(const char *how, const char *killer)
{
    struct ev_line ln;

    ev_begin(&ln, "end");
    ev_kstr(&ln, "how", how);
    ev_kstr(&ln, "killer", killer);
    ev_kstr(&ln, "helpless",
            gm.multi < 0 ? (gm.multi_reason ? gm.multi_reason : "helpless")
                         : (const char *) 0);
    /* what the player had the hero doing: a counted or repeated command
     * still running, or an occupation such as searching or eating */
    ev_knum(&ln, "repeat", (long long) (gm.multi > 0 ? gm.multi : 0));
    ev_kstr(&ln, "occupation",
            go.occupation ? go.occtxt : (const char *) 0);
    ev_kstr(&ln, "dungeon", u.uz.dlevel ? svd.dungeons[u.uz.dnum].dname
                                        : (const char *) 0);
    ev_where(&ln);
    ev_knum(&ln, "hp", (long long) (Upolyd ? u.mh : u.uhp));
    ev_knum(&ln, "hpmax", (long long) (Upolyd ? u.mhmax : u.uhpmax));
    ev_kstr(&ln, "hunger",
            ((int) u.uhs < SIZE(ev_hunger_names))
                ? ev_hunger_names[u.uhs] : (const char *) 0);
    ev_achievements(&ln);
    ev_emit(&ln);
    ev_closed = TRUE;
}

void
agent_eval_end(int how)
{
    char kbuf[BUFSZ];

    if (!ev_enabled() || ev_closed)
        return;
    agent_eval_poll();
    kbuf[0] = '\0';
    if (how != QUIT && how != ESCAPED && how != ASCENDED)
        formatkiller(kbuf, sizeof kbuf, how, FALSE);
    ev_end_record((how >= 0 && how < SIZE(ev_how_names)) ? ev_how_names[how]
                                                          : "unknown",
                  kbuf[0] ? kbuf : (const char *) 0);
}

void
agent_eval_saving(void)
{
    struct ev_line ln;

    if (!ev_enabled() || ev_closed)
        return;
    agent_eval_poll();
    ev_begin(&ln, "saving");
    ev_where(&ln);
    ev_emit(&ln);
}

void
agent_eval_saved(void)
{
    struct ev_line ln;

    if (!ev_enabled() || ev_closed)
        return;
    ev_begin(&ln, "saved");
    ev_emit(&ln);
}

/* The per-life turn cap.  Called when the turn counter has just moved to a
 * new turn, so turns 1 .. cap have been played in full when the counter
 * passes the cap.  The life is recorded as it stands (alive), the player is
 * shown why the episode ends, and the episode closes without a save, a
 * death, bones or a score entry.  Enforced whether or not the log is on. */
void
agent_eval_turn(void)
{
    uint64_t cap;
    winid w;
    char buf[BUFSZ];

    if (!agent_mode())
        return;
    cap = agent_trusted_turn_cap();
    if (!cap || (uint64_t) svm.moves <= cap)
        return;

    if (ev_enabled() && !ev_closed) {
        long now = svm.moves;

        agent_eval_poll();
        /* the record is stamped with the last turn played */
        svm.moves = (long) cap;
        ev_end_record("cap", (const char *) 0);
        svm.moves = now;
    }
    ev_closed = TRUE;

    program_state.something_worth_saving = 0;
    w = create_nhwindow(NHW_TEXT);
    Snprintf(buf, sizeof buf,
             "Turn limit reached: this life ends after turn %llu, alive.",
             (unsigned long long) cap);
    putstr(w, 0, buf);
    putstr(w, 0, "");
    Snprintf(buf, sizeof buf,
             "You were on dungeon level %d at experience level %d.",
             depth(&u.uz), u.ulevel);
    putstr(w, 0, buf);
    display_nhwindow(w, TRUE);
    destroy_nhwindow(w);
    clearlocks();
    exit_nhwindows((char *) 0);
    nh_terminate(EXIT_SUCCESS);
}
