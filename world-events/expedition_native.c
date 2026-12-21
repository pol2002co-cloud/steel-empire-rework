/* Separate native rosters; only bounded, pointer-free metadata enters the footer. */
typedef struct {const char *name,*text;u32 days,cost,gold,xp,job;} EXMission;
typedef struct {const char *name;u32 machine,gold,iron,oil,days,factory;} EXRecipe;
typedef struct {const char *condition,*unit,*stats;u32 required;} EXLegend;
typedef struct {const char *name;u32 town;} EXRuin;
typedef struct {const char *name,*summary;u32 profile,level,infantry,machines;} EXGuardian;
typedef struct {u32 home,profile;const char *name,*roster;} EXRaid;
#include "expedition_catalog_generated.h"
#include "ruin_guardians_generated.h"
#include "expedition_storage.h"
#define EXP_KEY "SteelEmpireRework.Expeditions.0130"
#define EXP_MAGIC 0x45585331u
typedef struct {u32 status,mission,ruin,depart,due,chance,bonus,outcome,seed,paid,extra_gold,retry;} EXRun;
typedef struct {u32 visited,used,seen,home,legion,story,successes;} EXVisit;
/* Quantities belong to an actual army. Unit costs are quoted in hundreds. */
typedef struct {u16 cost;unsigned char units,source;} CargoLot;
#define GOODS 24
#define TRADE_BASE 8
typedef struct {u32 chief;CargoLot lot[GOODS];} CargoHold;
typedef struct {u32 magic,version,rng,blueprints,artifacts,completed;EXRun runs[4];EXVisit ruins[4];u32 recipe,due,order_retry;
    u32 raid_kind,raid_town,raid_level,raid_news,raid_month,raid_after,pressure[6],raid_origin,raid_fighting,officer_letters;
    u32 boss_wins,boss_until[4],boss_deadline,emperor_year;
    u32 recruit_until[8],contracts,defeated,roaming_battle;
    u32 alloy,engine,core,credit,notice;
    u32 study[12],subject,finish,guard[6],governor[6],guard_month,ancient;
    u32 reserve_kind,reserve_city,reserve_level,reserve_deadline;
    u32 route[8],arrival[8],income[8],militia[63];
    u32 alert_city,alert_end,defense_battle,rare;
    u32 east_wins,east_stage,east_due,east_tech;
 u32 origin[8],show[2],crown,peace,war,bulletin,wave,field,loot[4];
 /* Appended in 0.23. No pointers. Each itinerary holds up to four stops. */
 u32 trips[8][4];
 unsigned char tactics[64];
 u32 prefs,nextsave,backup,school,students,graduate,factory,repeat,invader,frontday,fallen,prison,lastvisit,lastday,formation,alerts;
 /* 0.24. Zeroed on migration. 31 nibbles per town, three pending
    orders per queue, one candidate per faction. No runtime pointers. */
 unsigned char guards[64][16],pending[2][3][2],captive[6][2];
 u32 road_seen[8];
 unsigned char stockade[6][80][2];
 u32 retired[9],former;
 unsigned char part_queue[10][4];
 CargoHold holds[9];
 signed char demand[11][GOODS];
 u32 market_week;
 unsigned char siege[16];
 /* 0.36. Each faction retains an independent raid deadline, route and stage. */
 struct Band {u32 due,city,stage;} bands[6];
 u32 band_fight,band_news;
 /* The pre-0.38 rows are expanded when the old appendix is read. */
 struct TradeMonth {u32 month;u32 units[GOODS],income[GOODS],basis[GOODS];} ledger[2];
 struct DefenseEntry {u32 day,loss;unsigned char foe,kind,levels,flags;} defense[72][2];
 /* IDs end at 277. The former zero padding is 11 two-bit regional guild
    grades and ten bits of merchant fame. Old saves start uninvested. */
 u32 favorites[9],guilds;
 struct Convoy {u32 chief,origin,target,due,kind;} convoy[9];
 u32 convoy_battle;
 /* Port and destination are town IDs. All timers use the native world hour. */
 struct Vessel {u32 type,port,dest,start,due,state,hp,mod,event,log;CargoLot lot[GOODS];} fleet[3];
} EXSave;
typedef char CheckSize[(sizeof(EXSave)==7664)?1:-1];

static void route_plan(u32 parent,EXSave *s,int i);
static void guard_plan(u32 parent,EXSave *s,u32 city);
static void strategic_win(EXSave *s);
static void loss_city(EXSave *s);
static void district_auto_defense(EXSave *,u32);
static void district_defeat(EXSave *,u32);
static u32 route_pick(EXSave *s,int i);

static void records_tick(u32 parent);
typedef struct {u32 town,resident,acting,owner;} LordSeat;
typedef struct {EXSave save;u32 world,warning,contact_army,contact_x,contact_y,axeros_battle,repair_day,raid_battle,enemy_home,enemy_level,order_board,order,reserve_board,reserve_slot[4],reserve_unit[4],candidate,pin_target,pin_board,compare_shop,compare_kind,compare_price;char compare_row[120];LordSeat seats[72];u32 prison_foe,prison_count,prison_level,prison_full,prison_news,prison[81];u32 regent[6][0x4e4/4];u32 siege_front,siege_report,siege_foe,siege_native;u32 legacy_runtime[512];u32 roster;} EXRuntime;
static int remnant_status(EXSave *,int,char *);
static void remnant_menu(u32,EXRuntime *);
static int band_live(EXSave *,int);
static void remnant_end(EXRuntime *,u32);
static int remnant_present(u32,EXRuntime *);
EXPORT int SC we_remnant_position(EXSave *,int,int *,int *);
static void remnant_contact(u32,EXRuntime *,int);
static void nation_menu(u32,EXSave *);
static int nation_battle(const EXSave *);
static void nation_end(EXSave *,u32);
static void siege_end(EXRuntime *,u32);
static void nation_sync(EXRuntime *);
static void nation_reset(EXRuntime *);
static u32 ruler_model(u32);
static const unsigned char faction_chiefs[]={113,21,93,100,38,82};
static void identify_foe(EXRuntime *,u32,u32,int);
static void commit_prisoner(EXRuntime *,u32,int);
static int hero_count(EXSave *);
static int valid_prison(const EXSave *);
static int missing_chief(EXSave *,u32);
static int out_of_service(EXSave *,u32);
static void withdraw_guest(u32);
static void prison_menu(u32,EXRuntime *);
EXPORT u32 SC we_native_lord(u32,u32);
static EXRuntime *exp_get(int create){NoticeApi api;EXRuntime *r;u32 h=MAIN_HWND;if(!h||!world()||!notice_api(&api))return 0;r=(EXRuntime *)api.get(h,PTR(EXP_KEY));if(!r&&create){r=(EXRuntime *)((Allocate)0x450452)(sizeof(*r));if(!r)return 0;memset(r,0,sizeof(*r));if(!api.set(h,PTR(EXP_KEY),PTR(r))){((Release)0x4500e6)(PTR(r));return 0;}}if(r&&(r->world!=world()||r->save.magic!=EXP_MAGIC)){memset(r,0,sizeof(*r));r->world=world();r->save.magic=EXP_MAGIC;r->save.version=1;r->save.rng=0x51e7a931u^now();}return r;}
static u32 exp_random(EXSave *s){u32 n=s->rng;if(!n)n=0x51e7a931u;n^=n<<13;n^=n>>17;n^=n<<5;s->rng=n;return n;}
static u32 exp_year(void){return now()/360+1;}
#define EX_SEEN_YEAR 0xfffffu
#define EX_GUARD_SHIFT 16
static u32 exp_guard_state(const EXVisit *v){return (v->home>>EX_GUARD_SHIFT)&7;}
static void exp_guard_set(EXVisit *v,u32 state){v->home=(v->home&65535u)|(state<<EX_GUARD_SHIFT);}
static u32 exp_ruin_tier(EXSave *s,EXVisit *v){u32 encoded=v->seen>>20,roll,tier;if(encoded)return encoded-1;tier=0;if(v->used<v->visited){roll=exp_random(s)%10000;tier=roll<7000?0:roll<9000?1:roll<9850?2:roll<9990?3:4;}v->seen=(v->seen&EX_SEEN_YEAR)|((tier+1)<<20);return tier;}
typedef struct {u32 gold,iron,oil,artifact;const char *name,*story;} EXAnnualBonus;
static EXAnnualBonus exp_ruin_bonus(EXSave *s,u32 tier){EXAnnualBonus b;memset(&b,0,sizeof(b));b.name="고요한 유적";b.story="선택한 기본 혜택을 받았습니다.";if(tier==1){b.gold=30000;b.iron=30;b.oil=20;b.name="숨은 저장고";b.story="갈라진 벽 뒤에서 오래된 보급 저장고를 발견했습니다.";}else if(tier==2){b.gold=100000;b.iron=70;b.oil=40;b.name="잊힌 보물";b.story="잠들어 있던 보물 상자와 귀중한 자원 더미를 발견했습니다.";}else if(tier==3){b.name="별빛 제단";if(!(s->artifacts&4)){b.artifact=4;b.story="별의 나침반을 얻었습니다. 모든 파견의 성공률이 5%포인트 높아집니다. 성공률 상한은 95%입니다.";}else if(!(s->artifacts&8)){b.artifact=8;b.story="시간의 결정을 얻었습니다. 앞으로 출발하는 파견의 기간이 20% 짧아집니다. 이미 출발한 임무의 일정은 유지됩니다.";}else if(!(s->artifacts&16)){b.artifact=16;b.story="현자의 서를 얻었습니다. 파견 귀환 시 받는 경험치가 25% 늘어납니다.";}else{b.gold=150000;b.story="이미 모든 별빛 유물을 보유하고 있어 제단이 금 150,000을 선물했습니다.";}}else if(tier==4){b.gold=1000000;b.iron=200;b.oil=100;b.name="왕실의 보물고";b.story="아주 드물게 열리는 고대 왕실의 보물고를 발견했습니다. 막대한 재물과 전략 물자를 회수했습니다.";}return b;}
#define EX_AXEROS_NOTICED (1u<<7)
enum { CV_DOCKED, CV_BANDITS, CV_PIRATES, CV_MERCS, CV_CLEAR, CV_WON, CV_LOST };
static int caravan_valid(const EXSave *);
static int fleet_valid(const EXSave *);
static void fleet_tick(EXSave *);
static int fleet_notice(EXSave *,u32);
static int caravan_risk(const EXSave *s,int origin,int target,int units);
static const char *caravan_road(int origin,int target);
static int caravan_loaded(const EXSave *,u32);
static void caravan_end(EXSave *,u32);
static void caravan_tick(EXSave *);
static int caravan_pending(const EXSave *);
static int caravan_present(u32,EXRuntime *);
static int guild_need(int level);
static int guild_fame(const EXSave *s);
static int exp_valid(const EXSave *s){
 if(!caravan_valid(s)||!fleet_valid(s))return 0;
 if((s->favorites[0]&0x7fffu)||(s->favorites[8]&0xffc00000u))return 0;
 /* Fame never decreases. Reject ranks that could not have been purchased. */
 for(int i=0;i<11;i++){
    int level=(s->guilds>>(2*i))&3;
    if(level&&guild_fame(s)<guild_need(level-1))return 0;
 }
 for(u32 i=0;i<2;i++){
    const struct TradeMonth *m=&s->ledger[i];
    if(m->month&&(m->month>5965233u||((m->month-1)&1)!=i))return 0;
    u32 sold=0,income=0,basis=0;
    for(int g=0;g<GOODS;g++){
       u32 qty=m->units[g],paid=m->income[g],cost=m->basis[g];
       if(qty?(!m->month||!paid):(paid||cost))return 0;
       if(qty>~sold||paid>~income||cost>~basis)return 0;
       sold+=qty;income+=paid;basis+=cost;
    }
 }
 for(int id=0;id<72;id++)for(int j=0;j<2;j++){
    const struct DefenseEntry *d=&s->defense[id][j];
    if(d->foe>6||d->kind>5||d->levels>159||d->flags>15||d->loss>20000)return 0;
 }
 if(!valid_prison(s)||s->band_fight>6||(s->band_news>>24))return 0;
 for(int i=0;i<6;i++){
   const struct Band *b=s->bands+i;
   if(b->stage>4 || b->city>62 || (b->stage&&b->stage<4&&b->city<2))return 0;
 }
 for(int i=0;i<16;i++)if(s->siege[i]>3)return 0;
 for(int i=0;i<11;i++)for(int j=0;j<GOODS;j++){
    if(s->demand[i][j]<-5||s->demand[i][j]>5)return 0;
    if(i<9){
        const CargoHold *h=s->holds+i;
        const CargoLot *l=h->lot+j;
        if(l->units>60||l->source>62||l->cost>900*l->units)return 0;
        if(l->units?(!h->chief||!l->cost||!l->source):(l->source||l->cost))return 0;
    }
 }
 for(int j=0;j<10;j++){
   const unsigned char *q=s->part_queue[j];
   if(q[0]>4||q[2]>10||q[3]>7||(!q[0]!=!q[1])||(!q[0]!=!q[2])||(q[0]&&j&&!s->part_queue[j-1][0]))return 0;
 }
 if(s->former&&(s->former<2||s->former>11||s->fallen<2||!s->invader))return 0;
 for(int i=0;i<6;i++){
   int gap=!s->captive[i][0];
   for(int k=0;k<80;k++){
     int id=s->stockade[i][k][0],lv=s->stockade[i][k][1];
     if(id>13||lv>99||(!id!=!lv)||(id&&gap))return 0;
     if(!id)gap=1;
   }
 }
 if(s->formation>1||(s->recipe&&s->recipe>EX_RECIPE_COUNT)||(!s->school!=!s->students)||(!s->factory!=!s->repeat)||(s->factory>EX_STANDARD_RECIPES&&s->factory<=EX_RECIPE_LEGEND_END)||s->school>13||s->students>99||s->factory>EX_RECIPE_COUNT||s->repeat>99||s->invader>6||s->fallen>62||s->prison>255||s->backup>=5)return 0;
 for(int k=0;k<8;k++)for(int j=0;j<4;j++)if(s->trips[k][j]>62)return 0;
 for(int j=0;j<64;j++){
   if(s->tactics[j]>4)return 0;
   for(int n=0;n<16;n++)if(s->guards[j][n]&0x88)return 0;
 }
 for(int q=0;q<2;q++)for(int j=0;j<3;j++){
    int id=s->pending[q][j][0],num=s->pending[q][j][1];
    if(!id!=!num||num>10||id>(q?EX_RECIPE_COUNT:13))return 0;
    if(id && !(j?s->pending[q][j-1][0]:(q?s->factory:s->school)))return 0;
    if(q&&id>EX_STANDARD_RECIPES&&id<=EX_RECIPE_LEGEND_END)return 0;
 }
 for(int j=0;j<6;j++)if(s->captive[j][0]>13||s->captive[j][1]>99||!s->captive[j][0]!=!s->captive[j][1])return 0;
 int i,active=0;for(i=0;i<12;i++)if(s->study[i]>10)return 0;for(i=0;i<6;i++)if(s->guard[i]>3||s->governor[i]>276)return 0;if((s->wave&&(s->raid_kind<3||s->raid_kind>6))||s->crown>2||s->peace>63||s->war>6||s->wave>1||s->field>1||s->bulletin>5||s->show[0]>62||s->show[1]>62)return 0;
 for(i=0;i<8;i++)if((s->origin[i]&255)>62||(s->origin[i]>>8)>62||(s->origin[i]>>8)==1)return 0;
 if(s->east_stage>5||s->east_tech>63||s->alert_city>62||s->defense_battle>1)return 0;for(i=0;i<8;i++)if(s->route[i]>62)return 0;for(i=0;i<63;i++)if(s->militia[i]>3)return 0;if(s->reserve_kind&&(s->reserve_kind<3||s->reserve_kind>6||!s->reserve_city||s->reserve_city>100||!s->reserve_level||s->reserve_level>99))return 0;if(s->notice>25||s->raid_origin>100||s->raid_fighting>1||s->raid_kind>6||s->roaming_battle>8||s->subject>12||s->raid_town>100||s->raid_level>99||s->raid_news>1||(s->raid_kind&&(!s->raid_town||!s->raid_level)))return 0;if(s->magic!=EXP_MAGIC||s->version!=1||(s->blueprints&127u)>=(1u<<EX_RECIPE_LEGEND_END)||((s->artifacts>>18)&7u)>7||(((s->artifacts>>5)&511u)&&(((s->artifacts>>5)&127u)<2||((s->artifacts>>5)&127u)>100))||s->recipe>EX_RECIPE_COUNT)return 0;for(i=0;i<4;i++){const EXRun *r=&s->runs[i];if(s->ruins[i].home>0x7ffffu||(s->ruins[i].home&65535u)>100)return 0;if(exp_guard_state(&s->ruins[i])>=5&&++active>1)return 0;if(r->status>4||r->mission>=7||r->ruin>=4||r->chance>95||r->bonus>50||r->outcome>3||r->paid>7||r->extra_gold>50000)return 0;if(r->status&&(r->due-r->depart>120||r->depart>0x0aaaaaaau||(r->status!=4&&!r->outcome)))return 0;if(s->ruins[i].story>2||s->ruins[i].successes>3||s->ruins[i].visited>497103u||s->ruins[i].used>497103u||(s->ruins[i].seen&EX_SEEN_YEAR)>497103u||(s->ruins[i].seen>>20)>5)return 0;}return 1;}
