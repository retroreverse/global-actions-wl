/***************************************************************************
 *                                                                         *
 *   TTIGLA.C                                                              *
 *                                                                         *
 *   Global Actions (WL) 3.20 for The Major BBS 6.2 (DOS)                  *
 *   Tessier Technologies, Inc.                                            *
 *                                                                         *
 *   Action words that work from anywhere on the system, not only from     *
 *   the teleconference, with a sysop's editor for the words and for the   *
 *   places (module and substate) where "everyone here" may be used.       *
 *                                                                         *
 *   Source reconstructed from TTIGLA.DLL of 1995-08-28.                   *
 *                                                                         *
 ***************************************************************************/

#include "gcomm.h"
#include "majorbbs.h"
#include "ttigla.h"

#ifdef GCWINNT
#define USR_CLS   usrcls
#define USR_AT(i) (*usroff(i))
#else
#define USR_CLS   class
#define USR_AT(i) user[i]
#endif

#define VERSION   "3.20"
#define ANSION       1        /* usracc.ansifl: user has ANSI on            */
#ifndef CYCLE
#define CYCLE      240        /* btuinj() status that keeps a list going    */
#endif
#define ROOM       200        /* output buffer space wanted for a list line */
#define WRDSIZ      10        /* action word with its terminator            */
#define DSCSIZ      80        /* one of an action's texts                   */
#define VRBSIZ      20        /* the action's talk verb                     */
#define KYSIZ       15        /* key name from the configuration options    */
#define MAXFOR      10        /* people one user can forget                 */
#define NOSLOT      99        /* fndfor(),fndfre(): there is none           */
#define NOTHERE   9999        /* fndusr(): nobody online by that name       */
#define TOOMANY   9998        /* fndusr(): more than one user matches       */
#define COLUMNS      6        /* words on a line of the word list           */
#define FILCOLS      7        /* words on a line of a list file             */
#define TRYDAY    5479        /* cofdat() of the end of the sysop's trial   */

int glalon(void);
int glastt(void);
void glasts(void);
void glahup(void);
void gladel(char *userid);
void glafin(void);
int glacmd(void);
int glareg(void);
void iniopt(void);
void glahlp(void);
void rembusr(void);
int fndfor(char *userid);
void forgusr(void);
int fndfre(void);
int isforg(int unum,char *userid);
void EXPORT glaactlst(char *lstnam);
void genact(void);
int fndusr(void);
void edtmnu(void);
void shwwrd(void);
void savwrd(void);
void doact(void);
void fmtact(char *text);
void lstmod(void);
void lstsub(void);
void talkto(void);
void bldlst(void);
void shwlst(void);
int okname(char *name);
int glainj(void);

struct module glamod={        /* module interface block                     */
     "",                      /*    description for main menu               */
     glalon,                  /*    user logon supplemental routine         */
     glastt,                  /*    input routine if selected               */
     glasts,                  /*    status-input routine if selected        */
     NULL,                    /*    "injoth" routine for this module        */
     NULL,                    /*    user logoff supplemental routine        */
     glahup,                  /*    hangup (lost carrier) routine           */
     NULL,                    /*    midnight cleanup routine                */
     gladel,                  /*    delete-account routine                  */
     glafin                   /*    finish-up (sys shutdown) routine        */
};

struct action {               /* an action word, as in TTIGLAW.DAT          */
     char word[WRDSIZ];       /*   the word                                 */
     char doer[DSCSIZ];       /*   text for the user who did the action     */
     char target[DSCSIZ];     /*   text for the user it was done to         */
     char others[DSCSIZ];     /*   text for everyone else in the same place */
     char alone[DSCSIZ];      /*   text for everyone if only word was typed */
     char verb[VRBSIZ];       /*   talk verb                                */
     char key[KYSIZ];         /*   key needed, which also names its list    */
     char spare[135];
};

#ifdef GCWINNT
#pragma pack(push, 1)
typedef short BTVINT;
#else
typedef int BTVINT;
#endif

struct glausr {               /* a user's settings, as in TTIGLAU.DAT       */
     char userid[UIDSIZ];     /*   User-ID                                  */
     BTVINT actons;           /*   actions are on                           */
     BTVINT alls;             /*   wants actions done to ALL                */
     char forgot[MAXFOR][UIDSIZ];  /* people whose actions are refused      */
     BTVINT state;            /*   where the user was before the word list  */
     BTVINT substt;           /*   and the substate there                   */
     long recpos;             /*   last word shown by the word list         */
     char spare[58];
};

struct place {                /* where all can be addressed, TTIGLAM.DAT    */
     BTVINT modnum;           /*   module number                            */
     BTVINT substt;           /*   substate                                 */
     char spare[96];
};

#ifdef GCWINNT
#pragma pack(pop)
#endif

#ifdef GCWINNT
HMCVFILE glamb;               /* TTIGLA.MCV                                 */
#else
FILE *glamb;                  /* TTIGLA.MCV                                 */
#endif
BTVFILE *modbb;               /* TTIGLAM.DAT: modules and their substates   */
BTVFILE *usrbb;               /* TTIGLAU.DAT: users                         */
BTVFILE * EXPORT glawdb;      /* TTIGLAW.DAT: action words                  */
int glanum;                   /* our module (state) number                  */
struct action actrec;         /* action being done or listed                */
struct action edtrec;         /* action being edited                        */
int modidx;                   /* module number the sysop is working on      */
int edtusr;                   /* user number in the editor, -1 if none      */
struct glausr *glausr;        /* array[nterms] of users' settings           */
struct glausr *glaptr;        /* the settings of usrnum                     */
struct place modrec;          /* module and substate record                 */
char actcod[KYSIZ];           /* activation code                            */
char agekey[KYSIZ];           /* key given to users of age                  */
char *himstg;                 /* "him"                                      */
char *herstg;                 /* "her"                                      */
char *hisstg;                 /* "his"                                      */
char nedkey[KYSIZ];           /* key needed to get the age key              */
char noakey[KYSIZ];           /* key that keeps the age key away            */
char genkey[KYSIZ];           /* key for generic actions                    */
char glachr;                  /* character that starts a global command     */
char outact[500];             /* action's text with its codes filled in     */
char lstkey[KYSIZ];           /* key of the regular actions                 */
int wanact;                   /* new users have their actions on            */
int reprom;                   /* reprompt after an action                   */
int acted;                    /* the word typed was an action               */
int agechk;                   /* give the age key by age                    */
int minage;                   /* minimum age for the age key                */
int anyglo;                   /* other globals use the same character       */
int alloff;                   /* new users do not get actions to ALL        */
int txtarg;                   /* first word after the User-ID, in margv     */

