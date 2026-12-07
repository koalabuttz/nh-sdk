/* Dump the game's monster and object tables as JSON lines, for the
 * reference wiki generator (tools/wiki/gen_tables.py).  Built against
 * src/monst.c and src/objects.c, so the numbers are the game's own. */
#include "config.h"
#include "weight.h"
#include "permonst.h"
#include "obj.h"
#include "objclass.h"
#include <stdio.h>

extern struct permonst mons[];
extern struct objclass objects[];
extern struct objdescr obj_descr[];
void monst_globals_init(void);
void objects_globals_init(void);

static void
str(const char *s)
{
    if (!s) {
        fputs("null", stdout);
        return;
    }
    putchar('"');
    for (; *s; s++) {
        if (*s == '"' || *s == '\\')
            putchar('\\');
        putchar(*s);
    }
    putchar('"');
}

int
main(void)
{
    int i, j;

    monst_globals_init();
    objects_globals_init();
    for (i = 0; i < NUMMONS; i++) {
        const struct permonst *p = &mons[i];
        printf("{\"t\":\"mon\",\"i\":%d,\"names\":[", i);
        for (j = 0; j < NUM_MGENDERS; j++) {
            if (j)
                putchar(',');
            str(p->pmnames[j]);
        }
        printf("],\"mlet\":%d,\"lvl\":%d,\"mov\":%d,\"ac\":%d,\"mr\":%d,"
               "\"aln\":%d,\"geno\":%u,\"atk\":[",
               p->mlet, p->mlevel, p->mmove, p->ac, p->mr, p->maligntyp,
               (unsigned) p->geno);
        for (j = 0; j < NATTK; j++)
            printf("%s[%d,%d,%d,%d]", j ? "," : "", p->mattk[j].aatyp,
                   p->mattk[j].adtyp, p->mattk[j].damn, p->mattk[j].damd);
        printf("],\"wt\":%u,\"nut\":%u,\"snd\":%u,\"siz\":%u,\"mres\":%u,"
               "\"conv\":%u,\"f1\":%lu,\"f2\":%lu,\"f3\":%u,\"diff\":%u,"
               "\"col\":%u}\n",
               p->cwt, p->cnutrit, p->msound, p->msize, p->mresists,
               p->mconveys, p->mflags1, p->mflags2, p->mflags3,
               p->difficulty, p->mcolor);
    }
    for (i = 0; i < NUM_OBJECTS; i++) {
        const struct objclass *o = &objects[i];
        printf("{\"t\":\"obj\",\"i\":%d,\"name\":", i);
        str(obj_descr[i].oc_name);
        printf(",\"descr\":");
        str(obj_descr[i].oc_descr);
        printf(",\"cls\":%d,\"prob\":%d,\"wt\":%u,\"cost\":%d,\"sdam\":%d,"
               "\"ldam\":%d,\"oc1\":%d,\"oc2\":%d,\"nut\":%u,\"sub\":%d,"
               "\"prop\":%u,\"dir\":%u,\"mat\":%u,\"delay\":%d,\"magic\":%u,"
               "\"charged\":%u,\"unique\":%u,\"nowish\":%u,\"big\":%u,"
               "\"merge\":%u,\"col\":%u}\n",
               o->oc_class, o->oc_prob, o->oc_weight, o->oc_cost,
               o->oc_wsdam, o->oc_wldam, o->oc_oc1, o->oc_oc2,
               o->oc_nutrition, o->oc_subtyp, o->oc_oprop, o->oc_dir,
               o->oc_material, o->oc_delay, o->oc_magic, o->oc_charged,
               o->oc_unique, o->oc_nowish, o->oc_big, o->oc_merge,
               o->oc_color);
    }
    return 0;
}