static int exp_credit(u32 gold,u32 iron,u32 oil){u32 amounts[3];int i;amounts[0]=gold;amounts[1]=iron;amounts[2]=oil;for(i=0;i<3;i++)if(V(resource(i))>2000000000u||amounts[i]>2000000000u-V(resource(i)))return 0;for(i=0;i<3;i++)V(resource(i))+=amounts[i];return 1;}
static int exp_free(u32 t,u32 p){return p&&p!=V(t+0xa0)&&V(p)!=14&&alive(p)&&!V(p+0x10)&&!V(p+0x14)&&V(p+0x38)>=1&&V(p+0x38)<=14&&V(p+0x48)>=1&&V(p+0x48)<=99;}
static int exp_contains(u32 *list,int n,u32 p){int i;for(i=0;i<n;i++)if(list[i]==p)return 1;return 0;}
static u32 exp_days(EXSave *s,const EXMission *m){return (s->artifacts&8)?(m->days*4+4)/5:m->days;}
static u32 exp_base(EXSave *s,const EXMission *m,u32 chief){u32 skill=V(chief+0x70);if(skill>200)skill=200;return 45+V(chief+0x48)/5+skill/10+((m>=&EX_MISSIONS[4]&&(s->artifacts&1))?5:0)+((s->artifacts&4)?5:0);}
static u32 exp_bonus(EXSave *s,u32 chief){u32 skill=V(chief+0x70),bonus;if(skill>200)skill=200;bonus=V(chief+0x48)/5+skill/4+((s->artifacts&2)?10:0);return bonus>50?50:bonus;}
static u32 exp_rate(u32 base,u32 sum,int n,int generic,int specialists){u32 chance=base+sum/n/10+generic/4+(specialists>5?5:specialists)*2;return chance>95?95:chance;}
static u32 exp_chance(EXSave *s,const EXMission *m,u32 *list,int n){int i,specialists=0,generic=0;u32 sum=0;for(i=0;i<n;i++){sum+=V(list[i]+0x48);generic+=V(list[i]+8)==1;specialists+=m->job&&V(list[i]+0x38)==m->job;}return exp_rate(exp_base(s,m,list[0]),sum,n,generic,specialists);}
static void exp_top(u32 p,u32 *list,int *count,int limit){int i;if(exp_contains(list,*count,p))return;i=*count;if(i==limit){if(V(p+0x48)<=V(list[i-1]+0x48))return;i--;}else (*count)++;while(i>0&&V(p+0x48)>V(list[i-1]+0x48)){list[i]=list[i-1];i--;}list[i]=p;}
static int exp_party(EXSave *s,u32 chief,const EXMission *m,u32 *list){
 u32 t=town(1),heroes[128],generics[2][20],gs[2][21],best_chance=0,best_bonus=0,best_sum=0,h,node;
 int hn=0,gc[2]={0,0},guard=0,i,j,k,c,h0,h1,g0,g1,best_n=0;
 if(!t||(chief&&(!exp_free(t,chief)||V(chief+8)!=3)))return 0;
 h=V(t+0x50a4c);node=h?V(h):0;
 while(node&&node!=h&&guard++<10000&&hn<128){u32 p=V(node+8);if(exp_free(t,p)&&V(p+8)==3&&!exp_contains(heroes,hn,p))heroes[hn++]=p;node=V(node);}
 if(chief&&!exp_contains(heroes,hn,chief))return 0;
 h=V(t+0x50a58);node=h?V(h):0;guard=0;
 while(node&&node!=h&&guard++<10000){u32 p=V(node+8);if(exp_free(t,p)&&V(p+8)==1){int group=m->job&&V(p+0x38)==m->job;exp_top(p,generics[group],&gc[group],20);}node=V(node);}
 for(j=0;j<2;j++){gs[j][0]=0;for(i=0;i<gc[j];i++)gs[j][i+1]=gs[j][i]+V(generics[j][i]+0x48);}
 /* At fixed counts and specialties, the highest level sum maximizes the real rounded formula. */
 for(c=0;c<hn;c++){
  u32 captain=heroes[c],mates[2][2],hs[2][3],base,bonus;int hc[2]={0,0},specialist;
  if(chief&&captain!=chief)continue;
  base=exp_base(s,m,captain);bonus=exp_bonus(s,captain);specialist=m->job&&V(captain+0x38)==m->job;
  for(i=0;i<hn;i++)if(i!=c){int group=m->job&&V(heroes[i]+0x38)==m->job;exp_top(heroes[i],mates[group],&hc[group],2);}
  for(j=0;j<2;j++){hs[j][0]=0;for(i=0;i<hc[j];i++)hs[j][i+1]=hs[j][i]+V(mates[j][i]+0x48);}
  for(h0=0;h0<=hc[0];h0++)for(h1=0;h1<=hc[1]&&h0+h1<=2;h1++)
   for(g0=0;g0<=gc[0];g0++)for(g1=0;g1<=gc[1]&&g0+g1<=20;g1++){
    int n=1+h0+h1+g0+g1;u32 sum=V(captain+0x48)+hs[0][h0]+hs[1][h1]+gs[0][g0]+gs[1][g1];
    u32 chance=exp_rate(base,sum,n,g0+g1,specialist+h1+g1);
    if(chance<best_chance||(chance==best_chance&&(bonus<best_bonus||(bonus==best_bonus&&(n<best_n||(n==best_n&&sum<=best_sum))))))continue;
    best_chance=chance;best_bonus=bonus;best_n=n;best_sum=sum;list[0]=captain;k=1;
    for(i=0;i<h0;i++)list[k++]=mates[0][i];for(i=0;i<h1;i++)list[k++]=mates[1][i];
    for(i=0;i<g0;i++)list[k++]=generics[0][i];for(i=0;i<g1;i++)list[k++]=generics[1][i];
   }
 }
 return best_n;
}
static int expedition_scene(u32 mission){
    static const unsigned char scenes[]={2,1,0,4,3,3,3};
    return mission<sizeof(scenes)?scenes[mission]:-1;
}
static void exp_briefing(u32 parent,const EXMission *mission,u32 ruin,
                         const u32 *party,int count,int generic,u32 days,u32 xp,const EXRun *run){
    char roster[240],terms[240];
    int specialists=0;
    for(int i=0;i<count;i++)if(mission->job&&V(party[i]+0x38)==mission->job)specialists++;
    int heroes=count-generic;
    const char *destination=run->mission<2?"엑제로스 공국":
        run->mission<4?"동방대륙":EX_RUINS[ruin].name;
    char companions[80];
    if(heroes==1)companions[0]=0;
    else FMT(companions," / 동료 %s%s%s",(const char *)(party[1]+0x18),
             heroes>2?", ":"",heroes>2?(const char *)(party[2]+0x18):"");
    const char *role=mission->job==11?"기술자":mission->job==10?"드라이버":mission->job==8?"과학자":"건축가";
    char specialty[40]="";
    if(mission->job)FMT(specialty," / %s %d명",role,specialists);
    FMT(roster,"%s행 / 대장 %s%s / 영웅 %d명, 일반 %d명%s.",
        destination,(const char *)(party[0]+0x18),companions,heroes,generic,specialty);
    FMT(terms,"자동 추천 / %d일 / 성공 %d%% / 준비금 %d겔더. 성공 순수익 %d~%d겔더. 차질 시 %d겔더, 귀환 7일 지연, 경험치 1/4. 기본 개인 경험치 %d.",
        days,run->chance,mission->cost,mission->gold*(100+run->bonus)/100-mission->cost,
        mission->gold*(125+run->bonus)/100-mission->cost,mission->gold/2,xp);
    scene_say(parent,run->mission>=4?3:ART_DEPARTURE,mission->name,roster);
    scene_say(parent,ART_ROUTE,"파견 조건",terms);
}