void EXPORT
init__iniaction(void)         /* initialize the module                      */
{
     stzcpy(glamod.descrp,gmdnam("TTIGLA.MDF"),MNMSIZ);
     glanum=register_module(&glamod);
     glamb=opnmsg("TTIGLA.MCV");
     glawdb=opnbtv("TTIGLAW.DAT",sizeof(struct action));
     usrbb=opnbtv("TTIGLAU.DAT",sizeof(struct glausr));
     modbb=opnbtv("TTIGLAM.DAT",sizeof(struct place));
     iniopt();
     bldlst();
     globalcmd(glacmd);
     edtusr=-1;
     if (glareg()) {
          shocst(spr("Global Actions v%s active.",VERSION),
                 "Global Actions v%s.",VERSION);
     }
     else {
          shocst(spr("Global Actions v%s not registered.",VERSION),
                 "Global Actions v%s.",VERSION);
     }
}

int
glalon(void)                  /* user logs on                               */
{
     setmbk(glamb);
     if (agechk == 1) {
          if (usaptr->age >= minage && haskey(nedkey)) {
               if (!haskey(agekey)) {
                    givkey(usaptr->userid,agekey);
               }
               if (haskey(noakey)) {
                    rmvkey(usaptr->userid,agekey);
               }
          }
          else {
               if (haskey(agekey)) {
                    rmvkey(usaptr->userid,agekey);
               }
          }
     }
     setbtv(usrbb);
     if (!acqbtv(&glausr[usrnum],usaptr->userid,0)) {
          setmem(&glausr[usrnum],sizeof(struct glausr),0);
          strcpy(glausr[usrnum].userid,usaptr->userid);
          if (wanact) {
               glausr[usrnum].actons=1;
          }
          else {
               glausr[usrnum].actons=0;
          }
          if (!alloff) {
               glausr[usrnum].alls=1;
          }
          else {
               glausr[usrnum].alls=0;
          }
          insbtv(&glausr[usrnum]);
     }
     return(0);
}

int
glacmd(void)                  /* global command handler                     */
{
     int i;

     setmbk(glamb);
     if ((usrptr->flags&INVISB) == 0 && hasmkey(GLAKEY)
      && usrptr->USR_CLS == ACTUSR && glareg() && margc != 0
      && margv[0][0] == glachr && strlen(margv[0]) != 1) {
          glaptr=&glausr[usrnum];
          if (margc == 1 && sameas(margv[0]+1,"HELP")) {
               glahlp();
               return(reprom);
          }
          if (margc >= 2 && sameas(margv[0]+1,"REMEMBER")) {
               rembusr();
               return(reprom);
          }
          if (margc == 2 && sameas(margv[0]+1,"ALL")
           && sameas(margv[1],"ON")) {
               glaptr->alls=1;
               prfmsg(ALLON);
               outprf(usrnum);
               clrprf();
               return(reprom);
          }
          if (margc == 2 && sameas(margv[0]+1,"FORGET")
           && sameas(margv[1],"LIST")) {
               prfmsg(FORGETS);
               for (i=0 ; i < MAXFOR ; i++) {
                    if (strlen(glaptr->forgot[i]) != 0) {
                         prfmsg(FORUID,glaptr->forgot[i]);
                    }
               }
               outprf(usrnum);
               clrprf();
               return(reprom);
          }
          if (margc >= 2 && sameas(margv[0]+1,"FORGET")) {
               forgusr();
               return(reprom);
          }
          if (margc == 2 && sameas(margv[0]+1,"ALL")
           && sameas(margv[1],"OFF")) {
               glaptr->alls=0;
               prfmsg(ALLOFF);
               outprf(usrnum);
               clrprf();
               return(reprom);
          }
          if (margc == 2 && sameas(margv[0]+1,"ACTION")
           && sameas(margv[1],"ON")) {
               glaptr->actons=1;
               prfmsg(ACTON);
               outprf(usrnum);
               clrprf();
               return(reprom);
          }
          if (margc == 2 && sameas(margv[0]+1,"ACTION")
           && sameas(margv[1],"OFF")) {
               glaptr->actons=0;
               prfmsg(ACTOFF);
               outprf(usrnum);
               clrprf();
               return(reprom);
          }
          if (margc == 1 && sameas(margv[0]+1,"LIST")) {
               shwlst();
               return(reprom);
          }
          if (margc == 2 && sameas(margv[0]+1,"ACTION")
           && sameas(margv[1],"LIST")) {
               glaactlst(lstkey);
               return(reprom);
          }
          if (margc == 2 && sameas(margv[1],"LIST")) {
               glaactlst(margv[0]+1);
               return(reprom);
          }
          if (margc > 2 && sameas(margv[0]+1,"GA")) {
               if (!hasmkey(GENRICK)) {
                    prfmsg(SORKEYO);
                    outprf(usrnum);
                    return(reprom);
               }
               genact();
               return(reprom);
          }
          if (strlen(margv[0]) < WRDSIZ+1) {
               acted=0;
               doact();
               if (!anyglo) {
                    return(reprom);
               }
               if (acted == 1) {
                    return(reprom);
               }
          }
     }
     return(0);
}

void
gladel(char *userid)          /* account is deleted                         */
{
     setbtv(usrbb);
     if (qeqbtv(userid,0)) {
          gcrbtv(NULL,0);
          delbtv();
     }
}

void
glafin(void)                  /* system shuts down                          */
{
     clsbtv(usrbb);
     clsbtv(glawdb);
     clsbtv(modbb);
     clsmsg(glamb);
}

