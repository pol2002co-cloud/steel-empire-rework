/* Former HQ militias leave by the same roads as trade columns. The entire
   itinerary is derived from dates. No world or battle pointer goes into a save. */
enum { BAND_IDLE, BAND_OUT, BAND_LOOT, BAND_RETURN, BAND_REST };
static const char *band_kind(int i){return i==4||i==5?"해적단":"산적단";}
static const char *band_name(int i){
 static const char *const names[]={"블랙파워","화이트저스","블랙크로우","아이언메이스","레이크데빌","볼라이트닝"};
 return names[i];
}
static int band_live(EXSave *s,int i){
 return i>=0&&i<6&&s->bands[i].stage>=BAND_OUT&&s->bands[i].stage<=BAND_RETURN&&
        !(s->prefs&PREF_NO_WAR)&&!(s->peace&(1u<<i));
}
/* Stock HQ AI assigns towns on recruitment. Once all nine slots are full,
   an unassigned patrol can roam indefinitely. Give one existing ground
   patrol a new order, leaving movement, interception and entry to the game. */
static u32 patrol_ready(u32 w,u32 base){
 u32 home=V(base+0x7c),idle=0;
 for(int j=0;j<100;j++){
    u32 actor=V(w+0xac+4*j);
    if(!actor)continue;
    if(V(actor+0x50)==base)return 0;
    u32 a=V(actor+0x808);
    if(!a||V(a+4)!=home||V(a)!=V(home+8)||V(a+8)||V(a+0x10)!=actor||
       !V(a+0x14)||V(a+0x14)>9||!V(a+0x1c)||V(a+0x18)>=2||
       !V(actor+0x14)||V(actor+12)==MARCH_ID||V(actor)!=0x4619e8)continue;
    if(V(actor+0x50))return 0;
    if(!idle)idle=actor;
 }
 return idle;
}
static int patrol_destination(EXSave *s,u32 w,u32 dest){
 u32 t=V(dest+0x7c),id=V(t+4);
 int i=realm_index(id);
 if(i<0||i==4||id==realms[i].capital||nation_script(i)||
    country(t)!=i+2||(V(t+0x10)&3)||(s->guards[0][i]&NS_RULE)||
    s->militia[id]||s->alert_city==id||s->fallen==id)return 0;
 for(int j=0;j<15;j++)if(V(t+0x50654+4*j))return 0;
 for(int j=0;j<100;j++){
    u32 actor=V(w+0xac+4*j);
    if(actor&&V(actor+0x50)==dest)return 0;
 }
 /* Same pending-siege check as native arrival. */
 return ((T1)0x448450)(V(0x48d394),id);
}
static void patrol_monthly(EXSave *s){
 u32 w=world(),quests=V(0x48d394);
 if(!w||!quests||!V(quests+4)||G(94)!=0x43504e31u||G(81)||(G(82)&3)||
    s->raid_fighting||s->war||(s->prefs&PREF_NO_WAR))return;
 for(int k=0;k<6;k++){
    int i=(k+s->guard_month)%6;
    if(((s->peace|G(96))&(1u<<i))||band_live(s,i)||s->invader==i+1)continue;
    u32 base=town_actor(raid_homes[i]),home=base?V(base+0x7c):0;
    if(!home||!V(home+0xa0)||!(V(home+0x10)&1)||V(home+8)!=raid_homes[i]-51||
       defense_garrison(home))continue;
    u32 actor=patrol_ready(w,base),target=0;
    if(!actor)continue;
    int closest=10000;
    for(int j=0;j<100;j++){
       u32 dest=V(w+0x23c+4*j);
       if(!dest||!V(dest+0x7c))continue;
       int d=dist(actor,dest);
       if(d<closest&&patrol_destination(s,w,dest)){closest=d;target=dest;}
    }
    if(target)((T1)0x4200a0)(actor,target);
 }
}
static void band_signal(EXSave *s,int i,u32 news){
 s->band_news=(s->band_news&~(15u<<(4*i)))|(news<<(4*i));
}
static u32 band_city(EXSave *s,int i){
 u32 base=town_actor(raid_homes[i]),best=0;
 if(!base)return 0;
 int score=9999;
 for(int j=2;j<=62;j++){
   u32 target=town_actor(j);
   if(!target||s->fallen==(u32)j||!open_district(j))continue;
   int cost=dist(base,target)+s->militia[j]*3;
   for(int k=0;k<6;k++)if(k!=i&&band_live(s,k)&&s->bands[k].city==(u32)j)cost+=20;
   if(cost<score){score=cost;best=j;}
 }
 return best;
}
static int band_army(u32 t){
 return defense_garrison(t)!=0;
}
static void band_rest(EXSave *s,int i,u32 report,u32 days){
 s->bands[i].stage=BAND_REST;s->bands[i].due=now()+days;
 band_signal(s,i,report);
}
static void band_assault(EXSave *s,int i){
 /* Never disband, teleport or capture the player's live formations. */
 u32 home=raid_homes[i],rank=s->guard[i];
 if(!(G(96)&(1u<<i))){band_rest(s,i,0,10);return;}
 if(band_army(town(home))||(rank&&exp_random(s)%100<25+rank*22+(available_governor(s->governor[i])?12:0))){
   band_rest(s,i,4,38);
 }else if(rank>1){
   --s->guard[i];band_rest(s,i,5,32);
 }else{
   s->guard[i]=s->governor[i]=0;
   G(96)&=~(1u<<i);
   s->siege[i]=1;
   band_rest(s,i,6,25);
 }
 defense_note(s,home,DEF_HOME,i+1,G(96)&(1u<<i)?DEF_WON:DEF_FELL,rank,s->guard[i],0);
}
EXPORT void SC we_remnant_tick(EXSave *s){
 if(!s||G(94)!=0x43504e31u||G(81)||(G(82)&3)||s->raid_fighting||s->band_fight)return;
 u32 day=now();
 for(int i=0;i<6;i++){
   struct Band *b=&s->bands[i];
   if((s->prefs&PREF_NO_WAR)||(s->peace&(1u<<i))){
     if(b->stage){memset(b,0,sizeof(*b));band_signal(s,i,0);}
     continue;
   }
   if(b->stage==BAND_IDLE){
     if(!(G(96)&(1u<<i))||!town(raid_homes[i]))continue;
     b->stage=BAND_REST;b->due=day+5+i*3;
   }
   if(day<b->due)continue;
   if(b->stage==BAND_REST){
     if(!(G(96)&(1u<<i))){memset(b,0,sizeof(*b));continue;}
     u32 city=band_city(s,i);
     if(!city){b->due=day+7;continue;}
     b->city=city;b->stage=BAND_OUT;b->due=day+8;
   }else if(b->stage==BAND_OUT){
     b->stage=BAND_LOOT;b->due=day+3;
     band_signal(s,i,1);
   }else if(b->stage==BAND_LOOT){
     u32 c=b->city,cash=V(resource(0));
     int loot=open_district(c)&&!band_army(town(c))&&s->militia[c]<2;
     if(loot&&cash){u32 lost=cash/25;if(lost>20000)lost=20000;V(resource(0))-=lost;}
     defense_note(s,c,DEF_LOOT,i+1,loot?0:DEF_WON,s->militia[c],s->militia[c],cash-V(resource(0)));
     b->stage=BAND_RETURN;b->due=day+8;
     band_signal(s,i,loot?2:3);
   }else if(b->stage==BAND_RETURN){
     if(town(raid_homes[i]))band_assault(s,i);
     else band_rest(s,i,0,10);
   }
 }
}
EXPORT int SC we_remnant_position(EXSave *s,int i,int *x,int *y){
 if(!s||!x||!y||!band_live(s,i))return 0;
 struct Band *b=&s->bands[i];
 u32 src=raid_homes[i],a=town_actor(src),d=town_actor(b->city);
 if(!a||!d||b->city<2||b->city>62)return 0;
 const int total=8*24*16;
 int remain=b->due>now()?(int)(b->due*24-V(0x48d388))*16-(road_tick()>>4):0;
 if(remain<0)remain=0;if(remain>total)remain=total;
 int returning=b->stage==BAND_RETURN;
 int t=returning?remain:b->stage==BAND_LOOT?total:total-remain;
 int dir=road_travel(src,b->city,a,d,t,total,0,x,y);
 return returning?-dir:dir;
}
static int remnant_status(EXSave *s,int i,char *text){
 text[0]=0;
 if(!band_live(s,i))return 0;
 struct Band *b=&s->bands[i];
 FMT(text,"%s / %s %s %d일",band_kind(i),town_name(b->stage==BAND_RETURN?raid_homes[i]:b->city),
     b->stage==BAND_OUT?"접근":b->stage==BAND_LOOT?"약탈":"급습",b->due>now()?b->due-now():0);
 return b->stage==BAND_RETURN?2:1;
}
static void remnant_end(EXRuntime *rt,u32 result){
 EXSave *s=&rt->save;int i=s->band_fight-1;s->band_fight=0;
 if(i<0||i>=6)return;
 int home=s->bands[i].stage==BAND_RETURN;
 u32 city=home?raid_homes[i]:s->bands[i].city;
 if(home||(city>=2&&city<=62)){
   u32 rank=home?s->guard[i]:s->militia[city];
   defense_note(s,city,DEF_INTERCEPT,i+1,result==3?DEF_WON:0,rank,rank,0);
 }
 if(result==3){band_rest(s,i,7,60);bank_reward(s,80000);}
 else {band_signal(s,i,8);if(s->bands[i].due<=now())s->bands[i].due=now()+1;}
}
static int remnant_present(u32 parent,EXRuntime *rt){
 EXSave *s=&rt->save;
 static const char *const msg[]={"","주변 도시 약탈까지 3일. 현지 군단 또는 수비 2단계로 보호하세요.",
   "약탈로 보유금의 4% 이내, 최대 2만 겔더 손실. 8일 뒤 옛 본거지를 급습합니다.",
   "주변 도시 피해 없음. 8일 뒤 옛 본거지를 급습합니다.",
   "본거지 방어 성공. 잔당이 흩어졌습니다.","급습을 막았지만 본거지 수비대가 한 단계 약해졌습니다.",
   "잔당이 옛 본거지를 탈환했습니다. 다시 공략하면 성문 돌파부터 시작합니다.",
   "잔당 소탕 성공. 포상금 8만 겔더, 60일 동안 재집결하지 않습니다.",
   "소탕 실패. 기한 전 다시 요격하거나 목표에 전투군단을 배치하세요."};
 for(int i=0;i<6;i++){
   u32 n=(s->band_news>>(4*i))&15;if(!n)continue;
   band_signal(s,i,0);if(n>=sizeof(msg)/sizeof(msg[0]))continue;
   char line[240];FMT(line,"%s %s / %s 방면 / %s  F6 방어 상황",band_name(i),band_kind(i),
      town_name(n==1?s->bands[i].city:raid_homes[i]),msg[n]);
   scene_say(parent,81,"잔당 작전 보고",line);return 1;
 }
 return 0;
}
static void remnant_contact(u32 parent,EXRuntime *rt,int i){
 EXSave *s=&rt->save;int x,y;
 if(!we_remnant_position(s,i,&x,&y))return;
 struct Band *b=s->bands+i;
 u32 site=b->stage==BAND_RETURN?raid_homes[i]:b->city,t=town(site);
 u32 field=field_interceptor(x,y);
 char title[64],status[80],line[240];
 remnant_status(s,i,status);
 FMT(title,"%s 잔당",band_name(i));
 FMT(line,"%s / %s 수비 %d단계 / %s. 길목 2칸 내 전투군단으로 요격하거나 목표 도시에서 출격하세요.",
   status,town_name(site),b->stage==BAND_RETURN?s->guard[i]:s->militia[site],band_army(t)?"주둔군 대기":"주둔군 없음");
 scene_say(parent,81,title,line);
 const char *rows[]={field?"길목에서 요격":"길목 요격 / 근처 군단 필요",
    band_army(t)?"목표 주둔군 출격":"목표 주둔군 없음","닫기"};
 int k=scene_select(parent,81,rows,3);
 if(k<0||k>=2)return;
 u32 a=k?choose_army(parent,t,-2):field;
 if(!army_ok(a)||V(a+0x18)>=3){if(!k)message(parent,"지도에서 잔당 가까이 이동한 뒤 다시 선택하세요.");return;}
 if(!combat_ready()||!we_remnant_position(s,i,&x,&y)||(k?V(a+8)!=t:field_interceptor(x,y)!=a))return;
 static const unsigned char profiles[]={27,25,24,26,28,27};
 static const unsigned char levels[]={88,55,38,65,80,74};
 s->band_fight=i+1;rt->raid_battle=s->raid_fighting=1;
 if(!((F2)A_BATTLE)(a,profiles[i]*256+levels[i])){
   s->band_fight=rt->raid_battle=s->raid_fighting=0;
   message(parent,"전투 준비 실패. 요격 기회는 유지됩니다.");
 }
}
static void remnant_menu(u32 parent,EXRuntime *rt){
 int ids[6],n=0;
 for(int i=0;i<6;i++)if(band_live(&rt->save,i))ids[n++]=i;
 if(!n){message(parent,"현재 활동 중인 잔당이 없습니다.");return;}
 for(int base=0;;){
   char line[3][120],status[80];const char *opts[5];
   int count=n-base>3?3:n-base;
   for(int j=0;j<count;j++){
     int i=ids[base+j];remnant_status(&rt->save,i,status);
     FMT(line[j],"%s / %s",band_name(i),status);opts[j]=line[j];
   }
   opts[count]=n>3?"다른 잔당":"돌아가기";opts[count+1]="닫기";
   int k=scene_select(parent,81,opts,count+1+(n>3));
   if(k==count&&n>3){base=base?0:3;continue;}
   if(k>=0&&k<count)remnant_contact(parent,rt,ids[base+k]);
   return;
 }
}