static u32 roster_candidates(u32,u32,u32,int);
static int exp_start(u32 parent,u32 mission,u32 ruin,u32 chief,int confirm){
    EXRuntime *rt=exp_get(1);
    EXSave *s;
    const EXMission *m;
    EXRun *r;
    u32 list[23],a,seed,days;
    int slot,n,i,generic=0;
    char departure[144],depart_action[96];
    const char *yes[]={depart_action,"취소","파견대장 직접 선택"};
    if(!rt||mission>=7||ruin>=4)return 0;
    s=&rt->save;m=&EX_MISSIONS[mission];days=exp_days(s,m);
    if(mission>=4&&!s->ruins[ruin].visited){message(parent,"먼저 해당 유적에 실제로 방문해 탐험 장소를 발견하세요.");return 0;}
    for(slot=0;slot<4;slot++)if(!s->runs[slot].status&&!ex_resolve(town(1),slot))break;
    if(slot==4){message(parent,"파견대 네 곳이 모두 사용 중입니다. 귀환 후 다시 출발할 수 있습니다.");return 0;}
    prepare_party:
    generic=0;n=exp_party(s,chief,m,list);
    if(!n){message(parent,"포룸 대기 명단에 배치, 보직, 훈련을 맡지 않은 살아 있는 동료가 필요합니다. 비트만과 현재 영주는 파견하지 않습니다.");return 0;}
    if(V(resource(0))<m->cost){FMT(departure,"준비금 %d겔더 / 부족 %d겔더",m->cost,m->cost-V(resource(0)));scene_say(parent,ART_DEPARTURE,m->name,departure);return 0;}
    chief=list[0];r=&s->runs[slot];memset(r,0,sizeof(*r));
    r->mission=mission;r->ruin=ruin;r->chance=exp_chance(s,m,list,n);r->bonus=exp_bonus(s,chief);
    for(i=0;i<n;i++)if(V(list[i]+8)==1)generic++;
    if(confirm){
        exp_briefing(parent,m,ruin,list,n,generic,days,(s->artifacts&16)?m->xp*5/4:m->xp,r);
        FMT(depart_action,"대장 %s / %d명 출발 / 성공 %d%%",(const char *)(chief+0x18),n,r->chance);
        u32 leaders[3]={chief,0,0};
       int selected=roster_pick(parent,mission>=4?ART_RUIN_GATE:ART_DEPARTURE,yes,3,leaders,0,"파견대 출발 / 지휘관과 성공률");
       if(selected!=0){
          memset(r,0,sizeof(*r));
          if(selected==2){
             u32 t=town(1);
             u32 candidate=t?roster_candidates(parent,V(t+0x50a4c),chief,0):0;
             if(candidate)chief=candidate;
             goto prepare_party;
          }
          return 0;
       }
    }
    a=ex_prepare(town(1),slot);
    if(!a){memset(r,0,sizeof(*r));message(parent,"파견 명단을 준비하지 못했습니다. 기존 인원은 변경하지 않았습니다.");return 0;}
    r->status=4;r->depart=now();r->due=now();
    for(i=0;i<n;i++)if(!ex_add(a,list[i])){
        if(ex_return(a))memset(r,0,sizeof(*r));
        message(parent,"편성을 완료하지 못해 복귀 처리했습니다. 복귀 대기가 남으면 다음 기본 화면에서 자동으로 다시 처리합니다.");
        return 0;
    }
    V(resource(0))-=m->cost;seed=exp_random(s);r->seed=seed;
    r->outcome=seed%100<r->chance?(seed%100<r->chance/4?2:1):3;
    r->status=1;r->due=now()+days;
    FMT(departure,"제%d파견대 출발 / 대장 %s / 총 %d명 / 예정 %d일.",
        slot+1,(const char *)(chief+0x18),n,days);
    scene_say(parent,mission>=4?3:ART_DEPARTURE,m->name,departure);
    return 1;
}
static int starting_design(u32 model){return model==6||model==4;}
static int exp_blueprint(EXSave *s){
    for(int i=0;i<EX_STANDARD_RECIPES;i++){
        if(starting_design(EX_RECIPES[i].machine)||(s->blueprints&(1u<<i)))continue;
        s->blueprints|=1u<<i;
        return i+1;
    }
    return 0;
}
/* All discovery criteria already exist in v0.16 saves. */
static u32 exp_design_progress(const EXSave *s,int model){
    u32 count=0;
    if(model==2)return s->completed&8191u;
    for(int i=0;i<4;i++){
        const EXVisit *v=&s->ruins[i];
        count+=(model==0?v->visited:model==1?v->used:v->story)!=0;
    }
    return count;
}
static int exp_design_available(const EXSave *s,int id){
    if(starting_design(EX_RECIPES[id].machine))return 1;
    if(id>=EX_RECIPE_LEGEND_END)
        return (s->completed&8191u)>=(u32)(id-EX_RECIPE_LEGEND_END+1);

    if(s->blueprints&(1u<<id))return 1;
    if(id<EX_STANDARD_RECIPES)return 0;
    int model=id-EX_STANDARD_RECIPES;
    return exp_design_progress(s,model)>=EX_LEGENDS[model].required;
}
static void exp_design_news(u32 parent,EXSave *s){
    char names[128],line[240];int used=0;
    for(int id=EX_STANDARD_RECIPES;id<EX_RECIPE_LEGEND_END;id++){
        if((s->blueprints&(1u<<id))||!exp_design_available(s,id))continue;
        s->blueprints|=1u<<id;
        used+=FMT(names+used,"%s%s",used?", ":"",EX_RECIPES[id].name);
    }
    if(used){FMT(line,"%s 설계도를 얻었습니다. F8 해외 파견/유적의 장부에서 설계도 제작을 열어 확인하세요.",names);scene_say(parent,ART_RESEARCH,"전설 설계도 해금",line);}
}
static u32 exp_gold(const EXRun *r){const EXMission *m=&EX_MISSIONS[r->mission];return r->outcome==3?m->gold/2:m->gold*(100+r->bonus+(r->outcome==2?25:0))/100;}
static u32 exp_xp(const EXRun *r,u32 artifacts){u32 x=EX_MISSIONS[r->mission].xp;x=r->outcome==3?x/4:r->outcome==2?x*3/2:x;return (artifacts&16)?x*5/4:x;}
static int exp_claim(u32 parent,int slot){EXRuntime *rt=exp_get(0);EXSave *s;EXRun *r;u32 a,gold,xp;char text[240];if(!rt||slot<0||slot>=4)return 0;s=&rt->save;r=&s->runs[slot];if(r->status!=3)return 0;ex_reconcile(town(1));a=ex_resolve(town(1),slot);if(!a){rt->warning=1;return 0;}if(!(r->paid&4)){if(r->mission>=4&&r->outcome!=3){EXVisit *v=&s->ruins[r->ruin];if(!v->story&&r->mission==6){const char *choices[]={"보존 / 연간 혜택 +50%","회수 / 설계도 1종"};scene_say(parent,3,EX_RUINS[r->ruin].name,"탐험대가 봉인된 보관실을 발견했습니다. 유물을 보존하면 매년 혜택이 강화되고, 회수하면 설계도를 받습니다.");{int choice=scene_select(parent,ART_RUIN_GATE,choices,2);if(choice<0)return 0;v->story=choice==0?1:2;if(choice==1&&!exp_blueprint(s))r->extra_gold+=30000;}}if(r->mission==5)s->artifacts|=1;if(v->successes<3)v->successes++;if(v->successes>=3||(r->mission==6&&((r->seed>>8)%100)<30)){if(!exp_blueprint(s))r->extra_gold+=20000;v->successes=0;}}if(r->mission==2&&r->outcome==2)s->artifacts|=2;r->paid|=4;}gold=exp_gold(r)+r->extra_gold;xp=exp_xp(r,s->artifacts)*(100+s->study[10]*5+((s->ancient&16)?50:0))/100;if(!(r->paid&1)){if(!exp_credit(gold,0,0)){message(parent,"자금 보관 상한으로 정산을 기다립니다. 인원과 미지급 보상은 유지하며 다음 날 다시 시도합니다.");return 0;}r->paid|=1;}if(!(r->paid&2)){if(V(a+0x1c)&&!ex_award(a,xp,r->seed))return 0;r->paid|=2;}if(!ex_return(a)){message(parent,"포룸 대기 명단의 공간/메모리 상태로 복귀를 기다립니다. 지급한 보상은 중복 지급하지 않습니다.");return 0;}FMT(text,"%s. 지급금 %d / 기본 개인 경험치 %d. 인원은 포룸 대기 명단에 복귀했습니다. 99레벨 인원의 경험치는 성장 가능한 대원에게 균등 분배했습니다.",r->outcome==2?"대성공":r->outcome==3?"차질 후 귀환":"임무 성공",gold,xp);scene_say(parent,r->mission>=4?3:ART_REWARD,EX_MISSIONS[r->mission].name,text);if(r->mission>=4)message(parent,"발견한 유물/설계도와 보존 효과는 F8의 해외 파견/유적 장부에서 확인할 수 있습니다.");if((r->mission==2||r->mission==3)&&r->outcome!=3&&s->east_wins<3)s->east_wins++;if((s->completed&8191u)<8191u)s->completed++;memset(r,0,sizeof(*r));exp_design_news(parent,s);return 1;}
static u32 exp_visit_army(EXVisit *v){u32 c[8];memset(c,0,sizeof(c));c[3]=v->home&65535u;c[4]=v->legion;return resolve_army(c);}
static int expedition_battle_active(void){EXRuntime *rt=exp_get(0);int i;if(!rt)return 0;if(rt->raid_battle||rt->axeros_battle)return 1;for(i=0;i<4;i++)if(exp_guard_state(&rt->save.ruins[i])>=5)return 1;return 0;}
static void bank_reward(EXSave *,u32);
static void campaign_victory(EXSave *s);
static void expedition_battle_result(void){EXRuntime *rt=exp_get(0);u32 result=G(81);int i;if(!rt||!result||(G(82)&3))return;
 if(rt->raid_battle){
    if(rt->save.convoy_battle)caravan_end(&rt->save,result);
    else if(rt->save.band_fight)remnant_end(rt,result);
    else if(rt->siege_front)siege_end(rt,result);
    else if(nation_battle(&rt->save))nation_end(&rt->save,result);
    else if(rt->save.war){
        EXSave *s=&rt->save;
        if(result==3){
            s->pressure[s->war-1]=0;
            s->peace|=1u<<(s->war-1);bank_reward(s,500000);
            if(s->peace==63){s->crown=2;s->bulletin=2;bank_reward(s,5000000);}
            else s->bulletin=1;
        }else s->bulletin=3;
        s->war=0;
    }else if(rt->save.wave==1){
        EXSave *s=&rt->save;
        s->wave=0;
        if(result==3&&s->raid_kind>=3&&s->raid_kind<=6){
            if(s->loot[s->raid_kind-3]<999)s->loot[s->raid_kind-3]++;
            campaign_victory(s);
        }
    }else if(rt->save.east_stage==3){
        rt->save.east_stage=result==3?4:2;
        rt->save.east_due=now()+(result==3?0:15);
    }else if(rt->save.defense_battle){
        if(result==3&&rt->save.alert_city){
            strategic_win(&rt->save);
            rt->save.alert_city=0;
            rt->save.alloy+=2;
        }
        if(result!=3&&rt->save.alert_city&&rt->save.invader){loss_city(&rt->save);}
        if(rt->save.field&&result!=3&&rt->save.alert_city){
            u32 city=rt->save.alert_city;
            district_defeat(&rt->save,city);
            rt->save.alert_city=0;rt->save.bulletin=5;
        }
        rt->save.field=rt->save.defense_battle=0;
    }else if(result==3)campaign_victory(&rt->save);
    rt->save.roaming_battle=0;
    rt->raid_battle=rt->save.raid_fighting=0;G(81)=0;return;
 }
 if(rt->axeros_battle){
    if(result==3)rt->save.blueprints|=1u<<10;
    rt->axeros_battle=0;G(81)=0;return;
 }
 for(i=0;i<4;i++){EXVisit *v=&rt->save.ruins[i];u32 stage=exp_guard_state(v);if(stage<5)continue;exp_guard_set(v,result==3?stage-4:4);v->seen&=~EX_SEEN_YEAR;G(81)=0;return;}}