int
glastt(void)                  /* sysop's editor: input                      */
{
     setmbk(glamb);
     glaptr=&glausr[usrnum];
     switch (usrptr->substt) {
     case 0:
          if (edtusr != -1) {
               prfmsg(SOMALR);
               outprf(usrnum);
               clrprf();
               return(0);
          }
          usrptr->flags|=NOINJO;
          edtusr=usrnum;
          if (!hasmkey(MODKEY)) {
               edtmnu();
          }
          else {
               prfmsg(usrptr->substt=MAINM);
          }
          break;
     case LISTME:
          btuinj(usrnum,CYCLE);
          usrptr->substt=LISTIN;
          return(1);
     case LISTIN:
          if (margc == 0) {
               usrptr->substt=glaptr->substt;
               usrptr->state=glaptr->state;
               prf("\r\r");
               onsys(usaptr->userid);
               glainj();
               clrprf();
               return(1);
          }
          return(1);
     case MAINM:
          if (margc == 0) {
               prfmsg(MAINM);
          }
          else if (sameas(margv[0],"X")) {
               prfmsg(CLEAR);
               outprf(usrnum);
               clrprf();
               edtusr=-1;
               usrptr->flags&=~NOINJO;
               return(0);
          }
          else if (sameas(margv[0],"1")) {
               edtmnu();
          }
          else if (sameas(margv[0],"2")) {
               prfmsg(usrptr->substt=SUBMEN);
          }
          else {
               prfmsg(MAINM);
          }
          break;
     case SUBMEN:
          if (margc != 0) {
               if (sameas(margv[0],"X")) {
                    prfmsg(usrptr->substt=MAINM);
                    break;
               }
               if (sameas(margv[0],"1")) {
                    lstmod();
                    prfmsg(usrptr->substt=PUSRET);
                    break;
               }
               if (sameas(margv[0],"2")) {
                    lstsub();
                    prfmsg(usrptr->substt=PUSRET);
                    break;
               }
               if (sameas(margv[0],"3")) {
                    lstmod();
                    prfmsg(usrptr->substt=ACTWHT);
                    break;
               }
               if (sameas(margv[0],"4")) {
                    lstsub();
                    prfmsg(usrptr->substt=DELWHT);
                    break;
               }
          }
          prfmsg(SUBMEN);
          break;
     case DELWHT:
          if (margc == 0) {
               prfmsg(usrptr->substt=SUBMEN);
               break;
          }
          if (margc == 1 && sameas(margv[0],"X")) {
               prfmsg(usrptr->substt=SUBMEN);
               break;
          }
          modidx=atol(margv[0]);
          setbtv(modbb);
          if (qeqbtv(&modidx,0)) {
               gcrbtv(NULL,0);
               delbtv();
               prfmsg(DELETED);
               prfmsg(usrptr->substt=PUSRET);
          }
          else {
               prfmsg(NOTONE);
               prfmsg(DELWHT);
          }
          break;
     case ACTWHT:
          if (margc == 0) {
               prfmsg(usrptr->substt=SUBMEN);
               break;
          }
          if (margc == 1 && sameas(margv[0],"X")) {
               prfmsg(usrptr->substt=SUBMEN);
               break;
          }
          modidx=atol(margv[0]);
          if (modidx < 0 || nmods <= modidx) {
               prfmsg(ACTWHT);
               break;
          }
          prfmsg(usrptr->substt=SUBACT,module[modidx]->descrp);
          break;
     case SUBACT:
          if (margc == 0) {
               prfmsg(usrptr->substt=SUBMEN);
               break;
          }
          if (margc == 1 && sameas(margv[0],"X")) {
               prfmsg(usrptr->substt=SUBMEN);
               break;
          }
          setbtv(modbb);
          modrec.modnum=modidx;
          modrec.substt=atol(margv[0]);
          if (qeqbtv(&modrec,0)) {
               gcrbtv(NULL,0);
               updbtv(&modrec);
          }
          else {
               insbtv(&modrec);
          }
          prfmsg(SUBADD);
          prfmsg(usrptr->substt=PUSRET);
          break;
     case PUSRET:
          prfmsg(usrptr->substt=SUBMEN);
          break;
     case CHOOSE:
          if (margc != 0) {
               if (sameas(margv[0],"X")) {
                    if (hasmkey(MODKEY)) {
                         prfmsg(CLEAR);
                         prfmsg(usrptr->substt=MAINM);
                         break;
                    }
                    prfmsg(CLEAR);
                    outprf(usrnum);
                    clrprf();
                    edtusr=-1;
                    usrptr->flags&=~NOINJO;
                    return(0);
               }
               if (sameas(margv[0],"1")) {
                    setmem(&edtrec,sizeof(struct action),0);
                    if (usaptr->ansifl&ANSION) {
                         shwwrd();
                    }
                    btumil(usrnum,WRDSIZ-1);
                    prfmsg(usrptr->substt=ENTWOR);
                    break;
               }
               if (sameas(margv[0],"2")) {
                    setmem(&edtrec,sizeof(struct action),0);
                    if (usaptr->ansifl&ANSION) {
                         shwwrd();
                    }
                    btumil(usrnum,WRDSIZ-1);
                    prfmsg(ENTWOR);
                    usrptr->substt=EDIWOR;
                    break;
               }
               if (sameas(margv[0],"3")) {
                    setmem(&edtrec,sizeof(struct action),0);
                    if (usaptr->ansifl&ANSION) {
                         shwwrd();
                    }
                    btumil(usrnum,WRDSIZ-1);
                    prfmsg(ENTWOR);
                    usrptr->substt=VIWWOR;
                    break;
               }
               if (sameas(margv[0],"4")) {
                    setmem(&edtrec,sizeof(struct action),0);
                    if (usaptr->ansifl&ANSION) {
                         shwwrd();
                    }
                    btumil(usrnum,WRDSIZ-1);
                    prfmsg(ENTWOR);
                    usrptr->substt=DELWOR;
                    break;
               }
          }
          prfmsg(CHOOSE);
          break;
     case DELWOR:
          if (margc == 0) {
               prfmsg(usrptr->substt=CHOOSE);
               btumil(usrnum,2);
          }
          else {
               setbtv(glawdb);
               if (qeqbtv(margv[0],0)) {
                    gcrbtv(&edtrec,0);
                    shwwrd();
                    prfmsg(usrptr->substt=DELSUR);
               }
               else {
                    prfmsg(usrptr->substt=CHOOSE);
                    btumil(usrnum,2);
               }
          }
          break;
     case DELSUR:
          if (margc != 0 && sameas(margv[0],"Y")) {
               setbtv(glawdb);
               geqbtv(NULL,&edtrec,0);
               delbtv();
               setmem(&edtrec,sizeof(struct action),0);
               shwwrd();
          }
          if (usaptr->ansifl&ANSION) {
               prfmsg(PRNCHS);
               prfmsg(usrptr->substt=CHOOSE);
               btumil(usrnum,2);
          }
          else {
               prfmsg(usrptr->substt=CHOOSE);
               btumil(usrnum,2);
          }
          break;
     case VIWWOR:
          if (margc == 0) {
               prfmsg(usrptr->substt=CHOOSE);
               btumil(usrnum,2);
          }
          else {
               setbtv(glawdb);
               if (qeqbtv(margv[0],0)) {
                    gcrbtv(&edtrec,0);
                    shwwrd();
                    prfmsg(usrptr->substt=CHOOSE);
                    btumil(usrnum,2);
               }
               else {
                    prfmsg(usrptr->substt=CHOOSE);
                    btumil(usrnum,2);
               }
          }
          break;
     case EDIWOR:
          if (margc != 0) {
               setbtv(glawdb);
               if (qeqbtv(margv[0],0)) {
                    gcrbtv(&edtrec,0);
                    shwwrd();
                    prfmsg(usrptr->substt=ENTWOR);
               }
               else {
                    prfmsg(usrptr->substt=CHOOSE);
                    btumil(usrnum,2);
               }
          }
          else {
               prfmsg(usrptr->substt=CHOOSE);
               btumil(usrnum,2);
          }
          break;
     case ENTWOR:
          if (margc != 0) {
               if (sameas(margv[0],"X")) {
                    prfmsg(usrptr->substt=CHOOSE);
                    btumil(usrnum,2);
                    break;
               }
               setmem(edtrec.word,WRDSIZ,0);
               strcpy(edtrec.word,margv[0]);
               strlwr(edtrec.word);
               edtrec.word[0]=toupper(edtrec.word[0]);
               setbtv(glawdb);
               if (qeqbtv(edtrec.word,0)) {
                    setmem(edtrec.word,WRDSIZ,0);
                    prfmsg(PRNWOR,edtrec.word,edtrec.word);
                    prfmsg(ENTWOR);
                    break;
               }
               if (usaptr->ansifl&ANSION) {
                    prfmsg(PRNWOR,edtrec.word,edtrec.word);
               }
          }
          if (strlen(edtrec.word) == 0) {
               prfmsg(ENTWOR);
               break;
          }
          btumil(usrnum,VRBSIZ-1);
          prfmsg(usrptr->substt=ENTATK);
          break;
     case ENTATK:
          if (margc != 0) {
               if (sameas(margv[0],"X")) {
                    prfmsg(usrptr->substt=CHOOSE);
                    btumil(usrnum,2);
                    break;
               }
               rstrin();
               setmem(edtrec.verb,VRBSIZ,0);
               strcpy(edtrec.verb,margv[0]);
               if (usaptr->ansifl&ANSION) {
                    prfmsg(PRNTLK,edtrec.verb,edtrec.verb);
               }
          }
          if (strlen(edtrec.verb) == 0) {
               prfmsg(ENTATK);
               break;
          }
          btumil(usrnum,9);
          prfmsg(usrptr->substt=ENTKEY);
          break;
     case ENTKEY:
          if (margc != 0) {
               if (sameas(margv[0],"X")) {
                    prfmsg(usrptr->substt=CHOOSE);
                    btumil(usrnum,2);
                    break;
               }
               setmem(edtrec.key,KYSIZ,0);
               strcpy(edtrec.key,margv[0]);
               strupr(edtrec.key);
               if (usaptr->ansifl&ANSION) {
                    prfmsg(PRNKEY,edtrec.key,edtrec.key);
               }
          }
          btumil(usrnum,75);
          prfmsg(usrptr->substt=ENTDS1);
          break;
     case ENTDS1:
          if (margc != 0) {
               if (sameas(margv[0],"X")) {
                    prfmsg(usrptr->substt=CHOOSE);
                    btumil(usrnum,2);
                    break;
               }
               rstrin();
               setmem(edtrec.doer,DSCSIZ,0);
               strcpy(edtrec.doer,margv[0]);
               if (usaptr->ansifl&ANSION) {
                    prfmsg(PRNDS1,edtrec.doer,edtrec.doer);
               }
          }
          if (strlen(edtrec.doer) == 0) {
               prfmsg(ENTDS1);
               break;
          }
          prfmsg(usrptr->substt=ENTDS2);
          break;
     case ENTDS2:
          if (margc != 0) {
               if (sameas(margv[0],"X")) {
                    prfmsg(usrptr->substt=CHOOSE);
                    btumil(usrnum,2);
                    break;
               }
               rstrin();
               setmem(edtrec.target,DSCSIZ,0);
               strcpy(edtrec.target,margv[0]);
               if (usaptr->ansifl&ANSION) {
                    prfmsg(PRNDS2,edtrec.target,edtrec.target);
               }
          }
          if (strlen(edtrec.target) == 0) {
               prfmsg(ENTDS2);
               break;
          }
          prfmsg(usrptr->substt=ENTDS3);
          break;
     case ENTDS3:
          if (margc != 0) {
               if (sameas(margv[0],"X")) {
                    prfmsg(usrptr->substt=CHOOSE);
                    btumil(usrnum,2);
                    break;
               }
               rstrin();
               setmem(edtrec.others,DSCSIZ,0);
               strcpy(edtrec.others,margv[0]);
               if (usaptr->ansifl&ANSION) {
                    prfmsg(PRNDS3,edtrec.others,edtrec.others);
               }
          }
          if (strlen(edtrec.others) == 0) {
               prfmsg(ENTDS3);
               break;
          }
          prfmsg(usrptr->substt=ENTDS4);
          break;
     case ENTDS4:
          if (margc != 0) {
               if (sameas(margv[0],"X")) {
                    prfmsg(usrptr->substt=CHOOSE);
                    btumil(usrnum,2);
                    break;
               }
               rstrin();
               setmem(edtrec.alone,DSCSIZ,0);
               strcpy(edtrec.alone,margv[0]);
               if (usaptr->ansifl&ANSION) {
                    prfmsg(PRNDS4,edtrec.alone,edtrec.alone);
               }
          }
          if (strlen(edtrec.alone) == 0) {
               prfmsg(ENTDS4);
               break;
          }
          savwrd();
          prfmsg(usrptr->substt=CHOOSE);
          btumil(usrnum,2);
          break;
     }
     outprf(usrnum);
     clrprf();
     return(1);
}