static int exp_guard_here(EXRuntime *rt,int ruin,u32 a){u32 actor;if(!army_ok(a)||V(a+0x18)>=3)return 0;if(ruin<3)return V(a+8)==town(EX_RUINS[ruin].town);actor=V(a+0x10);return a==rt->contact_army&&actor&&V(actor+0x808)==a&&V(actor+0x34)==rt->contact_x&&V(actor+0x38)==rt->contact_y;}
static u32 exp_guard_army(u32 parent,EXRuntime *rt,int ruin){u32 list[9],t,a;const char *labels[5];char names[4][80];int i,n=0,base=0,k,choice;if(ruin==3){a=exp_visit_army(&rt->save.ruins[ruin]);if(exp_guard_here(rt,ruin,a))return a;message(parent,"월드맵 고대유적에 전투 군단으로 다시 방문하세요. 이동하거나 불러온 뒤에는 실제 유적 접촉이 필요합니다.");return 0;}t=town(EX_RUINS[ruin].town);for(i=0;t&&i<15&&n<9;i++){a=V(t+0x50654+i*4);if(exp_guard_here(rt,ruin,a)&&!exp_contains(list,n,a))list[n++]=a;}if(!n){message(parent,"해당 유적 도시에 살아 있는 군단장과 병력이 있는 아군 전투 군단이 주둔해야 합니다. 민간군단은 수호대 전투에 참여하지 않습니다.");return 0;}if(n==1)return list[0];for(;;){k=n-base;if(k>4)k=4;for(i=0;i<k;i++){a=list[base+i];FMT(names[i],"제%d군단 / 인원%d",V(a+0x14),V(a+0x1c));labels[i]=names[i];}if(base+k<n)labels[k++]="다음 군단";u32 actors[5]={0};for(int j=0;j<4&&base+j<n;j++)actors[j]=list[base+j];choice=roster_pick(parent,ART_DEPARTURE,labels,k,actors,1,"유적 수호전 / 출전 군단");if(choice<0)return 0;if(choice<4&&base+choice<n)return list[base+choice];base=base+4>=n?0:base+4;}}
static int exp_guard_start(u32 parent,int ruin,u32 a,int confirm){EXRuntime *rt=exp_get(0);EXVisit *v;const EXGuardian *g;u32 stage,home,legion;char text[640];const char *yes[]={"이 군단으로 전투 시작","취소"};if(!rt||ruin<0||ruin>=4)return 0;v=&rt->save.ruins[ruin];stage=exp_guard_state(v);if(v->visited!=exp_year()||v->used==exp_year()||stage>=3)return 0;if(expedition_battle_active()||(G(82)&3)||G(81)||G(19)||V(0x4880e0)){message(parent,"다른 전투나 본편 이벤트가 끝난 뒤 수호대에 도전하세요.");return 0;}if(!exp_guard_here(rt,ruin,a)){message(parent,"유적에 방문한 전투 군단의 주둔/위치/군단장 상태를 확인하세요.");return 0;}g=&EX_GUARDIANS[ruin*3+stage];FMT(text,"제%d군단 -> %d/3단계 / 적 Lv%d. %s %s 승리 후 정비 가능. 패배/퇴각 시 올해 도전 종료, 병력 손실 적용. 3승 시 연간 보상.",V(a+0x14),stage+1,g->level,g->summary,stage==1?"대공 무장 권장.":"");scene_say(parent,ART_RUIN_GATE,g->name,text);if(confirm&&scene_select(parent,ART_RUIN_GATE,yes,2)!=0)return 0;home=V(V(a+4)+4);legion=V(a+0x14);exp_guard_set(v,stage+5);G(81)=0;if(!((F2)A_BATTLE)(a,g->profile)){exp_guard_set(v,stage);message(parent,"전투를 준비하지 못했습니다. 올해 도전 기회와 기존 단계 기록은 유지합니다.");return 0;}v->home=home;exp_guard_set(v,stage+5);v->legion=legion;return 2;}
static int exp_guard_menu(u32 parent,int ruin){EXRuntime *rt=exp_get(0);EXVisit *v;u32 a,stage;if(!rt||ruin<0||ruin>=4)return 1;v=&rt->save.ruins[ruin];stage=exp_guard_state(v);if(stage==3)return 0;if(stage==4){message(parent,"이번 해의 수호대 도전은 패배/퇴각으로 종료되었습니다. 다음 게임 연도에 실제로 재방문하면 1단계부터 새로 도전할 수 있습니다.");return 1;}if(stage>=5){message(parent,"수호대 전투 결과를 확인하고 있습니다. 다른 수호대 전투를 중복 시작하지 않습니다.");return 1;}a=exp_guard_army(parent,rt,ruin);if(!a)return 1;return exp_guard_start(parent,ruin,a,1)==2?2:1;}
static int exp_bless(u32 parent,int ruin,int choice){EXRuntime *rt=exp_get(0);EXVisit *v;EXAnnualBonus bonus;u32 a,scale,tier,gold,iron,oil;int i;char text[180];if(!rt||ruin<0||ruin>=4||choice<0||choice>2)return 0;v=&rt->save.ruins[ruin];if(v->visited!=exp_year()||v->used>=exp_year()||exp_guard_state(v)!=3)return 0;tier=exp_ruin_tier(&rt->save,v);bonus=exp_ruin_bonus(&rt->save,tier);scale=v->story==1?150:100;a=exp_visit_army(v);gold=bonus.gold+(choice==0?20000*scale/100:0);iron=bonus.iron+(choice==0?20*scale/100:0);oil=bonus.oil+(choice==0?10*scale/100:0);if(V(resource(0))>2000000000u-gold||V(resource(1))>2000000000u-iron||V(resource(2))>2000000000u-oil){message(parent,"기본 혜택과 추가 보물을 보관할 자원 공간이 부족합니다. 올해 혜택과 발견 결과는 유지하며, 공간을 만든 뒤 다시 받을 수 있습니다.");return 0;}if(choice==1){if(!army_ok(a)||!ex_award(a,120*scale/100,exp_year()*31+ruin)){message(parent,"방문한 군단의 상태를 확인하거나 물자 혜택을 선택하세요. 올해 혜택과 추가 발견은 아직 사용하지 않았습니다.");return 0;}}else if(choice==2){if(!army_ok(a)){message(parent,"방문한 군단의 상태를 확인하거나 물자 혜택을 선택하세요. 올해 혜택은 아직 사용하지 않았습니다.");return 0;}for(i=0;i<81;i++){u32 p=V(a+0x60+i*4);if(alive(p))V(p+0x54)=V(p+0x58);}}exp_credit(gold,iron,oil);rt->save.artifacts|=bonus.artifact;v->used=exp_year();scene_say(parent,3,EX_RUINS[ruin].name,"올해의 유적 혜택을 받았습니다. 다음 게임 연도에 다시 방문하면 새 혜택을 받을 수 있습니다.");if(tier){scene_say(parent,3,bonus.name,bonus.story);if(gold||iron||oil){FMT(text,"이번 연간 혜택 총 지급: 금 %d / 철 %d / 석유 %d. 기본 혜택과 추가 발견을 함께 정산했습니다.",gold,iron,oil);scene_say(parent,ART_REWARD,bonus.name,text);}}exp_design_news(parent,&rt->save);return 1;}
static int exp_bless_menu(u32 parent,int ruin){const char *choices[4];char rows[3][90];EXRuntime *r=exp_get(0);u32 scale;int choice,guard;if(!r||ruin<0||ruin>=4)return 0;guard=exp_guard_menu(parent,ruin);if(guard)return guard;scale=r->save.ruins[ruin].story==1?150:100;FMT(rows[0],"물자 / 금%d/철%d/석유%d",20000*scale/100,20*scale/100,10*scale/100);FMT(rows[1],"성장 / 생존 대원 경험치%d",120*scale/100);FMT(rows[2],"회복 / 생존 인원 HP 회복");choices[0]=rows[0];choices[1]=rows[1];choices[2]=rows[2];choices[3]="닫기";scene_say(parent,ART_REWARD,EX_RUINS[ruin].name,scale==150?"유적 보존으로 물자/경험치가 50% 늘었습니다. 연간 보상 하나를 고르세요. 방문 군단이 해체됐다면 물자를 받을 수 있습니다.":"연간 보상 하나를 고르세요. 경험치/회복은 방문 군단에게 적용됩니다. 해체됐다면 물자를 받을 수 있습니다.");choice=scene_select(parent,ART_REWARD,choices,4);if(choice>=0&&choice<3)exp_bless(parent,ruin,choice);return 1;}
static int exp_matches_tank(u32 machine,int model){
    const char *name=EX_RECIPES[EX_STANDARD_RECIPES+model].name;
    const char *saved=(const char *)(machine+12);
    if(!machine||V(machine+4)!=(model==0?16u:13u))return 0;
    while(*name&&*saved==*name){saved++;name++;}
    return *name==*saved;
}
static int exp_army_has_tank(u32 a,int model){
    if(!a||V(a)!=1)return 0;
    for(int j=0;j<9;j++)if(exp_matches_tank(V(a+0x3c+j*4),model))return 1;
    return 0;
}
static int exp_owns_tank(int model){
    u32 w=world();
    if(!w||model<0||model>1)return 0;
    for(int i=0;i<100;i++){
        u32 actor=V(w+0xac+i*4), t=town(i+1);
        if(actor&&exp_army_has_tank(V(actor+0x808),model))return 1;
        if(!t)continue;
        for(int j=0;j<15;j++)if(exp_army_has_tank(V(t+0x50654+j*4),model))return 1;
        if(V(t+0x10)&1)continue;
        u32 head=V(t+0x50a64),node=head?V(head):0;
        for(int j=0;node&&node!=head&&j<10000;j++,node=V(node)){
            if(exp_matches_tank(V(node+8),model))return 1;
        }
    }
    return 0;
}
static int exp_recipe(u32 parent,int id,int confirm){
    EXRuntime *rt=exp_get(1);u32 home=town(1);
    const char *yes[]={"이 비용으로 제작 시작","취소","즉시 제작 / 금 2배"};char text[220];
    if(!rt||id<0||(u32)id>=EX_RECIPE_COUNT)return 0;
    EXSave *s=&rt->save;const EXRecipe *r=&EX_RECIPES[id];
    int model=id<EX_RECIPE_LEGEND_END?id-(int)EX_STANDARD_RECIPES:-1;
    int scene=model>=0?6+model:(r->factory>=10?ART_AIR_DEALER:ART_TANK_DEALER);
    if(model>=0){
        const EXLegend *legend=&EX_LEGENDS[model];
        scene_say(parent,6+model,r->name,legend->stats);
        u32 progress=exp_design_progress(s,model);
        if(progress>legend->required)progress=legend->required;
        FMT(text,"%s / %s %d/%d%s. 포룸 연구소와 %s LV3 완공. 금 %d / 철 %d / 석유 %d / %d일.",
            exp_design_available(s,id)?"해금":"미발견",legend->condition,progress,legend->required,legend->unit,
            r->factory==9?"차량공장":"항공기공장",r->gold,r->iron,r->oil,r->days);
        scene_say(parent,scene,r->name,text);
    }
    if(!exp_design_available(s,id)){
        if(id>=EX_RECIPE_LEGEND_END){FMT(text,"파견 귀환 정산 %d회 필요 / 현재 %d회",id-EX_RECIPE_LEGEND_END+1,s->completed&8191u);scene_say(parent,scene,r->name,text);}
        else if(model<0)message(parent,"유적 탐험에 성공해 설계도를 먼저 발견하세요.");
        return 0;
    }
    if(s->recipe){
        FMT(text,"%s 제작 대기열을 사용 중입니다. 완성까지 %d일 남았습니다.",EX_RECIPES[s->recipe-1].name,s->due>now()?s->due-now():0);
        message(parent,text);return 0;
    }
    if(exp_owns_tank(model)){
        message(parent,"철왕과 뇌격전차는 종류별로 한 대만 보유할 수 있습니다.");
        return 0;
    }
    int factory=facility(home,r->factory);
    if(r->factory==10)factory=factory||facility(home,11)||facility(home,12);
    if(!facility(home,17)||!factory){
        message(parent,model<0?"포룸에 완공된 연구소와 해당 차량/항공기 공장이 필요합니다.":"포룸에 연구소와 해당 공장 LV3를 완공한 뒤 제작하세요.");return 0;
    }
    if(V(resource(0))<r->gold||V(resource(1))<r->iron||V(resource(2))<r->oil){
        FMT(text,"부족 자원 / 금 %d / 철 %d / 석유 %d",V(resource(0))<r->gold?r->gold-V(resource(0)):0,V(resource(1))<r->iron?r->iron-V(resource(1)):0,V(resource(2))<r->oil?r->oil-V(resource(2)):0);
        scene_say(parent,scene,r->name,text);return 0;
    }
    if(model<0){
        FMT(text,"금 %d / 철 %d / 석유 %d / %d일. 완성된 기체 1대를 포룸 정비창에 인계합니다.",r->gold,r->iron,r->oil,r->days);
        scene_say(parent,scene,r->name,text);
    }
    int mode=confirm?scene_select(parent,scene,yes,3):0;
    u32 cost=r->gold;
    if(mode==2){
        cost*=2;
        FMT(text,"즉시 제작 / 금 %d, 철 %d, 석유 %d. 정비창이 가득 차면 인계를 기다립니다.",cost,r->iron,r->oil);
        scene_say(parent,scene,r->name,text);
        const char *accept[]={"취소","이 비용으로 제작"};
        if(scene_select(parent,scene,accept,2)!=1)return 0;
        if(V(resource(0))<cost){message(parent,"즉시 제작 자금이 부족합니다.");return 0;}
    }else if(mode!=0)return 0;
    V(resource(0))-=cost;V(resource(1))-=r->iron;V(resource(2))-=r->oil;
    /* Keep the standard retryable delivery path even for zero-duration orders. */
    s->recipe=id+1;s->due=now()+(mode==2?0:r->days);s->order_retry=0;
    if(mode==2)message(parent,"제작 완료 / 메뉴를 닫으면 포룸 정비창에 인계합니다.");
    else scene_say(parent,scene,"제작 시작","설계도 제작을 시작했습니다. 완성되면 자동으로 안내합니다.");
    return 1;
}
static void exp_forge(u32 parent,EXSave *s){
    const char *rows[5];char lines[4][96],status[150];int id,ans;
    if(s->recipe){
        if(now()<s->due)FMT(status,"%s 제작 중 / 완성까지 %d일.",EX_RECIPES[s->recipe-1].name,s->due-now());
        else FMT(status,"%s 완성 / 포룸 정비창 인계 대기.",EX_RECIPES[s->recipe-1].name);
        scene_say(parent,ART_RESEARCH,"제작 현황",status);
    }
    for(id=0;id<EX_STANDARD_RECIPES;id++){
        FMT(lines[id],"%s / %s",EX_RECIPES[id].name,exp_design_available(s,id)?"발견":"미발견");rows[id]=lines[id];
    }
    rows[3]="전설 설계도 4종";rows[4]="추가 일반 설계도";ans=scene_select(parent,ART_RESEARCH,rows,5);
    if(ans==4){
        for(int page=EX_RECIPE_LEGEND_END;page<EX_RECIPE_COUNT;page+=4){
            int n=0;for(;n<4&&page+n<EX_RECIPE_COUNT;n++){
                FMT(lines[n],"%s / %s",EX_RECIPES[page+n].name,exp_design_available(s,page+n)?"해금":"미발견");rows[n]=lines[n];
            }
            rows[n]=page+n<EX_RECIPE_COUNT?"다음":"닫기";
            int choice=scene_select(parent,ART_RESEARCH,rows,n+1);
            if(choice<0)return;
            if(choice<n){exp_recipe(parent,page+choice,1);return;}
        }
    }else if(ans==3){
        for(int model=0;model<4;model++){
            id=EX_STANDARD_RECIPES+model;
            FMT(lines[model],"%s / %s",EX_RECIPES[id].name,exp_design_available(s,id)?"해금":"미발견");rows[model]=lines[model];
        }
        rows[4]="닫기";
        ans=scene_select(parent,ART_RESEARCH,rows,5);
        if(ans>=0&&ans<4)exp_recipe(parent,EX_STANDARD_RECIPES+ans,1);
    }else if(ans>=0&&ans<EX_STANDARD_RECIPES)exp_recipe(parent,ans,1);
}
static const int AXEROS_TOWNS[]={25,26,27};
static const u32 AXEROS_REWARD[]={1200000,1800000,5000000};
static int axeros_stage(const EXSave *s){return (s->blueprints>>8)&3;}
static u32 axeros_garrison(int stage,int air){
    u32 t=town(AXEROS_TOWNS[stage]);
    if(!t||country(t)!=6)return 0;
    for(int i=0;i<15;i++){
        u32 a=V(t+0x50654+i*4);
        if(army_ok(a)&&V(a+8)==t&&V(a+0x18)<3&&
            (!air||(V(a+0x18)==2&&V(a+0x20))))return a;
    }
    return 0;
}
static int axeros_settle(u32 parent,EXSave *s){
    int stage=axeros_stage(s);char line[220];
    if(!(s->blueprints&(1u<<10))||stage>=3)return 0;
    if(!exp_credit(AXEROS_REWARD[stage],0,0)){
        message(parent,"겔더 보관 공간을 확보하면 탈환 보상을 수령할 수 있습니다.");return 1;
    }
    s->blueprints=(s->blueprints&~(7u<<8))|((stage+1u)<<8);
    FMT(line,"%s 탈환. 보상 %d겔더. 탈환 거점에 아군 전투군단을 주둔시키면 월 25만 겔더를 받습니다.",
        town_name(AXEROS_TOWNS[stage]),AXEROS_REWARD[stage]);
    scene_say(parent,2,"엑제로스 탈환전",line);
    return 1;
}
static int axeros_menu(u32 parent,EXRuntime *rt){
    EXSave *s=&rt->save;int stage=axeros_stage(s);u32 a;char line[220];
    const char *choices[]={"탈환 전투 시작","닫기"};
    if(!(s->blueprints&EX_AXEROS_NOTICED)){
        message(parent,"유적 수호대 3단계를 모두 격파한 뒤 정찰 속보를 확인하세요.");return 0;
    }
    if(axeros_settle(parent,s))return 0;
    if(stage==3){message(parent,"벨키카/베른/에포소스 탈환 완료. 주둔 거점당 월 25만 겔더가 지급됩니다.");return 0;}
    FMT(line,"%d/3 / %s 방면 / 적 Lv%d. 목표 도시에 아군 %s을 주둔시키세요. 승리 보상 %d겔더.",
        stage+1,town_name(AXEROS_TOWNS[stage]),75+stage*5,stage==1?"항공군단":"전투군단",AXEROS_REWARD[stage]);
    scene_say(parent,ART_GARRISON,"흑철 용병단 탈환전",line);
    a=axeros_garrison(stage,stage==1);
    if(!a||(G(82)&3)||G(81)||G(19)||V(0x4880e0))return 0;
    if(scene_select(parent,ART_GARRISON,choices,2)!=0)return 0;
    rt->axeros_battle=1;
    if(((F2)A_BATTLE)(a,18+stage))return 1;
    rt->axeros_battle=0;
    message(parent,"전투를 준비하지 못했습니다. 군단장과 편성을 확인하세요.");
    return 0;
}
static void axeros_income(EXSave *s){
    u32 month=V(0x48d388)/720u+1, gold=0;
    int stage=axeros_stage(s);
    if(!stage||now()%30!=29||(s->blueprints>>11)==month)return;
    for(int i=0;i<stage;i++)if(axeros_garrison(i,0))gold+=250000;
    if(exp_credit(gold,0,0))s->blueprints=(s->blueprints&2047u)|(month<<11);
}
#define RESEARCH_QUEUE (7u<<18)
#define RESEARCH_TIME (2047u<<21)
#define RESEARCH_MARINE (1u<<16)
#define RESEARCH_REPAIR (1u<<17)
#define TRADE_LICENSE (1u<<14)
#define TRADE_NETWORK (1u<<15)
#define TRADE_GOOD_HIGH (1u<<13)
static void complete_research(EXSave *s,u32 project){
    s->artifacts&=~(RESEARCH_QUEUE|RESEARCH_TIME);
    if(project<=3)s->artifacts+=1u<<14;
    else if(project<=5)s->artifacts|=project==4?RESEARCH_MARINE:RESEARCH_REPAIR;
    else s->completed|=project==6?TRADE_LICENSE:TRADE_NETWORK;
}
static void research_tick(EXRuntime *rt){
    EXSave *s=&rt->save;
    u32 project=(s->artifacts>>18)&7u, day=now();
    if(project&&(((day-(s->artifacts>>21))&2047u)<1024u)){
        complete_research(s,project);
    }
    if(rt->repair_day==day+1)return;
    if(!rt->repair_day){rt->repair_day=day+1;return;}
    rt->repair_day=day+1;
    if(!(s->artifacts&RESEARCH_REPAIR)&&!(s->ancient&4))return;
    u32 w=world();if(!w)return;
    for(int i=0;i<100;i++){
        u32 actor=V(w+0xac+i*4),a=actor?V(actor+0x808):0,p;
        if(!army_ok(a)||V(a+8)||V(a+0x10)!=actor||V(a+0x18)<1||V(a+0x18)>2)continue;
        p=V(a+0x38);
        if(!(s->ancient&4)&&(!alive(p)||V(p+0x38)!=11||V(V(a+0x34)+0x38)==11))continue;
        for(int j=0;j<9;j++){
            u32 m=V(a+0x3c+j*4),hp,max,gain;
            if(!m)continue;
            hp=V(m+0x54);max=V(m+0x58);
            if(!hp||hp>=max||max>100000)continue;
            gain=max/20u;if(!gain)gain=1;
            V(m+0x54)=max-hp<gain?max:hp+gain;
        }
    }
}
EXPORT u32 SC we_research_wages(u32 cost){
    EXRuntime *rt=exp_get(0);
    u32 rate=rt?((rt->save.artifacts>>14)&3u)*5u:0;
    if(rt&&(rt->save.ancient&2))rate+=10;
    if((int)cost<=0)return cost;
    return cost-(cost/100)*rate-(cost%100)*rate/100;
}
EXPORT u32 SC we_research_marine(u32 actor,u32 defense){
    EXRuntime *rt=exp_get(0);
    u32 a=actor?V(actor+8):0;
    if(rt&&(rt->save.artifacts&RESEARCH_MARINE)&&a&&V(a)==1&&V(actor+0x28)==5)
        return defense+15;
    return defense;
}
/* Preview the combat modifier without ever writing it to the save. */
EXPORT u32 SC we_marine_preview(u32 p){
    u32 defense=V(p+0x5c);
    if(V(p+0x38)!=5)return defense;
    EXRuntime *rt=exp_get(0);
    if(!rt||!(rt->save.artifacts&RESEARCH_MARINE))return defense;
    u32 t=town(1);
    if(!t||V(t+8)!=1)return defense;
    for(int k=0;k<2;k++){
        u32 h=V(t+0x50a4c+k*12),n=h?V(h):0;
        for(int j=0;n&&n!=h&&j<10000;j++,n=V(n))
            if(V(n+8)==p)return defense+15;
    }
    u32 id=V(p+0x10);
    if(id>=1&&id<=13){
        u32 a=t+0x104+(id-1)*0x55b0;
        if(V(a)==1&&V(a+0x14)==id)
            for(int j=0;j<81;j++)if(V(a+0x60+j*4)==p)return defense+15;
    }
    return defense;
}
static int research_select(u32 parent,const char **labels,int count,int scene){
    return UI_ART_SELECT?((F4)UI_ART_SELECT)(parent,PTR(labels),count,scene):select(parent,labels,count);
}
static int research_icon(u32 project){
    return project<=3?18:project+15;
}
static int project_director(u32 t,int role){
    return t && ((T1)0x437190)(t,role)!=0;
}

static int rush_payment(u32 gold,u32 iron,u32 oil,const char *name,u32 normal,u32 fast){
    typedef int (SC *Dialog)(u32,const char *,const char *,u32);
    Dialog dialog=(Dialog)V(0x46018c);
    char question[256];
    FMT(question,"%s %d시간 → %d시간. 급행 추가 비용은 %d겔더 / 철 %d / 석유 %d입니다. 급행으로 진행할까요?",name,normal,fast,gold,iron,oil);
    if(dialog(0,question,"소장 급행 지시",0x104)!=6)return 0;
    if(V(resource(0))<gold||V(resource(1))<iron||V(resource(2))<oil){
        dialog(0,"추가 비용이 부족하여 일반 속도로 진행합니다.","소장 급행 지시",0);
        return 0;
    }
    V(resource(0))-=gold;V(resource(1))-=iron;V(resource(2))-=oil;
    return 1;
}

EXPORT u32 SC we_construction_rush(u32 b,u32 hours){
    u32 t=V(b+4),fast=hours/2+hours%2;
    if(hours<2||!t||t!=town(1)||!project_director(t,0x18))return hours;
    u32 gold=V(b+0x10c),iron=V(b+0x104),oil=V(b+0x108);
    if(!(gold|iron|oil))return hours;
    return rush_payment(gold,iron,oil,"건설",hours,fast)?fast:hours;
}

EXPORT void SC we_research_rush(u32 b,u32 record,u32 duration){
    u32 t=V(b+4),fee=V(record)/30;
    if(V(record+4)||!duration||duration>=0x100000||!fee||!t||t!=town(1)||!project_director(t,0x17))return;
    /* The stock loop charges on the completion tick as well. Prepay the
       skipped ticks plus one normal project's fees, using the chosen budget. */
    u32 ticks=duration+1,skip=ticks/2,paid=ticks+skip;
    if(fee>0x7fffffffu/paid)return;
    if(rush_payment(fee*paid,0,0,"연구",ticks,ticks-skip))V(record+4)=skip;
}