int
glareg(void)                  /* is this copy activated?                    */
{
     char code[10];
     int digit[8];
     int i;

     setmbk(glamb);
     if (cofdat(today()) < TRYDAY) {
          if (sameas(usaptr->userid,"SYSOP")
           || sameas(usaptr->userid,"COSYSOP")) {
               if (haskey("MASTER")) {
                    return(1);
               }
          }
     }
     for (i=0 ; i < 8 ; i++) {
          digit[i]=bturno[i]-'0';
     }
     code[0]=digit[1]*2+70;
     code[1]=(digit[3]*2+4)/3+'0';
     code[2]=digit[7]+digit[2]+68;
     code[3]='-';
     code[4]=57-digit[0];
     code[5]=digit[2]+80;
     code[6]=(digit[4]*digit[3]+5)/11+'0';
     code[7]=86-digit[1];
     code[8]=(digit[5]+digit[6]+digit[6])/2+67;
     code[9]='\0';
     if (sameto(code,actcod)) {
          return(1);
     }
     return(0);
}

void
iniopt(void)                  /* read the configuration, get user memory    */
{
     setmem(actcod,KYSIZ,0);
     setmem(agekey,KYSIZ,0);
     setmem(lstkey,KYSIZ,0);
     setmem(noakey,KYSIZ,0);
     setmem(nedkey,KYSIZ,0);
     setmem(genkey,KYSIZ,0);
     strcpy(genkey,stgopt(GENRICK));
     agechk=ynopt(GLAADL);
     anyglo=ynopt(ANYGLO);
     minage=numopt(GLAAGE,15,100);
     glachr=chropt(GLACAL);
     alloff=ynopt(ALLFLG);
     reprom=ynopt(REPROM);
     wanact=ynopt(WANACT);
     himstg=stgopt(HIM);
     herstg=stgopt(HER);
     hisstg=stgopt(HIS);
     if (reprom == 0) {
          reprom=-1;
     }
     strcpy(actcod,stgopt(ACTCOD));
     strcpy(agekey,stgopt(AGEKEY));
     strcpy(lstkey,stgopt(LSTKEY));
     strcpy(noakey,stgopt(NOADULT));
     strcpy(nedkey,stgopt(NEDKEY));
     if ((glausr=(struct glausr *)getml((long)nterms*sizeof(struct glausr)))
      == NULL) {
          catastro("INIGLA: NOT ENOUGH MEMORY");
     }
     for (usrnum=0 ; usrnum < nterms ; usrnum++) {
          setmem(&glausr[usrnum],sizeof(struct glausr),0);
     }
}

void
glahlp(void)                  /* list the global commands                   */
{
     if (usaptr->ansifl&ANSION) {
          prfmsg(HELP1,glachr,glachr,glachr,glachr);
          prfmsg(HELP2,glachr,glachr,glachr,glachr,glachr);
     }
     else {
          prfmsg(HELPA,glachr,glachr,glachr,glachr,glachr,glachr,glachr,
                 glachr,glachr);
     }
     outprf(usrnum);
     clrprf();
}

void
rembusr(void)                 /* take actions from a forgotten user again   */
{
     int slot;

     rstrin();
     slot=fndfor(margv[1]);
     if (slot == NOSLOT) {
          prfmsg(HAVNFOR,margv[1]);
     }
     else {
          setmem(glaptr->forgot[slot],UIDSIZ,0);
          prfmsg(REMBER,margv[1]);
     }
     outprf(usrnum);
     clrprf();
}

int
fndfor(char *userid)          /* find someone in the user's forget list     */
{
     int i;

     for (i=0 ; i < MAXFOR ; i++) {
          if (sameas(userid,glaptr->forgot[i])) {
               return(i);
          }
     }
     return(NOSLOT);
}

void
forgusr(void)                 /* refuse actions from someone                */
{
     int slot;

     slot=fndfre();
     if (slot == NOSLOT) {
          prfmsg(LIMIT);
          outprf(usrnum);
          clrprf();
          return;
     }
     rstrin();
     if (isforg(usrnum,margv[1])) {
          prfmsg(ALRFOR,margv[1]);
          outprf(usrnum);
          clrprf();
          return;
     }
     setmem(glaptr->forgot[slot],UIDSIZ,0);
     strcpy(glaptr->forgot[slot],margv[1]);
     makhdl(glaptr->forgot[slot]);
     prfmsg(FORGOT,glaptr->forgot[slot]);
     outprf(usrnum);
     clrprf();
}

int
fndfre(void)                  /* find a free line in the forget list        */
{
     int i;

     for (i=0 ; i < MAXFOR ; i++) {
          if (strlen(glaptr->forgot[i]) == 0) {
               return(i);
          }
     }
     return(NOSLOT);
}

int
isforg(int unum,char *userid) /* has user unum forgotten this userid?       */
{
     int i;

     for (i=0 ; i < MAXFOR ; i++) {
          if (sameas(userid,glausr[unum].forgot[i])) {
               return(1);
          }
     }
     return(0);
}

void EXPORT
glaactlst(char *lstnam)       /* show the list of one key's action words    */
{
     FILE *fp;
     char list[WRDSIZ];
     char line[DSCSIZ];

     setbtv(glawdb);
     setmbk(glamb);
     if (strlen(lstnam) > WRDSIZ-1) {
          prfmsg(NOTKEY);
          outprf(usrnum);
          clrprf();
          return;
     }
     if (sameas(lstnam,"ACTION")) {
          strcpy(list,lstkey);
     }
     else {
          strcpy(list,lstnam);
     }
     if (!qeqbtv(list,1)) {
          prfmsg(NOTKEY);
          outprf(usrnum);
          clrprf();
          return;
     }
     if (!haskey(list)) {
          prfmsg(NOACC);
          outprf(usrnum);
          clrprf();
          return;
     }
     if ((fp=fopen(spr("%.8s.GLA",list),FOPRA)) == NULL) {
          prfmsg(NOTKEY);
          outprf(usrnum);
          clrprf();
          return;
     }
     if (sameas(list,lstkey)) {
          prfmsg(ACTONL);
          prfmsg(LSTCOL1);
     }
     else {
          prfmsg(ACTONL2,strupr(list));
          prfmsg(LSTCOL2);
     }
     while (fgets(line,DSCSIZ,fp) != NULL) {
          prf(line);
          outprf(usrnum);
          clrprf();
     }
     prf("\r\r");
     outprf(usrnum);
     clrprf();
     fclose(fp);
}