static void military_school(u32 parent,EXSave *s);
static void exp_research(u32 parent,EXRuntime *rt){
    const char *tabs[]={"군단 교리 / 상업 연구","군사 연구","닫기"};
    int tab=scene_select(parent,ART_LAB,tabs,3);
    if(tab==1&&ui_town(parent)==town(1))military_school(parent,&rt->save);
    if(tab!=0)return;
    EXSave *s=&rt->save;u32 t=ui_town(parent),level=(s->artifacts>>14)&3u;
    u32 queue=(s->artifacts>>18)&7u,project,days,gold,iron,oil;
    char line[220],wages[90],marine[90],repair[90];
    const char *rows[]={wages,marine,repair,"닫기","5. 상업 연구"};
    if(t!=town(1)||!t||!facility(t,17)){message(parent,"포룸 도시 화면에서 완공된 연구소가 필요합니다.");return;}
    if(queue){
        const char *projects[]={"","군단 운용 최적화 1단계","군단 운용 최적화 2단계","군단 운용 최적화 3단계",
            "중장갑 해병 교리","야전 정비 체계","상단 협약","원거리 통상"};
        u32 remaining=((s->artifacts>>21)-now())&2047u;
        FMT(line,"%s / 남은 기간 %d일",projects[queue],remaining<1024u?remaining:0);
        scene_say(parent,research_icon(queue),"연구 진행 중",line);return;
    }
    FMT(wages,"1. 군단 운용 최적화 / %d/3 / 유지비 %d%% 절감",level,level*5);
    FMT(marine,"2. 중장갑 해병 교리 / %s",(s->artifacts&RESEARCH_MARINE)?"완료":"방어 +15");
    FMT(repair,"3. 야전 정비 체계 / %s",(s->artifacts&RESEARCH_REPAIR)?"완료":"필드에서 하루 최대 HP 5% 수리");
    int choice=research_select(parent,rows,5,16);
    if(choice==4){
        const char *commerce[]={
          (s->completed&TRADE_LICENSE)?"1. 상단 협약 / 완료":"1. 상단 협약 / 적재량 증가·상단 창설",
          (s->completed&TRADE_NETWORK)?"2. 원거리 통상 / 완료":"2. 원거리 통상 / 상품 매입 5% 할인","닫기"};
        int trade=research_select(parent,commerce,3,17);
        if(trade<0||trade>1)return;
        if(trade&&!(s->completed&TRADE_LICENSE)){message(parent,"상단 협약 연구를 먼저 완료하세요.");return;}
        if(s->completed&(trade?TRADE_NETWORK:TRADE_LICENSE))return;
        if(!facility(t,6)){message(parent,"포룸에 완공된 창고가 필요합니다.");return;}
        project=6+trade;days=trade?16:8;gold=trade?120000:60000;iron=trade?40:15;oil=trade?15:0;
    }else if(choice<0||choice>=3)return;
    else if(choice==0){if(level==3)return;project=level+1;days=10+level*5;gold=80000+level*60000;iron=20+level*10;oil=0;}
    else if(choice==1){
        if(s->artifacts&RESEARCH_MARINE)return;
        if(!facility(t,24)||!facility(t,3)){message(parent,"해병교육소와 정부청사를 완공하세요.");return;}
        project=4;days=15;gold=160000;iron=60;oil=10;
    }else{
        if(s->artifacts&RESEARCH_REPAIR)return;
        if(!facility(t,19)){message(parent,"정비창을 완공하세요.");return;}
        project=5;days=12;gold=120000;iron=40;oil=20;
    }
    FMT(line,"%d일 / %d겔더 / 철 %d / 석유 %d. 연구가 끝나면 효과가 자동으로 적용됩니다.",days,gold,iron,oil);
    scene_say(parent,research_icon(project),"연구 지시",line);
    int rush=project_director(t,0x17);
    const char *confirm[]={"일반 연구","취소",rush?"비용 2배 / 급행 연구":"즉시 완료 / 금 3배","즉시 완료 / 금 3배"};
    int mode=research_select(parent,confirm,rush?4:3,research_icon(project));
    if(mode==2&&!rush)mode=3;
    if(mode==2||mode==3){
        if(mode==2){days=(days+1)/2;gold*=2;iron*=2;oil*=2;}
        else{days=0;gold*=3;}
        FMT(line,"%d일 / %d겔더 / 철 %d / 석유 %d",days,gold,iron,oil);
        scene_say(parent,research_icon(project),days?"급행 연구":"즉시 완료",line);
        const char *accept[]={"이 비용으로 시작","취소"};
        if(research_select(parent,accept,2,research_icon(project))!=0)return;
    }else if(mode!=0)return;
    if(V(resource(0))<gold||V(resource(1))<iron||V(resource(2))<oil){message(parent,"연구 자원이 부족합니다.");return;}
    V(resource(0))-=gold;V(resource(1))-=iron;V(resource(2))-=oil;
    if(!days){complete_research(s,project);message(parent,"연구 완료");return;}
    s->artifacts|=(project<<18)|(((now()+days)&2047u)<<21);
}
/* A captive's recruitment clock starts only when the player releases them. */
#define ROAM_PRISON 0xffffffffu
/* RAID_AND_LEGACY */
static void expedition_tick(void){EXRuntime *rt=exp_get(0);int i;if(!rt)return;we_remnant_tick(&rt->save);caravan_tick(&rt->save);fleet_tick(&rt->save);command_tick(&rt->save);campaign_tick(&rt->save);we_march_sync(&rt->save);raid_monthly(rt);nation_sync(rt);research_tick(rt);axeros_income(&rt->save);for(i=0;i<4;i++){EXRun *r=&rt->save.runs[i];if(r->status==1&&now()>=r->due){if(r->outcome==3){r->due+=7;r->status=now()>=r->due?3:2;r->retry=0;}else{r->status=3;r->retry=0;}}else if(r->status==2&&now()>=r->due){r->status=3;r->retry=0;}}}
static int exp_axeros_news(const EXSave *s){
    if(s->blueprints&EX_AXEROS_NOTICED)return 0;
    for(int i=0;i<4;i++)
        if(s->ruins[i].used||exp_guard_state(&s->ruins[i])==3)return 1;
    return 0;
}
static int expedition_pending(void){EXRuntime *rt=exp_get(0);int i;if(!rt)return 0;if(caravan_pending(&rt->save)||fleet_notice(&rt->save,0)||rt->save.band_news||rt->siege_report||nation_pending(&rt->save)||(rt->save.alerts&0x1ffffd7u)||rt->save.bulletin||rt->save.show[0]||rt->save.show[1]||rt->save.notice||rt->warning||rt->save.raid_news||officer_due(rt)||exp_axeros_news(&rt->save))return 1;for(i=0;i<4;i++){EXRun *r=&rt->save.runs[i];EXVisit *v=&rt->save.ruins[i];if(((r->status==2&&!(r->paid&4))||r->status==3||r->status==4)&&now()>=r->retry)return 1;if(v->visited==exp_year()&&(v->seen&EX_SEEN_YEAR)<exp_year()&&v->used<exp_year())return 1;}return rt->save.recipe&&now()>=rt->save.due&&now()>=rt->save.order_retry;}
static int expedition_present(u32 parent){EXRuntime *rt=exp_get(0);int i;if(!rt)return 0;if(rt->warning){u32 warning=rt->warning;rt->warning=0;message(parent,warning==2?"저장하지 못했습니다. 기존 저장 파일은 유지되었습니다. 다시 저장해 주세요.":"파견 기록을 확인하는 과정에서 복원 문제가 발견되었습니다. 인원은 보호 복귀를 시도하며 기존 세이브 백업과 파견 장부를 확인하세요.");return 1;}if(rt->siege_report)return siege_report(parent,rt);if(caravan_present(parent,rt)||fleet_notice(&rt->save,parent))return 1;if(rt->save.band_news&&remnant_present(parent,rt))return 1;if(dominion_news(parent,&rt->save))return 1;if(rt->save.notice){campaign_news(parent,&rt->save);return 1;}if(rt->save.raid_news){rt->save.raid_news=0;raid_report(parent,&rt->save);return 1;}if(command_news(parent,&rt->save))return 1;if(nation_news(parent,&rt->save))return 1;if(town(1)&&officer_arrivals(parent,rt))return 1;if(exp_axeros_news(&rt->save)){
    rt->save.blueprints|=EX_AXEROS_NOTICED;
    scene_say(parent,2,"엑제로스 정찰 속보","흑철 용병단이 엑제로스로 진입했습니다. F8 해외 파견/유적에서 벨키카/베른/에포소스 탈환전에 참가하세요.");
    return 1;
}for(i=0;i<4;i++){EXRun *r=&rt->save.runs[i];if(now()<r->retry)continue;if(r->status==4){u32 a;ex_reconcile(town(1));a=ex_resolve(town(1),i);if(a&&ex_return(a)){memset(r,0,sizeof(*r));message(parent,"편성 중단 또는 복구 대상 파견대가 포룸 대기 명단으로 돌아왔습니다.");}else r->retry=now()+1;return 1;}if(r->status==2&&!(r->paid&4)){r->paid|=4;scene_say(parent,expedition_scene(r->mission),EX_MISSIONS[r->mission].name,"현지 사정으로 귀환이 7일 늦어집니다. 인원은 영구 사망하지 않으며, 귀환 시 일부 지급금과 경험치를 받습니다.");return 1;}if(r->status==3){if(!exp_claim(parent,i))r->retry=now()+1;return 1;}}if(rt->save.recipe&&now()>=rt->save.due&&now()>=rt->save.order_retry){int id=rt->save.recipe-1;
    int model=id<EX_RECIPE_LEGEND_END?id-(int)EX_STANDARD_RECIPES:-1;
    u32 home=town(1),ok=model<0?((F2)A_GIVE_MACHINE)(home,EX_RECIPES[id].machine):((F2)A_GIVE_LEGEND)(home,model);
    if(ok==1){rt->save.recipe=rt->save.due=rt->save.order_retry=0;scene_say(parent,model>=0?6+model:(EX_RECIPES[id].factory>=10?ART_AIR_DEALER:ART_TANK_DEALER),EX_RECIPES[id].name,"제작이 완료되어 포룸 정비창에 인계했습니다.");}else{rt->save.order_retry=now()+1;message(parent,"제작은 완료되었으나 정비창 인계를 기다립니다. 다음 날 자동으로 다시 시도합니다.");}return 1;}for(i=0;i<4;i++){EXVisit *v=&rt->save.ruins[i];if(v->visited==exp_year()&&(v->seen&EX_SEEN_YEAR)<exp_year()&&v->used<exp_year()){v->seen=(v->seen&~EX_SEEN_YEAR)|exp_year();exp_design_news(parent,&rt->save);exp_bless_menu(parent,i);return 1;}}return 0;}