void
glasts(void)                  /* status input: continue the word list       */
{
     int ncols,color;

     if (status == CYCLE && usrptr->substt == LISTIN
      && usrptr->state == glanum) {
          if (btuoba(usrnum) < ROOM) {
               btuinj(usrnum,CYCLE);
               return;
          }
          setmbk(glamb);
          glaptr=&glausr[usrnum];
          setbtv(glawdb);
          gabbtv(&actrec,glaptr->recpos,0);
          ncols=0;
          prf("\n");
          prfmsg(LSTCOL1);
          color=1;
          if (qnxbtv()) {
               do {
                    gcrbtv(&actrec,0);
                    if (haskey(actrec.key)) {
                         if (sameas(actrec.key,lstkey)) {
                              if (color != 1) {
                                   color=1;
                                   prfmsg(LSTCOL1);
                              }
                              prf("%-10s  ",actrec.word);
                         }
                         else {
                              if (color != 2) {
                                   color=2;
                                   prfmsg(LSTCOL2);
                              }
                              prf("%-10s  ",actrec.word);
                         }
                         ncols++;
                    }
                    if (ncols == COLUMNS) {
                         btuinj(usrnum,CYCLE);
                         glaptr->recpos=absbtv();
                         outprf(usrnum);
                         return;
                    }
               } while (qnxbtv());
          }
          usrptr->substt=glaptr->substt;
          usrptr->state=glaptr->state;
          usrptr->flags&=~NOINJO;
          prf("\r\r");
          onsys(usaptr->userid);
          glainj();
          clrprf();
          return;
     }
     dfsthn();
}

void
genact(void)                  /* generic action: user's own words           */
{
     int i;
     int target;

     setbtv(glawdb);
     i=fndusr();
     if (i == NOTHERE || margc == txtarg) {
          prfmsg(USRNOT);
          outprf(usrnum);
          clrprf();
          return;
     }
     if (i == TOOMANY) {
          prfmsg(MOREID);
          outprf(usrnum);
          clrprf();
          return;
     }
     if (!onsys(uacoff(i)->userid)) {
          prfmsg(USRNOT);
          outprf(usrnum);
          clrprf();
          return;
     }
     othuap=uacoff(i);
     if (!othkey(genkey)) {
          prfmsg(SOROKEYO);
          outprf(usrnum);
          return;
     }
     if (isforg(i,usaptr->userid)) {
          prfmsg(USRFOR);
          outprf(usrnum);
          clrprf();
          return;
     }
     if (!glausr[i].actons) {
          prfmsg(USROFF);
          outprf(usrnum);
          clrprf();
          return;
     }
     rstrin();
     prfmsg(GENACT,usaptr->userid,margv[txtarg]);
     onsys(othuap->userid);
     target=othusn;
     if (glainj() == 1) {
          setbtv(modbb);
          if (qeqbtv(&usrptr->state,0)) {
               gcrbtv(&modrec,0);
               if (usrptr->substt != modrec.substt) {
                    for (i=0 ; nterms > i ; i++) {
                         if (USR_AT(i).USR_CLS != VACANT
                          && USR_AT(i).USR_CLS != ONLINE
                          && (USR_AT(i).flags&INVISB) == 0
                          && usrnum != i && i != target
                          && glausr[i].actons
                          && !isforg(i,usaptr->userid)) {
                              othuap=uacoff(i);
                              if (onsys(othuap->userid)
                               && othkey(genkey)
                               && othusp->state == usrptr->state
                               && othusp->substt == usrptr->substt) {
                                   outprf(othusn);
                              }
                         }
                    }
               }
          }
          clrprf();
          prfmsg(GENSNT);
          outprf(usrnum);
          clrprf();
     }
     else {
          clrprf();
          prfmsg(USRBSY);
          outprf(usrnum);
          clrprf();
     }
}

int
fndusr(void)                  /* find who margv[1] and on stand for         */
{
     int count;
     int match;
     int result;
     int i,j;
     char name[UIDSIZ];

     setmem(name,UIDSIZ,0);
     result=NOTHERE;
     for (i=1 ; margc > i ; i++) {
          if (strlen(name)+strlen(margv[i]) > UIDSIZ-1) {
               break;
          }
          if (i != 1) {
               strcat(name," ");
          }
          strcat(name,margv[i]);
          txtarg=i+1;
          count=0;
          match=NOTHERE;
          for (j=0 ; nterms > j ; j++) {
               if (USR_AT(j).USR_CLS == ACTUSR && onsys(uacoff(j)->userid)
                && sameto(name,othuap->userid)
                && (othusp->flags&INVISB) == 0) {
                    count++;
                    match=j;
                    if (sameas(name,othuap->userid)) {
                         return(match);
                    }
               }
          }
          if (count == 1) {
               result=match;
          }
          else if (count > 1) {
               result=TOOMANY;
          }
          if (nterms > result && count == 1) {
               break;
          }
     }
     return(result);
}

void
glahup(void)                  /* user hangs up: save the settings           */
{
     setbtv(usrbb);
     if (sameas(glausr[usrnum].userid,usaptr->userid)
      && qeqbtv(usaptr->userid,0)) {
          gcrbtv(NULL,0);
          updbtv(&glausr[usrnum]);
     }
     if (usrnum == edtusr) {
          edtusr=-1;
     }
}

void
edtmnu(void)                  /* show the editor's screen                   */
{
     if (usaptr->ansifl&ANSION) {
          prfmsg(ENTACT);
          outprf(usrnum);
          clrprf();
          prfmsg(ENTACT2);
          outprf(usrnum);
          clrprf();
     }
     btumil(usrnum,2);
     prfmsg(usrptr->substt=CHOOSE);
}

void
shwwrd(void)                  /* show the action being edited               */
{
     prfmsg(PRNWOR,edtrec.word,edtrec.word);
     prfmsg(PRNTLK,edtrec.verb,edtrec.verb);
     prfmsg(PRNKEY,edtrec.key,edtrec.key);
     outprf(usrnum);
     clrprf();
     prfmsg(PRNDS1,edtrec.doer,edtrec.doer);
     prfmsg(PRNDS2,edtrec.target,edtrec.target);
     prfmsg(PRNDS3,edtrec.others,edtrec.others);
     prfmsg(PRNDS4,edtrec.alone,edtrec.alone);
}