static int exp_choose_ruin(u32 parent){EXRuntime *rt=exp_get(1);const char *labels[4];int ids[4],n=0,i,ans;if(!rt)return -1;for(i=0;i<4;i++)if(rt->save.ruins[i].visited){labels[n]=EX_RUINS[i].name;ids[n++]=i;}if(!n){message(parent,"카푸아/펠라/케브 유적 또는 월드맵 고대유적을 실제로 방문하면 탐험 장소가 등록됩니다.");return -1;}ans=scene_select(parent,ART_RUIN_GATE,labels,n);return ans>=0&&ans<n?ids[ans]:-1;}
static void east_menu(u32 parent,EXRuntime *rt);
static void exp_send_menu(u32 parent){
    EXRuntime *rt=exp_get(1);
    const char *dest[]={"엑제로스 공국 파견","동방대륙 파견","발견한 유적/갱도 탐험","닫기","동방의 검귀"};
    const char *labels[3];char rows[3][96];
    int choice,mission,ruin=0,first,count,scene;
    if(!rt)return;
    choice=scene_select(parent,ART_ROUTE,dest,5);
    if(choice==4){east_menu(parent,rt);return;}
    if(choice<0||choice>=3)return;
    if(choice==2){ruin=exp_choose_ruin(parent);if(ruin<0)return;}
    first=choice*2;count=choice==2?3:2;scene=choice==2?ART_RUIN_GATE:ART_ROUTE;
    for(int i=0;i<count;i++){
        const EXMission *m=&EX_MISSIONS[first+i];
        FMT(rows[i],"%s / %d일",m->name,exp_days(&rt->save,m));labels[i]=rows[i];
    }
    choice=scene_select(parent,scene,labels,count);
    if(choice<0||choice>=count)return;
    mission=first+choice;
    scene_say(parent,expedition_scene(mission),EX_MISSIONS[mission].name,EX_MISSIONS[mission].text);
    exp_start(parent,mission,ruin,0,1);
}
static void exp_status_menu(u32 parent){
    EXRuntime *rt=exp_get(1);
    const char *labels[4],*actions[3];char rows[4][112],text[240];int slot;
    if(!rt)return;
    for(int i=0;i<4;i++){
        EXRun *r=&rt->save.runs[i];
        const char *status=r->status==1?"진행":r->status==2?"귀환 지연":r->status==3?"정산 대기":"복귀 중";
        if(r->status==1||r->status==2)
            FMT(rows[i],"%d. %s / %s %d일",i+1,EX_MISSIONS[r->mission].name,status,r->due>now()?r->due-now():0);
        else if(r->status)FMT(rows[i],"%d. %s / %s",i+1,EX_MISSIONS[r->mission].name,status);
        else FMT(rows[i],"파견대 %d / 비어 있음",i+1);
        labels[i]=rows[i];
    }
    slot=scene_select(parent,ART_DEPARTURE,labels,4);
    if(slot<0||slot>=4)return;
    EXRun *r=&rt->save.runs[slot];
    if(!r->status){exp_send_menu(parent);return;}
    u32 a=ex_resolve(town(1),slot),p=a?V(a+0x34):0,mission=r->mission,ruin=r->ruin;
    FMT(text,"대장 %s / 인원%d / 성공%d%% / 추가금+%d%% / 남은%d일. 귀환/보상은 자동이며 같은 임무에 다른 인원을 추가 파견할 수 있습니다.",
        p?(const char *)(p+0x18):"복귀 확인 중",a?V(a+0x1c):0,r->chance,r->bonus,r->due>now()?r->due-now():0);
    scene_say(parent,expedition_scene(mission),EX_MISSIONS[mission].name,text);
    if(r->status==3){
        actions[0]="정산 다시 시도";actions[1]="같은 임무 추가 파견";actions[2]="닫기";
        int choice=scene_select(parent,ART_REWARD,actions,3);
        if(choice==0){if(!exp_claim(parent,slot))r->retry=now()+1;return;}
        if(choice!=1)return;
    }else{
        actions[0]="같은 임무 추가 파견";actions[1]="닫기";
        if(scene_select(parent,expedition_scene(mission),actions,2)!=0)return;
    }
    exp_start(parent,mission,ruin,0,1);
}
/* REGIONAL_MARKET */
static int exp_ledger(u32 parent){EXRuntime *rt=exp_get(1);const char *labels[]={"유적 방문/연간 혜택","설계도 제작","수집 유물/자동 효과","닫기","교역소 / 시세·화물"};char text[220];int ans,i;if(!rt)return 0;ans=scene_select(parent,ART_RUIN_GATE,labels,5);if(ans==4){commerce_menu(parent,&rt->save);return 0;}if(ans==0){const char *rows[4];char lines[4][100];for(i=0;i<4;i++){EXVisit *v=&rt->save.ruins[i];FMT(lines[i],"%s / %s",EX_RUINS[i].name,!v->visited?"미발견":v->used==exp_year()?"올해 사용 완료":v->visited==exp_year()?(exp_guard_state(v)==4?"올해 도전 종료":exp_guard_state(v)==3?"승리 / 혜택 가능":exp_guard_state(v)>=5?"전투 중":"수호대 도전 가능"):"올해 재방문 필요");rows[i]=lines[i];}i=scene_select(parent,ART_RUIN_GATE,rows,4);if(i>=0&&i<4){EXVisit *v=&rt->save.ruins[i];if(v->visited==exp_year()&&v->used<exp_year())return exp_bless_menu(parent,i);else message(parent,"올해 실제 방문 기록과 사용 여부를 확인하세요. 다음 연도에는 다시 방문해야 합니다.");}}else if(ans==1){exp_forge(parent,&rt->save);}else if(ans==2){const char *names[5]={"고대 나침반","상단 인장","별의 나침반","시간의 결정","현자의 서"};const char *descriptions[5]={"폐갱도 탐사 성공으로 발견합니다. 모든 유적 탐험의 성공률이 5%포인트 높아집니다. 성공률 상한은 95%입니다.","동방대륙 무역 호위 대성공으로 발견합니다. 대장 추가 지급률이 10%포인트 높아지며 대장/유물 보정의 합계 상한은 50%입니다.","연간 유적 방문의 별빛 제단에서 발견합니다. 모든 파견의 성공률이 5%포인트 높아집니다. 성공률 상한은 95%입니다.","연간 유적 방문의 별빛 제단에서 발견합니다. 앞으로 출발하는 파견의 소요 기간이 20% 줄어듭니다. 이미 출발한 파견 일정은 유지합니다.","연간 유적 방문의 별빛 제단에서 발견합니다. 파견 귀환 경험치가 25% 증가하며 99레벨 경험치 재분배에도 적용됩니다."};const char *rows[5];char lines[5][80];for(i=0;i<5;i++){FMT(lines[i],"%s / %s",names[i],(rt->save.artifacts&(1u<<i))?"효과 적용 중":"미발견");rows[i]=lines[i];}i=scene_select(parent,ART_RUIN_GATE,rows,5);if(i>=0&&i<5){scene_say(parent,ART_RUIN_GATE,names[i],descriptions[i]);if(i>=2)scene_say(parent,ART_REWARD,"연간 유적 발견","일반 70% / 저장고 20% / 보물 8.5% / 별빛 제단 1.4% / 왕실 보물고 0.1%. 기본 혜택과 함께 적용됩니다.");}}return 0;}
static u32 expedition_menu(u32 parent){
    const char *labels[]={"파견 보내기","파견 현황/추가 파견","유적/설계도/유물 장부","닫기","엑제로스 침공/탈환전"};
    EXRuntime *rt=exp_get(1);int active=0,found=0,normal=0,legends=0;char summary[160];
    if(!rt){message(parent,"파견 기능을 초기화하지 못했습니다. 현재 인원과 저장은 변경하지 않았습니다.");return 1;}
    exp_design_news(parent,&rt->save);
    for(int i=0;i<4;i++){
        if(rt->save.runs[i].status)active++;
        if(rt->save.ruins[i].visited)found++;
    }
    for(int id=0;id<EX_RECIPE_COUNT;id++){
        if(!exp_design_available(&rt->save,id))continue;
        if(id>=EX_STANDARD_RECIPES&&id<EX_RECIPE_LEGEND_END)legends++;else normal++;
    }
    int legend_count=EX_RECIPE_LEGEND_END-EX_STANDARD_RECIPES;
    FMT(summary,"파견대 %d/4 / 발견 유적 %d/4. 설계도 일반 %d/%d / 전설 %d/%d.",
        active,found,normal,EX_RECIPE_COUNT-legend_count,legends,legend_count);
    scene_say(parent,ART_DEPARTURE,"해외 파견/유적",summary);
    for(;;){
        int ans=scene_select(parent,ART_DEPARTURE,labels,(rt->save.blueprints&EX_AXEROS_NOTICED)?5:4);
        if(ans<0||ans==3)return 1;
        if(ans==4){if(axeros_menu(parent,rt))return 1;}
        else if(ans==0)exp_send_menu(parent);
        else if(ans==1)exp_status_menu(parent);
        else if(exp_ledger(parent)==2)return 1;
    }
}
EXPORT void SC we_ruin_visit(u32 ctx,u32 id){EXRuntime *rt;EXVisit *v;u32 a=0,t=0,p;int i;if(!ctx||id>=4)return;p=V(ctx);if(id<3){if(!p||V(p)!=0x462738)return;t=V(p+0x50);if(!t||V(t+4)!=EX_RUINS[id].town)return;for(i=0;i<15;i++){u32 q=V(t+0x50654+i*4);if(army_ok(q)&&V(q+8)==t){a=q;break;}}}else a=V(ctx+0x1e0);if(!army_ok(a)||!V(a+4))return;rt=exp_get(1);if(!rt)return;v=&rt->save.ruins[id];{u32 stage=exp_guard_state(v);if(v->visited!=exp_year()){v->seen=0;stage=0;}v->visited=exp_year();exp_ruin_tier(&rt->save,v);if(stage!=3||v->used==exp_year()){v->home=V(V(a+4)+4);exp_guard_set(v,stage);v->legion=V(a+0x14);}if(stage<3&&v->used<exp_year())v->seen&=~EX_SEEN_YEAR;if(id==3){u32 actor=V(a+0x10);rt->contact_army=a;rt->contact_x=actor?V(actor+0x34):0;rt->contact_y=actor?V(actor+0x38):0;}}}
static void expedition_close(u32 hwnd){NoticeApi api;u32 p;if(!notice_api(&api))return;p=api.remove(hwnd,PTR(EXP_KEY));if(p){nation_reset((EXRuntime *)p);((Release)0x4500e6)(p);}}
EXPORT void SC we_world_reset(void){if(MAIN_HWND)expedition_close(MAIN_HWND);}
EXPORT void SC we_load_game(u32 slot,u32 success){EXRuntime *rt;u32 stored_bytes=0;int result,i;if(!success)return;rt=exp_get(1);if(!rt)return;nation_reset(rt);rt->siege_front=rt->siege_report=rt->siege_foe=rt->siege_native=0;rt->prison_news=rt->prison_count=rt->prison_full=rt->prison_foe=0;rt->compare_kind=rt->pin_board=rt->pin_target=rt->candidate=0;
    memset(&rt->save,0,sizeof(rt->save));
    result=es_load(slot,&rt->save,sizeof(rt->save),&stored_bytes);
    if(result==1&&exp_valid(&rt->save)){
        if(stored_bytes==396)rt->save.officer_letters|=0x80000000u;
    }else{
        memset(&rt->save,0,sizeof(rt->save));
        rt->save.magic=EXP_MAGIC;
        rt->save.version=1;
        rt->save.rng=0x51e7a931u^now();
        if(result<0||result==1)rt->warning=1;
    }
rt->world=world();if(stored_bytes==2416&&rt->save.invader&&rt->save.fallen&&open_district(rt->save.fallen))rt->save.former=country(town(rt->save.fallen));invasion_control(&rt->save);rt->prison_news=hero_count(&rt->save)!=0;for(u32 x=15;x<256;x++)if(out_of_service(&rt->save,x))withdraw_guest(x);rt->reserve_board=0;rt->order_board=rt->order=0;memset(rt->legacy_runtime,0,sizeof(rt->legacy_runtime));rt->enemy_home=rt->enemy_level=0;rt->raid_battle=rt->save.raid_fighting=((nation_battle(&rt->save)||rt->save.convoy_battle||rt->save.band_fight||rt->save.war||rt->save.raid_kind||rt->save.roaming_battle||rt->save.defense_battle||rt->save.east_stage==3)&&rt->save.raid_fighting&&G(81))?1:0;if(!rt->raid_battle&&rt->save.east_stage==3)rt->save.east_stage=2;if(!rt->raid_battle){
rt->save.war=rt->save.field=0;
for(int k=0;k<NS_COUNT;k++)rt->save.guards[0][k]&=~NS_FIGHT;
if(rt->save.wave==1)rt->save.wave=0;

}if(!rt->raid_battle)rt->save.convoy_battle=rt->save.band_fight=rt->save.roaming_battle=rt->save.defense_battle=0;we_march_sync(&rt->save);nation_sync(rt);rt->repair_day=now()+1;rt->axeros_battle=rt->contact_army=rt->contact_x=rt->contact_y=0;for(i=0;i<4;i++){EXVisit *v=&rt->save.ruins[i];u32 stage=exp_guard_state(v);if(stage>=5&&(!G(81)||(G(82)&3))){exp_guard_set(v,stage-5);v->seen&=~EX_SEEN_YEAR;}}ex_reconcile(town(1));for(i=0;i<4;i++){u32 a=ex_resolve(town(1),i);if(a&&!rt->save.runs[i].status){rt->save.runs[i].status=4;rt->save.runs[i].depart=rt->save.runs[i].due=now();}else if(!a&&rt->save.runs[i].status){memset(&rt->save.runs[i],0,sizeof(EXRun));rt->warning=1;}}}
static int exp_save_error(void){static const u16 title[]={0xc800,0xc7a5,0x20,0xc2e4,0xd328,0};static const u16 text[]={0xc800,0xc7a5,0xd558,0xc9c0,0x20,0xbabb,0xd588,0xc2b5,0xb2c8,0xb2e4,0x2e,0x20,0xae30,0xc874,0x20,0xc800,0xc7a5,0x20,0xd30c,0xc77c,0xc740,0x20,0xc720,0xc9c0,0xb418,0xc5c8,0xc2b5,0xb2c8,0xb2e4,0x2e,0x20,0xb514,0xc2a4,0xd06c,0x20,0xacf5,0xac04,0xacfc,0x20,0xd3f4,0xb354,0x20,0xc4f0,0xae30,0x20,0xad8c,0xd55c,0xc744,0x20,0xd655,0xc778,0xd55c,0x20,0xb4a4,0x20,0xb2e4,0xc2dc,0x20,0xc800,0xc7a5,0xd558,0xc138,0xc694,0x2e,0};u32 user=((F1)V(0x460060))(PTR("user32.dll")),p;if(!user)return 0;p=((F2)V(0x460100))(user,PTR("MessageBoxW"));if(!p)return 0;((F4)p)(MAIN_HWND,PTR(text),PTR(title),0x10);return 1;}
EXPORT u32 SC we_save(u32 slot){EXRuntime *rt=exp_get(1);if(!rt){exp_save_error();return 0;}if(es_save(slot,&rt->save,sizeof(rt->save)))return 1;rt->warning=exp_save_error()?0:2;return 0;}
EXPORT u32 SC we_test_ex_start(u32 mission,u32 ruin,u32 chief){return exp_start(0,mission,ruin,chief,0);}
EXPORT u32 SC we_test_ex_guardian(u32 ruin,u32 a){return exp_guard_start(0,ruin,a,0);}
static int exp_market_recipe(int model){
    for(int id=0;id<EX_RECIPE_COUNT;id++)if(EX_RECIPES[id].machine==(u32)model)return id;
    return -1;
}
static int exp_market_city(int model){
    switch(model){
      case 13:case 14:case 16:return 63;
      case 6:case 7:case 9:case 11:return 66;
      case 8:case 10:case 12:case 15:return 67;
      case 1:case 2:case 23:return 69;
      case 3:case 4:case 5:return 65;
      case 22:case 24:return 71;
      default:return 0;
    }
}
/* Match original city dealers plus one staffed regional counter per mercenary HQ. */
static int exp_market_listed(u32 city,u32 model){
    if(!city||city>=101||!model||model>24)return 0;
    int hq=exp_market_city(model);
    if(!hq)return 0;
    if(city==(u32)hq||(EX_DEALER_STOCK[city]&(1u<<model)))return 1;
    if(model==6&&(city==63||city==66||city==67))return 1;
    if(model==4&&(city==65||city==69||city==71))return 1;
    switch(hq){
        case 63:return city==53; /* 샤르데나 */
        case 65:return city==9;  /* 로제론 */
        case 66:return city==3;  /* 웰크 */
        case 67:return city==30; /* 에볼라쿰 */
        case 69:return city==26; /* 베른 */
        case 71:return city==57; /* 스터핀 */
    }
    return 0;
}
EXPORT u32 SC we_market_allowed(u32 t,u32 model){
    if(!t||!exp_market_listed(V(t+4),model))return 0;
    if(EX_ORIGINAL_STOCK[V(t+4)] & (1u<<model))return 1;
    if(starting_design(model))return 1;
    int id=exp_market_recipe(model);
    EXRuntime *rt=exp_get(1);
    return rt&&id>=0&&exp_design_available(&rt->save,id);
}
EXPORT void SC we_market_prune(u32 t,u32 shop){
    u32 head, node, count;
    if(!shop)return;
    head=V(shop+0x5c);count=V(shop+0x60);
    if(!head||count>10000)return;
    node=V(head);
    for(u32 i=0;i<count&&node&&node!=head;i++){
        u32 prev=V(node+4),next=V(node);
        if(!prev||!next||V(prev)!=node||V(next+4)!=node)return;
        if(!we_market_allowed(t,V(node+12))){
            V(prev)=next;V(next+4)=prev;V(shop+0x60)--;
            ((Release)0x4500e6)(node);
        }
        node=next;
    }
}
static int market_is_hq(u32 id){return id==63||id==65||id==66||id==67||id==69||id==71;}
static void shop_compare(u32 parent,int *ids,int count,int first,u32 t){
 u32 db=V(0x4880f0);if(!db||!V(db+4)||count<2){message(parent,"비교 가능한 다른 기체가 없습니다.");return;}
 int picks[EX_RECIPE_COUNT],n=0;
 for(int i=0;i<count;i++)if(ids[i]!=first)picks[n++]=ids[i];
 for(int base=0;;){
   const char *ops[5];int k=n-base>3?3:n-base;
   for(int i=0;i<k;i++)ops[i]=EX_RECIPES[picks[base+i]].name;
   ops[k]="다음 기체";ops[k+1]="닫기";
   int sel=scene_select(parent,87,ops,k+2);
   if(sel==k){base=base+k>=n?0:base+k;continue;}
   if(sel<0||sel>=k)return;
   int pair[]={first,picks[base+sel]};char buf[206],part[2][94];
   for(int j=0;j<2;j++){
     const EXRecipe *m=&EX_RECIPES[pair[j]];u32 id=m->machine;
     if(!id||id>V(db))return;
     u32 p=V(db+4)+(id-1)*0x1a8;if(V(p+4)!=id)return;
     u32 price=market_is_hq(V(t+4))?m->gold+m->gold/3u:EX_RETAIL_PRICE[id];
     FMT(part[j],"%s %d / HP %d 방어 %d 속도 %d",m->name,price,V(p+0x58),V(p+0x6c),V(p+0x88));
   }
   FMT(buf,"%s  /  %s",part[0],part[1]);scene_say(parent,87,"현지 기체 비교",buf);return;
 }
}
static void exp_capital_market(u32 parent,u32 t){
    EXRuntime *rt=exp_get(1);
    if(!rt||!t)return;
    int ids[EX_RECIPE_COUNT],count=0,selected=-1;
    for(int i=0;i<EX_RECIPE_COUNT;i++)
        if(exp_market_listed(V(t+4),EX_RECIPES[i].machine))ids[count++]=i;
    for(int base=0;base<count;base+=4){
        const char *rows[5];char labels[4][110];
        int n=count-base<4?count-base:4;
        for(int i=0;i<n;i++){
            int id=ids[base+i];rows[i]=labels[i];
            FMT(labels[i],"%s / %s",EX_RECIPES[id].name,we_market_allowed(t,EX_RECIPES[id].machine)?"판매 가능":"설계도 미발견");
        }
        rows[n]=base+n<count?"다음 기체":"닫기";
        int choice=scene_select(parent,ART_TRADE,rows,n+1);
        if(choice<0||choice>n)return;
        if(choice<n){selected=ids[base+choice];break;}
    }
    if(!count){message(parent,"이 도시는 기체를 취급하지 않습니다.");return;}
    if(selected<0)return;
    int id=selected;const EXRecipe *r=&EX_RECIPES[id];
    if(!we_market_allowed(t,r->machine)){message(parent,"파견/유적 장부에서 해당 설계도를 먼저 해금하세요.");return;}
    u32 price=market_is_hq(V(t+4))?r->gold+r->gold/3u:EX_RETAIL_PRICE[r->machine];
    char text[220];FMT(text,"%s / 가격 %d겔더. 구매 후 포룸 정비창으로 인계합니다.",r->name,price);
    scene_say(parent,ART_TRADE,"현지 전차/항공기 구매",text);
    const char *confirm[]={"구매","취소","성능 비교"};
    int pick;
    do {
        pick=scene_select(parent,ART_TRADE,confirm,3);
        if(pick==2)shop_compare(parent,ids,count,id,t);
    } while(pick==2);
    if(pick!=0)return;
    if(V(resource(0))<price){message(parent,"구매 자금이 부족합니다.");return;}
    if(((F2)A_GIVE_MACHINE)(town(1),r->machine)!=1){message(parent,"포룸 정비창에 기체를 인계하지 못했습니다.");return;}
    V(resource(0))-=price;
    message(parent,"구매한 기체를 포룸 정비창에 인계했습니다.");
}
static int city_ready(u32 t){
    return t&&world()&&!G(19)&&!V(0x4880e0)&&!expedition_battle_active()&&!(G(82)&AUTO_BUSY);
}
/* The same city snapshot supplies the building and shortcut menus. */
static void forum_dispatch(char *label,EXSave *s){
    int active=0,ready=0,people=0;
    for(int i=0;i<4;i++){
        if(!s->runs[i].status)continue;
        active++;
        ready+=s->runs[i].status==3;
        u32 a=ex_resolve(town(1),i);
        if(a&&V(a+0x1c)<=64)people+=V(a+0x1c);
    }
    if(ready)FMT(label,"해외 파견 / 정산 대기 %d팀",ready);
    else if(people)FMT(label,"해외 파견 %d/4 · %d명 / 유적",active,people);
    else FMT(label,"해외 파견 %d/4 / 유적",active);
}
static void forum_study(char *label,EXSave *s){
    unsigned left=((s->artifacts>>21)-now())&2047u;
    if((s->artifacts>>18)&7u)FMT(label,"추가 연구 / %d일 남음",left<1024u?left:0);
    else if(s->subject)FMT(label,"추가 연구 / 군사 %s%d일",s->prefs&PREF_CHAIN_STUDY?"자동 ":"",s->finish>now()?s->finish-now():0);
    else FMT(label,"추가 연구 지시");
}
static void forum_services(u32 parent,EXRuntime *rt);
EXPORT u32 SC we_forum_command(u32 parent){
    u32 t=ui_town(parent);
    if(!city_ready(t)||t!=town(1))return 0;
    EXRuntime *rt=exp_get(1);if(!rt)return 0;
    sync();G(82)|=AUTO_BUSY;
    command_menu(parent,rt);
    G(82)&=~AUTO_BUSY;
    return 1;
}
static void forum_journal(u32 parent){
    if(!router(parent)&&UI_JOURNAL)((F1)UI_JOURNAL)(parent);
}
EXPORT u32 SC we_building_services(u32 parent,u32 building){
    u32 t=ui_town(parent),kind;
    int group=-1,option;
    char study[60],dispatch[60];
    const char *research[]={"기존 연구 지시",study,"닫기"};
    const char *trade[]={"창고 관리","교역소 / 시세·화물·납품","닫기"};
    const char *expedition[]={"공항 관리",dispatch,"닫기"};
    char command[60];
    const char *office[]={"관청 업무","도시 업무 / F7","닫기",command,"의뢰와 작전 수첩 / F8"};
    if(!building||!city_ready(t))return 0;
    if(V(building+4)!=t||(*(u16 *)(building+8)!=1&&*(u16 *)(building+8)!=3))return 0;
    kind=V(building+0xc);
    if(kind==6)group=1;
    if(t==town(1)){
        if(kind==5||(kind>=7&&kind<=15)){
        EXRuntime *state=exp_get(1);if(!state)return 0;
        const char *choices[]={kind==5?"막사":kind<=9?"차량공장":kind<=12?"항공기공장":"병기창",
         kind==5?"훈련 예상 / 예약":kind<=12?"기체 생산 예약":"장비 생산 예약","닫기",
         kind<=9?"차체 생산 예약":kind<=12?"기체 부품 예약":"포탑 생산 예약","부품 예약 현황"};
        G(82)|=AUTO_BUSY;
        int choice=scene_select(parent,kind==5?ART_SCHOOL:ART_FACTORY,choices,kind==5?3:5);
        if(choice==1){
           if(kind==5)school_menu(parent,&state->save);
           else if(kind<=12)repeat_menu(parent,&state->save);
           else part_menu(parent,&state->save,t,4);
        }else if(choice==3&&kind!=5)part_menu(parent,&state->save,t,kind<=9?1:kind<=12?2:3);
        else if(choice==4&&kind!=5)part_queue_menu(parent,&state->save);
        G(82)&=~AUTO_BUSY;
        return choice!=0;
    }
    if(kind==19){
            EXRuntime *state=exp_get(1);
            if(!state)return 0;
            const char *repair[]={"기존 정비창","기체 강화","닫기","특수병기 제작 / F9"};
            G(82)|=AUTO_BUSY;
            int pick=scene_select(parent,ART_FACTORY,repair,4);
            if(pick==1)workshop(parent,&state->save);
            if(pick==3&&UI_WORKSHOP_CELL&&V(UI_WORKSHOP_CELL))((F1)V(UI_WORKSHOP_CELL))(parent);
            G(82)&=~AUTO_BUSY;
            return pick!=0;
        }
        if(kind==17||kind==18)group=0;
        else if(kind==20)group=2;
        else if(kind>=1&&kind<=3)group=3;
    }
    if(group<0)return 0;
    EXRuntime *rt=exp_get(1);if(!rt)return 0;
    sync();G(82)|=AUTO_BUSY;
    if(group==0)forum_study(study,&rt->save);
    if(group==2)forum_dispatch(dispatch,&rt->save);
    if(group==3){
 int held=soldier_count(&rt->save)+hero_count(&rt->save)+roaming_count(&rt->save);
        if(held)FMT(command,"지휘 본부 / F6 포로 %d명",held);
        else FMT(command,"지휘 본부 / F6");
    }
    option=scene_select(parent,group==0?ART_LAB:group==1?ART_COMMERCE:group==2?ART_AIRPORT:ART_OFFICE,group==0?research:group==1?trade:group==2?expedition:office,group==3?5:3);
    if(group==3){
        if(option==1)forum_services(parent,rt);
        if(option==3)command_menu(parent,rt);
        if(option==4)forum_journal(parent);
    }else if(option==1){
        if(group==0)exp_research(parent,rt);
        else if(group==1)commerce_menu(parent,&rt->save);
        else expedition_menu(parent);
    }
    G(82)&=~AUTO_BUSY;
    return option!=0;
}
static void forum_services(u32 parent,EXRuntime *rt){
    EXSave *s=&rt->save;
    char personnel[52],dispatch[60],study[60],trade[64],front[64];
    int moving=0,raids=0,hires=0;
    for(int i=0;i<6;i++)moving+=s->route[i]!=0;
    if(moving)FMT(trade,"교역소 / 납품 · 운행 %d팀",moving);
    else FMT(trade,"교역소 / 시세 · 조합 기체 납품");
    for(int i=8;i<10;i++){int x,y;raids+=foe_position(s,i,&x,&y);}
    for(int i=0;i<8;i++)hires+=company_hireable(s,i,1);
    if(hires)FMT(front,"전승 / 레이드 %d곳 · 주점 영입 %d명",raids,hires);
    else if(raids)FMT(front,"전승 / 레이드 %d곳 / 영입",raids);
    else FMT(front,"전승 / 레이드 / 영입");
    forum_dispatch(dispatch,s);
    forum_study(study,s);
    if(!((s->artifacts>>18)&7u)&&!s->subject)FMT(study,"추가 연구 / 교리·상업·군사");
    if(s->alert_city)FMT(personnel,"F6 지휘 본부 · %s %d일 남음",s->fallen?"탈환":"방어",s->alert_end>now()?s->alert_end-now():0);
    else if(s->fallen)FMT(personnel,"F6 지휘 본부 · 탈환 필요");
    else FMT(personnel,"F6 지휘 본부 · 포로 %d명",soldier_count(s)+hero_count(s)+roaming_count(s));
    const char *root[]={study,dispatch,trade,front,personnel};
    int option=scene_select(parent,ART_FORUM,root,5);
    if(option==0)exp_research(parent,rt);
    if(option==1)expedition_menu(parent);
    if(option==2)commerce_menu(parent,s);
    if(option==3){
        const char *choices[]={"전승 훈련",hires?"레이드 / 영지 / 주점 영입 가능":"레이드 / 영지 / 주점","지휘관 영입","닫기","F8 의뢰 / 공연 / 수첩"};
        int service=scene_select(parent,80,choices,5);
        if(service==0)legacy_office(parent,town(1),rt);
        if(service==1)raid_menu(parent,rt);
        if(service==2)officer_menu(parent,town(1));
        if(service==4)forum_journal(parent);
    }
    if(option==4)command_menu(parent,rt);
}
EXPORT u32 SC we_city_services(u32 parent){
    u32 t=ui_town(parent);
    if(!city_ready(t))return 0;
    EXRuntime *rt=exp_get(1);if(!rt)return 0;
    sync();G(82)|=AUTO_BUSY;
    if(t!=town(1)){
        const char *remote[]={"교역소 / 매입 · 매각","화물 장부 / 추천 경로","닫기","현지 전차/항공기 구매","레이드/영지/주점"};
        int option=scene_select(parent,ART_TRADE,remote,5);
        if(option==4)raid_menu(parent,rt);
        if(option==3)exp_capital_market(parent,t);

        if(option==0)commerce_menu(parent,&rt->save);
        else if(option==1)cargo_log(parent,&rt->save);
    }else forum_services(parent,rt);
    G(82)&=~AUTO_BUSY;
    return 1;
}
EXPORT u32 SC we_test_ex_bless(u32 ruin,u32 choice){return exp_bless(0,ruin,choice);}
EXPORT u32 SC we_test_ex_recipe(u32 id){return exp_recipe(0,id,0);}
EXPORT u32 SC we_test_ex_state(void){EXRuntime *rt=exp_get(1);return rt?PTR(&rt->save):0;}