void
savwrd(void)                  /* write the action being edited              */
{
     setbtv(glawdb);
     if (qeqbtv(&edtrec,0)) {
          gcrbtv(NULL,0);
          updbtv(&edtrec);
     }
     else {
          insbtv(&edtrec);
     }
}

void
doact(void)                   /* do the action whose word was typed         */
{
     char word[WRDSIZ];
     int i,who;

     setbtv(glawdb);
     if (strlen(margv[0]) > WRDSIZ) {
          return;
     }
     if (!glaptr->actons) {
          prfmsg(ACTROFF);
          outprf(usrnum);
          clrprf();
          return;
     }
     setmem(word,WRDSIZ,0);
     strcpy(word,margv[0]+1);
     if (!qeqbtv(word,0)) {
          if (!anyglo) {
               prfmsg(NOTWOR);
               outprf(usrnum);
               clrprf();
          }
          return;
     }
     gcrbtv(&actrec,0);
     acted=1;
     if (!haskey(actrec.key)) {
          prfmsg(SORKEYO);
          outprf(usrnum);
          clrprf();
          return;
     }
     if (margc == 1) {
          setbtv(modbb);
          if (qeqbtv(&usrptr->state,0)) {
               gcrbtv(&modrec,0);
               if (usrptr->substt != modrec.substt) {
                    prfmsg(NOTPLC);
                    outprf(usrnum);
                    clrprf();
                    return;
               }
          }
          else {
               prfmsg(NOTPLC);
               outprf(usrnum);
               clrprf();
               return;
          }
          for (i=0 ; nterms > i ; i++) {
               if (USR_AT(i).USR_CLS != VACANT && USR_AT(i).USR_CLS != ONLINE
                && (USR_AT(i).flags&INVISB) == 0 && usrnum != i
                && glausr[i].actons && !isforg(i,usaptr->userid)) {
                    othuap=uacoff(i);
                    if (onsys(othuap->userid) && othkey(actrec.key)
                     && othusp->state == usrptr->state
                     && othusp->substt == usrptr->substt) {
                         fmtact(actrec.alone);
                         prfmsg(PRNTAC,outact);
                         glainj();
                         clrprf();
                    }
               }
          }
          onsys(usaptr->userid);
          fmtact(actrec.doer);
          prfmsg(YOUSEN,outact);
          outprf(usrnum);
          clrprf();
          return;
     }
     if (sameas(margv[1],"ALL")) {
          for (i=0 ; nterms > i ; i++) {
               if (USR_AT(i).USR_CLS != VACANT && USR_AT(i).USR_CLS != ONLINE
                && (USR_AT(i).flags&INVISB) == 0 && usrnum != i
                && glausr[i].alls && glausr[i].actons
                && !isforg(i,usaptr->userid)) {
                    othuap=uacoff(i);
                    if (onsys(othuap->userid) && othkey(actrec.key)) {
                         fmtact(actrec.target);
                         prfmsg(PRNTAC,outact);
                         glainj();
                         clrprf();
                    }
               }
          }
          onsys(usaptr->userid);
          fmtact(actrec.doer);
          prfmsg(YOUSEN,outact);
          outprf(usrnum);
          clrprf();
          return;
     }
     who=fndusr();
     if (who == NOTHERE) {
          setbtv(modbb);
          if (qeqbtv(&usrptr->state,0)) {
               gcrbtv(&modrec,0);
               if (usrptr->substt == modrec.substt) {
                    talkto();
                    return;
               }
          }
          prfmsg(USRNOT);
          outprf(usrnum);
          clrprf();
          return;
     }
     if (who == TOOMANY) {
          prfmsg(MOREID);
          outprf(usrnum);
          clrprf();
          return;
     }
     othuap=uacoff(who);
     if (!onsys(othuap->userid)) {
          prfmsg(USRLOG);
          outprf(usrnum);
          clrprf();
          return;
     }
     if (isforg(who,usaptr->userid)) {
          prfmsg(USRFOR);
          outprf(usrnum);
          clrprf();
          return;
     }
     if (!glausr[who].actons) {
          prfmsg(USROFF);
          outprf(usrnum);
          clrprf();
          return;
     }
     if (!othkey(actrec.key)) {
          prfmsg(SOROKEY);
          outprf(usrnum);
          clrprf();
          return;
     }
     fmtact(actrec.target);
     if (margc > 2 && sameas(margv[margc-1],"SECRETLY")) {
          strcat(outact,"...SECRETLY");
     }
     prfmsg(PRNTAC,outact);
     onsys(othuap->userid);
     if (glainj() == 1) {
          clrprf();
          fmtact(actrec.doer);
          if (margc > 2 && sameas(margv[margc-1],"SECRETLY")) {
               strcat(outact,"...SECRETLY");
          }
          prfmsg(YOUSEN,outact);
          outprf(usrnum);
          clrprf();
     }
     else {
          clrprf();
          prfmsg(USRBSY);
          outprf(usrnum);
          clrprf();
          return;
     }
     if (margc > 2 && sameas(margv[margc-1],"SECRETLY")) {
          return;
     }
     setbtv(modbb);
     if (qeqbtv(&usrptr->state,0)) {
          gcrbtv(&modrec,0);
          if (usrptr->substt == modrec.substt) {
               fmtact(actrec.others);
               prfmsg(PRNTAC,outact);
               for (i=0 ; nterms > i ; i++) {
                    if (USR_AT(i).USR_CLS != VACANT && USR_AT(i).USR_CLS != ONLINE
                     && (USR_AT(i).flags&INVISB) == 0 && usrnum != i
                     && i != who && glausr[i].actons
                     && !isforg(i,usaptr->userid)) {
                         othuap=uacoff(i);
                         if (onsys(othuap->userid) && othkey(actrec.key)
                          && othusp->state == usrptr->state
                          && othusp->substt == usrptr->substt) {
                              glainj();
                         }
                    }
               }
          }
     }
}

void
fmtact(char *text)            /* fill in an action's names and colors       */
{
     int i;

     setmem(outact,sizeof(outact),0);
     for (i=0 ; strlen(text) > i ; i++) {
          if (text[i] != '%' && text[i] != '/') {
               outact[strlen(outact)]=text[i];
          }
          else {
               if (text[i] == '%') {
                    i++;
                    if (text[i] == '1') {
                         strcat(outact,usaptr->userid);
                    }
                    if (text[i] == '2') {
                         strcat(outact,othuap->userid);
                    }
                    if (text[i] == '3') {
                         if (usaptr->sex == 'M') {
                              strcat(outact,hisstg);
                         }
                         else {
                              strcat(outact,herstg);
                         }
                    }
                    if (text[i] == '4') {
                         if (usaptr->sex == 'M') {
                              strcat(outact,himstg);
                         }
                         else {
                              strcat(outact,herstg);
                         }
                    }
                    if (text[i] == '5') {
                         if (othuap->sex == 'M') {
                              strcat(outact,hisstg);
                         }
                         else {
                              strcat(outact,herstg);
                         }
                    }
                    if (text[i] == '6') {
                         if (othuap->sex == 'M') {
                              strcat(outact,himstg);
                         }
                         else {
                              strcat(outact,herstg);
                         }
                    }
               }
               else {
                    i++;
                    if (text[i] == '1') {
                         strcat(outact,"\33[31m");
                    }
                    if (text[i] == '2') {
                         strcat(outact,"\33[32m");
                    }
                    if (text[i] == '3') {
                         strcat(outact,"\33[36m");
                    }
                    if (text[i] == '4') {
                         strcat(outact,"\33[33m");
                    }
                    if (text[i] == '5') {
                         strcat(outact,"\33[35m");
                    }
                    if (text[i] == '6') {
                         strcat(outact,"\33[37m");
                    }
                    if (toupper(text[i]) == 'B') {
                         strcat(outact,"\33[5m");
                    }
                    if (toupper(text[i]) == 'O') {
                         strcat(outact,"\33[0;1m");
                    }
               }
          }
     }
}

void
lstmod(void)                  /* list all modules on the system             */
{
     int i;

     prfmsg(MODLIS);
     for (i=0 ; nmods > i ; i++) {
          prfmsg(MODULE,i,module[i]->descrp);
          outprf(usrnum);
          clrprf();
     }
}

void
lstsub(void)                  /* list the modules with a substate turned on */
{
     setbtv(modbb);
     prfmsg(SUBLIS);
     if (qlobtv(0)) {
          do {
               gcrbtv(&modrec,0);
               if (nmods <= modrec.modnum) {
                    delbtv();
               }
               else {
                    prfmsg(LISMOD,modrec.modnum,
                           module[modrec.modnum]->descrp,modrec.substt);
               }
          } while (qnxbtv());
     }
}

void
talkto(void)                  /* use the talk verb with the words typed     */
{
     int i;

     rstrin();
     prfmsg(ACTONE,usaptr->userid,actrec.verb,margv[1]);
     for (i=0 ; nterms > i ; i++) {
          if (USR_AT(i).USR_CLS != VACANT && USR_AT(i).USR_CLS != ONLINE
           && (USR_AT(i).flags&INVISB) == 0 && usrnum != i
           && glausr[i].actons && !isforg(i,usaptr->userid)) {
               othuap=uacoff(i);
               if (onsys(othuap->userid) && othkey(actrec.key)
                && USR_AT(i).state == usrptr->state
                && USR_AT(i).substt == usrptr->substt) {
                    glainj();
               }
          }
     }
     onsys(usaptr->userid);
     fmtact(actrec.doer);
     prfmsg(YOUSEN,outact);
     outprf(usrnum);
     clrprf();
}

void
bldlst(void)                  /* make the list files, one for every key     */
{
     FILE *wfp;
     FILE *lfp;
     char curkey[WRDSIZ];
     long recpos;
     char filnam[KYSIZ];
     int ncols;

     setbtv(glawdb);
     setmem(curkey,WRDSIZ,0);
     if (qlobtv(0)) {
          do {
               gcrbtv(&actrec,0);
               if (strlen(actrec.key) == 0 || !okname(actrec.key)) {
                    strcpy(actrec.key,lstkey);
                    updbtv(&actrec);
               }
          } while (qnxbtv());
     }
     recpos=0L;
     unlink("TTIGLA.LST");
     lfp=fopen("TTIGLA.LST",FOPAA);
     if (qlobtv(1)) {
          do {
               gcrbtv(&actrec,1);
               recpos=absbtv();
               setmem(curkey,WRDSIZ,0);
               strcpy(curkey,actrec.key);
               setmem(filnam,KYSIZ,0);
               sprintf(filnam,"%.8s.GLA",actrec.key);
               if (sameas(actrec.key,lstkey)) {
                    fprintf(lfp,"%cACTION LIST\n",glachr);
               }
               else {
                    fprintf(lfp,"%c%s LIST\n",glachr,strupr(actrec.key));
               }
               unlink(filnam);
               wfp=fopen(filnam,FOPAA);
               ncols=0;
               if (qlobtv(0)) {
                    do {
                         gcrbtv(&actrec,0);
                         if (sameas(curkey,actrec.key)) {
                              ncols++;
                              fprintf(wfp,"%-10s",actrec.word);
                              if (ncols == FILCOLS) {
                                   fprintf(wfp,"\n");
                                   ncols=0;
                              }
                         }
                    } while (qnxbtv());
               }
               fclose(wfp);
               gabbtv(&actrec,recpos,1);
          } while (qgtbtv(actrec.key,1));
     }
     fclose(lfp);
}

void
shwlst(void)                  /* show the names of all lists                */
{
     FILE *fp;
     char line[DSCSIZ];

     fp=fopen("TTIGLA.LST",FOPRA);
     prfmsg(POSACT);
     while (fgets(line,DSCSIZ,fp) != NULL) {
          prf(line);
          outprf(usrnum);
          clrprf();
     }
     fclose(fp);
}

int
okname(char *name)            /* only letters and digits, for a file name?  */
{
     char *cp;

     for (cp=name ; *cp != '\0' ; cp++) {
          if (*cp < '0') {
               return(0);
          }
          if (*cp > '9' && *cp < 'A') {
               return(0);
          }
          if (*cp > 'Z' && *cp < 'a') {
               return(0);
          }
          if (*cp > 'z') {
               return(0);
          }
     }
     return(1);
}

int
glainj(void)                  /* put the text on user othusn's screen       */
{
     if (reprom == 1) {
          return(injoth());
     }
     if ((othusp->flags&NOINJO) != 0) {
          return(0);
     }
     if (module[USR_AT(othusn).state]->injrou != NULL) {
          return((*module[USR_AT(othusn).state]->injrou)());
     }
     outprf(othusn);
     return(1);
}
