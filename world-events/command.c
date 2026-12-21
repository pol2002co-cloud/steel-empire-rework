/* Extended commands. All persistent identifiers are checked by exp_valid.
   Never save actor pointers, generated party data or renderer handles. */
#define PREF_SNAP 1u
#define PREF_NO_WAR 2u
#define PREF_NO_OFFER 4u
#define PREF_NO_GROWTH 8u
#define PREF_NO_AUTO 16u
#define PREF_NO_ROAM 32u
static void records_tick(u32 parent){
 if(!parent||V(parent)!=0x461954||G(19)||G(81)||(G(82)&(AUTO_BUSY|3))||V(0x4880e0)||!MAIN_HWND)return;
 EXRuntime *rt=exp_get(0);if(!rt||rt->warning||rt->reserve_board)return;
 EXSave *s=&rt->save;
 if(!(s->prefs&PREF_SNAP)||now()<s->nextsave||rt->raid_battle||rt->axeros_battle)return;
 u32 cursor=s->backup;char buf[48];FMT(buf,"ReworkAuto%d.Sav",cursor+1);
 s->nextsave=now()+7;s->backup=(cursor+1)%5;
 if(!es_target(0,s,sizeof(*s),buf)){s->nextsave=now()+1;s->backup=cursor;s->alerts|=1;}
}
EXPORT u32 SC we_auto_disabled(void){
 EXRuntime *rt=MAIN_HWND&&world()?exp_get(0):0;
 return rt&&(rt->save.prefs&PREF_NO_AUTO);
}
/* Expected gains are (sides + 1)/2 per level. Never reduce an existing
   result, and stop at the new job mean instead of stacking promotions. */
EXPORT void SC we_promote(u32 p,u32 dst){
 if(!p||!dst||!V(0x4880e8)||!V(V(0x4880e8)+4))return;
 u32 from=V(p+0x38),to=V(dst+0x38),level=V(p+0x48);
 if(!from||from>7||to<2||to>7||level<15||level>99||V(V(0x4880e8))<to)return;
 EXRuntime *rt=MAIN_HWND&&world()?exp_get(0):0;
 if(rt&&(rt->save.prefs&PREF_NO_GROWTH))return;
 u32 db=V(V(0x4880e8)+4),base=db+(to-1)*0x4e4;
 if(V(base+0x38)!=to)return;
 const u32 stat[]={0x58,0x60,0x64,0x6c,0x70};
 for(int j=0;j<5;j++){
    u32 newDie=V(0x460c80+to*24+j*4),oldDie=V(0x460c80+from*24+j*4);
    if(newDie<=oldDie||newDie>20)continue;
    u32 limit=V(base+stat[j])+(level-1)*(newDie+1)/2,was=V(p+stat[j]);
    u32 gain=(level-1)*(newDie-oldDie)/2;
    if(limit<=was||limit>10000)continue;
    if(gain>limit-was)gain=limit-was;
    V(p+stat[j])=was+gain;
    if(j==0||j==3)V(p+stat[j]-4)+=gain;
 }
}
static u32 route_pick(EXSave *s,int i){
 u32 *route=s->trips[i];int n=0;
 while(n<4&&route[n])n++;
 for(int j=0;j<n;j++){
    u32 c=route[0];for(int k=1;k<n;k++)route[k-1]=route[k];route[n-1]=c;
    if(c!=s->route[i]&&open_district(c))return c;
 }
 return 0;
}
static void route_plan(u32 parent,EXSave *s,int i){
 char msg[220];u32 *trip=s->trips[i];int n=0;while(n<4&&trip[n])n++;
 FMT(msg,"예약 %s / 노선 %d/4 / %s · %s · %s · %s",s->origin[i]>>8?town_name(s->origin[i]>>8):"없음",n,
 trip[0]?town_name(trip[0]):"-",trip[1]?town_name(trip[1]):"-",trip[2]?town_name(trip[2]):"-",trip[3]?town_name(trip[3]):"-");
 scene_say(parent,116+i/3,route_names[i],msg);
 const char *opts[]={"반복 경유지 추가","마지막 경유지 삭제","한 구간 예약 취소","자동 순회로 초기화","닫기"};
 int k=scene_select(parent,116+i/3,opts,5);
 if(k==0){
    if(n>=4){message(parent,"최대 네 곳까지 지정할 수 있습니다.");return;}
    int city=next_stop(parent,i,n?trip[n-1]:0);if(!city)return;
    for(int j=0;j<n;j++)if(trip[j]==(u32)city){message(parent,"이미 등록한 경유지입니다.");return;}
    trip[n]=city;message(parent,"경유지를 등록했습니다. 한 구간 예약을 먼저 적용하고 위험한 도시는 건너뜁니다.");
 }else if(k==1&&n)trip[n-1]=0;
 else if(k==2||k==3){s->origin[i]&=255;if(k==3)memset(trip,0,16);}
}
static int edit_guard(u32 parent,unsigned char *plan){
 for(int base=0;;){
   char names[3][62];const char *opts[5];int count=31-base>3?3:31-base;
   for(int j=0;j<count;j++){
     int i=base+j;FMT(names[j],"%d. %s%s",i+1,i?"":"지휘관 / ",legacy_jobs[guard_job(plan,i)]);opts[j]=names[j];
   }
   opts[count]="다음 대원";opts[count+1]="저장 / 일괄 / 취소";
   int roles[3];for(int j=0;j<count;j++)roles[j]=guard_job(plan,base+j);
   int pick=roster_jobs(parent,82,opts,count+2,roles,count,"수비대 편성 / 지휘관과 대원");
   if(pick<0)return 0;
   if(pick==count){base=base+count>=31?0:base+count;continue;}
   int all=0;
   if(pick==count+1){
     const char *a[]={"저장 / 10만 엘더","전원 일괄 변경","처음으로","편집 취소"};
     int k=scene_select(parent,82,a,4);
     if(k==0)return 1;
     if(k==2){base=0;continue;}
     if(k!=1)return 0;
     all=1;
   }else if(pick>=count)return 0;
   for(int start=1;;){
     const char *jobs[5];int n=start==7?1:3;
     for(int i=0;i<n;i++)jobs[i]=legacy_jobs[start+i];
     jobs[n]="다음 병과";jobs[n+1]="돌아가기";
     int roles2[3]={start,start+1,start+2};
     int k=roster_jobs(parent,82,jobs,n+2,roles2,n,all?"수비대 전체 병과":base+pick?"수비대 대원 선택":"수비대 군단장 선택");
     if(k==n){start=start==7?1:start+3;continue;}
     if(k<0||k>=n)break;
     for(int i=0;i<31;i++)if(all||i==base+pick){
       int sh=4*(i&1);plan[i/2]=(plan[i/2]&~(15<<sh))|((start+k)<<sh);
     }
     break;
   }
 }
}
static void guard_plan(u32 parent,EXSave *s,u32 c){
 const char *names[]={"지역 보병 31명","보병 80명","항공 9기","기갑 7대 / 보병 18명","31명 직접 편성"};
 char text[150];FMT(text,"현재 %s / 편성 변경 10만 엘더 / 긴급 방어전에서 직접 지휘할 때 적용됩니다.",names[s->tactics[c]]);
 scene_say(parent,82,town_name(c),text);
 int mode=scene_select(parent,82,names,5);
 if(mode<0||mode>4||(mode==s->tactics[c]&&mode!=4))return;
 unsigned char draft[16];memcpy(draft,s->guards[c],16);
 if(mode==4){
    if(!edit_guard(parent,draft))return;
    if(s->tactics[c]==4){
      int same=1;for(int j=0;j<31;j++)if(guard_job(draft,j)!=guard_job(s->guards[c],j))same=0;
      if(same){message(parent,"변경 사항이 없습니다.");return;}
    }
 }
 if(V(resource(0))<100000){message(parent,"편성 비용이 부족합니다.");return;}
 V(resource(0))-=100000;s->tactics[c]=mode;
 if(mode==4)memcpy(s->guards[c],draft,16);
}
/* Write at settlement only. Reading reports or loading a slot never settles
   an event. Two rows per destination, newest first, no saved pointers. */
enum { DEF_RAID=1, DEF_RETAKE, DEF_LOOT, DEF_HOME, DEF_INTERCEPT };
enum { DEF_WON=1, DEF_UNIT=2, DEF_FELL=4, DEF_EXPIRED=8 };
static u32 defense_garrison(u32 t){
    for(int j=0;t&&j<15;j++){
        u32 a=V(t+0x50654+4*j);
        if(army_ok(a)&&V(a+8)==t&&V(a+0x18)<3)return a;
    }
    return 0;
}
static void defense_note(EXSave *s,u32 city,int kind,u32 foe,int flags,u32 before,u32 after,u32 loss){
    if(city<2||city>71)return;
    struct DefenseEntry *d=s->defense[city];
    u32 a=defense_garrison(town(city)),unit=a?V(a+0x14):0;
    d[1]=d[0];
    d->day=now();d->loss=loss;
    d->foe=foe;d->kind=kind;
    d->levels=before|(after<<2)|(unit<=9?unit<<4:0);
    d->flags=flags|(a?DEF_UNIT:0);
}
static void district_auto_defense(EXSave *s,u32 city){
    u32 rank=s->militia[city];
    if(exp_random(s)%100>=35+15*rank&&rank)s->militia[city]--;
    defense_note(s,city,DEF_RAID,0,DEF_EXPIRED|(rank==s->militia[city]?DEF_WON:0),rank,s->militia[city],0);
}
static void district_defeat(EXSave *s,u32 city){
    u32 rank=s->militia[city];
    if(rank)s->militia[city]--;
    defense_note(s,city,DEF_RAID,0,0,rank,s->militia[city],0);
}
static void invasion_control(EXSave *s){
 if(!s->former||!s->invader||s->invader>6||s->fallen<2||s->fallen>62)return;
 u32 t=town(s->fallen),owner=raid_homes[s->invader-1]-51;
 if(!t||(V(t+8)!=s->former&&V(t+8)!=owner))return;
 V(t+8)=owner;V(t+0x10)|=1;
}
static void strategic_win(EXSave *s){
    if(s->alert_city&&s->alert_city<=62){
        u32 rank=s->militia[s->alert_city];
        defense_note(s,s->alert_city,s->fallen==s->alert_city?DEF_RETAKE:DEF_RAID,s->invader,DEF_WON,rank,rank,0);
    }
 if(!s->invader||s->invader>6)return;
 if(s->fallen==s->alert_city&&s->fallen){
   u32 t=town(s->fallen);
   if(t&&s->former&&V(t+8)==raid_homes[s->invader-1]-51){
     V(t+8)=s->former;V(t+0x10)&=~1u;
   }
   s->former=0;s->fallen=0;
 }
 bank_reward(s,250000);s->invader=0;s->frontday=now()+30;s->alerts|=2;
}
static void loss_city(EXSave *s){
 if(!s->alert_city)return;
    u32 rank=s->militia[s->alert_city];
    defense_note(s,s->alert_city,s->fallen==s->alert_city?DEF_RETAKE:DEF_RAID,
                 s->invader,DEF_FELL|(s->defense_battle?0:DEF_EXPIRED),rank,rank,0);
 if(!s->fallen&&s->invader&&s->invader<=6&&open_district(s->alert_city))
   s->former=country(town(s->alert_city));
 s->fallen=s->alert_city;s->alert_city=0;s->alerts|=4;
 invasion_control(s);
}
static int school_allowed(u32 t,int job){
 return SCHOOL_ALLOWED && t && ((F2)SCHOOL_ALLOWED)(t,job);
}
static int school_level(u32 t,int job){
 u32 lead=V(t+0xf4);int lv=lead?(V(lead+0x38)==(u32)job?6:3):1;
 if(lead&&V(lead+0x48)>1)lv+=(V(lead+0x48)-1)/3;
 if(((T2)0x437880)(t,16,0))lv+=3;
 if(((T2)0x437880)(t,24,0))lv++;
 if(((T2)0x437880)(t,3,0))lv++;
 return lv>30?30:lv;
}
static int add_reserve(u32 t,u32 job,u32 lv,u32 cost){
 u32 h=V(t+0x50a58),m=V(0x4880e8);
 if(!h||!V(h+4)||V(V(h+4))!=h||V(t+0x50a5c)>=500||!m||!V(m+4)||V(m)<job)return 0;
 if(!job||job>13||!lv||lv>99||V(resource(0))<cost)return 0;
 u32 node=((Allocate)0x450452)(12);if(!node)return 0;
 u32 p=((T2)0x414ed0)(m,job,lv);
 if(!p){((Release)0x4500e6)(node);return 0;}
 u32 tail=V(h+4);V(node)=h;V(node+4)=tail;V(node+8)=p;V(tail)=node;V(h+4)=node;V(t+0x50a5c)++;
 V(p+8)=1;V(p+0x10)=V(p+0x14)=0;V(resource(0))-=cost;return 1;
}
static int enroll(u32 t,u32 job){
 return school_allowed(t,job)&&add_reserve(t,job,school_level(t,job),20000);
}
static int soldier_count(EXSave *s){
 int held=0;
 for(int f=0;f<6;f++)if(s->captive[f][0]){
   held++;for(int j=0;j<80&&s->stockade[f][j][0];j++)held++;
 }
 return held;
}
static void captives(u32 parent,EXSave *s){
 int list[6],n=0;
 for(int i=0;i<6;i++)if(s->captive[i][0])list[n++]=i;
 if(!n){message(parent,"협상 가능한 일반 포로가 없습니다.");return;}
 for(int b=0;;){
   int count=n-b>3?3:n-b;char line[3][96];const char *opts[5];
   for(int j=0;j<count;j++){
      int i=list[b+j];int total=1;while(total<=80&&s->stockade[i][total-1][0])total++;
   FMT(line[j],"%s %d명 / %s Lv%d",town_name(raid_homes[i]),total,legacy_jobs[s->captive[i][0]],s->captive[i][1]);opts[j]=line[j];
   }
   opts[count]=n>3?"다음 명단":"닫기";opts[count+1]="닫기";
   int k=scene_select(parent,88,opts,count+1+(n>3));
   if(n>3&&k==count){b=b+count>=n?0:b+count;continue;}
   if(k<0||k>=count)return;
   int i=list[b+k],lv=s->captive[i][1];char cost[64];
   u32 funds=V(resource(0)),fee=lv*2000;
   if(funds<fee)FMT(cost,"계약금 %d겔더 부족",fee-funds);
   else FMT(cost,"영입 %d / 잔액 %d",fee,funds-fee);
   const char *action[]={cost,"석방","보류"};
   int pick=scene_select(parent,88,action,3);
   if(pick==0){
     if(funds<fee){message(parent,"자금을 마련한 뒤 다시 협상하세요. 포로는 유지됩니다.");return;}
     u32 t=town(1);
     if(!t||!add_reserve(t,s->captive[i][0],lv,lv*2000)){message(parent,"자금 또는 포룸 대기 명단을 확인하세요.");return;}
     message(parent,"포룸 대기 명단에 합류했습니다.");
   }
   if(pick==0||pick==1){
   unsigned char *prev=s->captive[i];
   for(int j=0;j<80;j++){
     unsigned char *q=s->stockade[i][j];
     prev[0]=q[0];prev[1]=q[1];prev=q;
     if(!q[0])break;
   }
   prev[0]=prev[1]=0;
  }
   return;
 }

}
static void encounters(EXSave *s){
 u32 seen=0;
 if(!(s->prefs&PREF_NO_ROAM))for(int i=0;i<8;i++){
    if((s->contracts&(1u<<i))||s->recruit_until[i]>now())continue;
    u32 field=patrol_contact(i);
    if(field&&!caravan_loaded(s,field)&&s->road_seen[i]!=now()/30+1){
   s->road_seen[i]=now()/30+1;s->alerts|=1u<<(16+i);
 }
 u32 t=town(company_site(i));if(!t)continue;
    for(int k=0;k<15;k++){
      u32 a=V(t+0x50654+k*4);
      if(army_ok(a)&&V(a+8)==t&&V(a+0x18)<3){seen|=1u<<i;break;}
    }
 }
 s->alerts=(s->alerts&0xffff00ffu)|((((s->alerts>>8)&seen)|(seen&~s->lastvisit))<<8);
 s->lastvisit=seen;
}
static int command_news(u32 parent,EXSave *s){
 for(int k=0;k<8;k++)if(s->alerts&(1u<<(16+k))){
    s->alerts&=~(1u<<(16+k));
    if((s->prefs&PREF_NO_ROAM)||(s->contracts&(1u<<k))||s->recruit_until[k]>now())continue;
    u32 a=patrol_contact(k);if(!a||caravan_loaded(s,a))continue;
    char line[128];FMT(line,"제%d군단이 이동 중 적과 조우했습니다. 예상 보상 %d 엘더",V(a+0x14),companies[k].reward/((s->defeated>>k&1)?2:1));
    scene_say(parent,48+k,EX_RAIDS[11+k].name,line);
    const char *opts[]={"교전","지나가기"};
    if(scene_select(parent,ART_GARRISON,opts,2)==0&&patrol_contact(k)==a)patrol_start(parent,exp_get(0),k,a);
    return 1;
 }
 if(s->alerts&128){
    s->alerts&=~128u;
    EXRuntime *r=exp_get(0);
    if(r&&(r->prison_news||r->prison_full)&&hero_count(s)){
        scene_say(parent,88,"영웅 포로",r&&r->prison_full?"포로 7명 수용 중. 초과 인원은 석방했습니다. 지휘 본부에서 협상하세요.":"고유 영웅을 포획했습니다. 포룸 지휘 본부의 인사에서 영입하거나 석방하세요.");
        r->prison_news=r->prison_full=0;
        return 1;
    }
    for(int k=0;k<6;k++)if(s->captive[k][0]){scene_say(parent,88,"포로 협상","포룸 지휘 본부 / 인사 / 포로에서 영입하거나 석방하세요.");return 1;}
 }
 if(s->alerts&1){s->alerts&=~1;message(parent,"자동 저장 실패 / 수동 저장을 확인하세요.");return 1;}
 if(s->alerts&2){s->alerts&=~2;scene_say(parent,82,"거점 확보","수비대의 지배권을 확보했습니다. 전선 보상 25만 엘더.");return 1;}
 if(s->alerts&(1u<<24)){s->alerts&=~(1u<<24);message(parent,"포로 수용 한도는 세력별 81명입니다. 초과 인원은 석방했습니다.");return 1;}
 if(s->alerts&4){s->alerts&=~4;if(s->fallen){scene_say(parent,81,town_name(s->fallen),"거점 함락 / 현지 수입 중지. 포룸 지휘 본부에서 탈환하세요.");return 1;}}
 if(s->alerts&16){s->alerts&=~16;scene_say(parent,64,"훈련 완료","예약한 병력이 포룸 대기 명단에 합류했습니다.");return 1;}
 if(s->alerts&64){s->alerts&=~64;if(s->alert_city){scene_say(parent,82,town_name(s->alert_city),"연합군 침공 / 긴급 방어 요청");return 1;}}
 for(int i=0;i<8;i++)if(s->alerts&(256u<<i)){
    s->alerts&=~(256u<<i);
    if((s->prefs&PREF_NO_ROAM)||(s->contracts&(1u<<i))||s->recruit_until[i]>now())continue;
    char line[130];FMT(line,"%s 부근에서 조우 / 지도에서 적 부대 클릭 / 보상 %d 엘더",town_name(company_site(i)),companies[i].reward/((s->defeated&(1u<<i))?2:1));
    scene_say(parent,48+i,EX_RAIDS[11+i].name,line);return 1;
 }
 return 0;
}
static void queue_next(EXSave *s,int q){
 unsigned char (*p)[2]=s->pending[q];
 if(q){s->factory=p[0][0];s->repeat=p[0][1];s->alerts&=~32u;}
 else {s->school=p[0][0];s->students=p[0][1];s->graduate=s->school?now()+7:0;s->alerts&=~8u;}
 for(int j=0;j<2;j++){p[j][0]=p[j+1][0];p[j][1]=p[j+1][1];}
 p[2][0]=p[2][1]=0;
}
static int add_order(EXSave *s,int q,int id,int count){
 if(!count||!id)return 0;
 if(q&&!s->factory){s->factory=id;s->repeat=count;s->alerts&=~32u;return 1;}
 if(!q&&!s->school){s->school=id;s->students=count;s->graduate=now()+7;s->alerts&=~24u;return 1;}
 for(int k=0;k<3;k++)if(!s->pending[q][k][0]){
   s->pending[q][k][0]=id;s->pending[q][k][1]=count;return 1;
 }
 return 0;
}
static int list_orders(u32 parent,EXSave *s,int q){
 int id=q?s->factory:s->school,amount=q?s->repeat:s->students;
 if(!id)return 1;
 int art=q?87:64;
 unsigned char (*p)[2]=s->pending[q];char line[180];
 int count=0;while(count<3&&p[count][0])count++;
 FMT(line,"%s × %d / %s / 예약 %d/4",q?EX_RECIPES[id-1].name:legacy_jobs[id],amount,
 (s->alerts&(q?32:8))?"시설·자원 확인":"순서대로 진행",count+1);
 scene_say(parent,art,q?"생산 대기열":"훈련 대기열",line);
 const char *opt[]={"계속 진행","첫 예약 취소","다른 예약 추가","대기 목록 / 취소","닫기"};
 int a=scene_select(parent,art,opt,5);
 if(a==1){queue_next(s,q);return 0;}
 if(a==2){if(count<3)return 1;message(parent,"최대 4건까지 등록됩니다.");}
 if(a==3){
   if(!count){message(parent,"추가 대기 중인 예약이 없습니다.");return 0;}
   const char *items[4];char lines[3][84];
   for(int i=0;i<count;i++){
     int key=p[i][0];FMT(lines[i],"%d. %s × %d",i+2,q?EX_RECIPES[key-1].name:legacy_jobs[key],p[i][1]);items[i]=lines[i];
   }
   items[count]="닫기";int j=scene_select(parent,art,items,count+1);
   if(j<0||j>=count)return 0;
   const char *act[]={"유지","이 예약 취소","대기 맨 앞으로"};
   int pick=scene_select(parent,art,act,3);
   if(pick==1){for(int i=j;i<2;i++){p[i][0]=p[i+1][0];p[i][1]=p[i+1][1];}p[2][0]=p[2][1]=0;}
   if(pick==2){int key=p[j][0],num=p[j][1];for(int i=j;i>0;i--){p[i][0]=p[i-1][0];p[i][1]=p[i-1][1];}p[0][0]=key;p[0][1]=num;}
 }
 return 0;
}
/* Parts are catalogued and started by the same methods used by the original
   four production lists. No duration, money or inventory writes here. */
static const char *part_title[]={"","차량 차체","항공기 기체","포탑","개인 장비"};
static u32 part_row(int type,int id){
 if(type<1||type>4||id<1||id>255)return 0;
 u32 db=V(type<3?0x4880e4:type==3?0x4883d0:0x4880ec);
 if(!db||!V(db+4)||V(db)<(u32)id)return 0;
 u32 row=V(db+4)+(id-1)*(type<3?0x13c:type==3?0x184:0x10c);
 if(V(row)!=(u32)id||(type<3&&V(row+0x24)!=(u32)type-1))return 0;
 return row;
}
static int part_list(u32 t,int type,unsigned char *ids,int find){
 u32 h=V(t+(type<3?0x50a28:type==3?0x50a1c:0x50a10));
 int n=0;
 for(u32 p=h?V(h):0,i=0;p&&p!=h&&i<512&&n<255;i++,p=V(p)){
   int id=V(p+8);if(!part_row(type,id))continue;
   if(find){if(find==id)return 1;continue;}
   ids[n++]=id;
 }
 return n;
}
static void part_next(EXSave *s,int index){
 for(int j=index;j<9;j++)memcpy(s->part_queue[j],s->part_queue[j+1],4);
 memset(s->part_queue[9],0,4);
}
static void part_tick(EXSave *s,u32 t){
 if(!s->part_queue[0][0]||!t||!V(t+0x50a88))return;
 u32 seen=0;
 for(int i=0;i<10&&s->part_queue[i][0];i++){
   unsigned char *q=s->part_queue[i];int type=q[0],id=q[1];
   if(seen&(1u<<type))continue;
   seen|=1u<<type;
   int code=type==1?7:type==2?10:13;
   u32 b=((T2)0x437880)(t,code,code+2);
   if(!b||V(b+4)!=t||(*(u16 *)(b+8)!=1&&*(u16 *)(b+8)!=3)||!V(b+0x38)||V(b+0x38)>5||
      !part_list(t,type,0,id)){q[3]=7;continue;}
   u32 rc=((T1)(type<3?0x4341c0:type==3?0x433a70:0x433890))(b,id);
   if(rc){q[3]=rc<=6?rc:7;continue;}
   q[3]=0;if(!--q[2]){part_next(s,i);i--;}
 }
}
static void part_queue_menu(u32 parent,EXSave *s){
 if(!s->part_queue[0][0]){message(parent,"예약이 없습니다. 생산 중인 품목은 기존 공장에서 확인하세요.");return;}
 for(int base=0;;){
   char line[3][110];const char *opts[5];int n=0;
   for(;n<3&&base+n<10&&s->part_queue[base+n][0];n++){
     unsigned char *q=s->part_queue[base+n];u32 row=part_row(q[0],q[1]);
     const char *why=q[3]==6?"작업 중":q[3]==7?"시설 확인":q[3]==5?"연구 확인":q[3]?"자원 부족":"대기";
     FMT(line[n],"%s x%d / %s",row?(const char *)(row+4):part_title[q[0]],q[2],why);opts[n]=line[n];
   }
   opts[n]="다음 예약";opts[n+1]="닫기";
   int k=scene_select(parent,87,opts,n+2);
   if(k==n){base=base+n<10&&s->part_queue[base+n][0]?base+n:0;continue;}
   if(k<0||k>=n)return;
   const char *confirm[]={"예약 유지","남은 수량 취소","맨 앞으로 이동"};
   int index=base+k;
   int action=scene_select(parent,87,confirm,index?3:2);
   if(action==1)part_next(s,index);
   else if(action==2&&index){
      unsigned char first[4];
      memcpy(first,s->part_queue[index],4);
      for(int i=index;i;i--)memcpy(s->part_queue[i],s->part_queue[i-1],4);
      memcpy(s->part_queue[0],first,4);
      message(parent,"선택한 부품을 다음 생산 순서로 올렸습니다.");
   }
   return;
 }
}
static void part_menu(u32 parent,EXSave *s,u32 t,int type){
 int slot=0;while(slot<10&&s->part_queue[slot][0])slot++;
 if(slot>=10){message(parent,"예약 10건이 모두 찼습니다. 예약 현황에서 취소할 수 있습니다.");return;}
 unsigned char ids[256];int n=part_list(t,type,ids,0);
 if(!n){message(parent,"이 시설에서 생산할 수 있는 품목이 없습니다. 연구를 확인하세요.");return;}
 for(int b=0;;){
   const char *opts[5];char line[3][100];
   int cnt=n-b>3?3:n-b;
   for(int j=0;j<cnt;j++){
     u32 row=part_row(type,ids[b+j]);
     FMT(line[j],"%s / %d 엘더",(const char *)(row+4),V(row+(type<3?0x40:type==3?0x60:0x7c)));opts[j]=line[j];
   }
   opts[cnt]="다음 품목";opts[cnt+1]="닫기";
   int k=scene_select(parent,87,opts,cnt+2);
   if(k==cnt){b=b+cnt>=n?0:b+cnt;continue;}
   if(k<0||k>=cnt)return;
   const char *counts[]={"1개 예약","5개 예약","10개 예약","취소"};
   scene_say(parent,87,line[k],"매일 빈 작업 칸이 있을 때 한 개씩 착수합니다. 비용은 착수 시에만 지불합니다.");
   int qty=scene_select(parent,87,counts,4);if(qty<0||qty>2)return;
   unsigned char *q=s->part_queue[slot];q[0]=type;q[1]=ids[b+k];q[2]=qty?qty*5:1;q[3]=0;
   return;
 }
}
static void command_tick(EXSave *s){
 if(s->lastday==now()+1)return;
 s->lastday=now()+1;encounters(s);u32 t=town(1);part_tick(s,t);
 if(t&&s->school&&s->students&&s->graduate<=now()){
    if(enroll(t,s->school)){
        s->graduate=now()+7;s->alerts&=~8;
        if(!--s->students){queue_next(s,0);if(!s->school)s->alerts|=16;}
    }else s->alerts|=8;
 }
 if(t&&s->factory&&s->repeat&&!s->recipe){
    int id=s->factory-1;
    const EXRecipe *r=&EX_RECIPES[id];
    int factory=facility(t,r->factory);
    if(r->factory==10)factory=factory||facility(t,11)||facility(t,12);
    if(!exp_design_available(s,id)||!factory||!facility(t,17)||V(resource(0))<r->gold||V(resource(1))<r->iron||V(resource(2))<r->oil){
        s->alerts|=32;
    }else{
        V(resource(0))-=r->gold;V(resource(1))-=r->iron;V(resource(2))-=r->oil;
        s->recipe=id+1;s->due=now()+r->days;s->order_retry=0;
        s->alerts&=~32;
        if(!--s->repeat)queue_next(s,1);
    }
 }
 for(int i=0;i<8;i++)if(s->recruit_until[i]<=now())s->prison&=~(1u<<i);
 if(s->invader&&(s->peace&(1u<<(s->invader-1)))&&!s->fallen){s->alert_city=s->invader=0;}
 if(s->crown!=1||s->invader||s->alert_city||(s->prefs&PREF_NO_WAR))return;
 if(!s->frontday){s->frontday=now()+30;return;}
 if(now()<s->frontday)return;
 int enemy=exp_random(s)%6;
 for(int k=0;k<6&&((s->peace&(1u<<enemy))||band_live(s,enemy));k++)enemy=(enemy+1)%6;
 if((s->peace&(1u<<enemy))||band_live(s,enemy))return;
 int best=0,score=100000;u32 origin=town_actor(raid_homes[enemy]);
 for(int c=2;c<=62;c++)if(s->militia[c]&&open_district(c)){
    u32 dst=town_actor(c);int value=30*s->militia[c]+(origin&&dst?dist(origin,dst):120);
    if(value<score){best=c;score=value;}
 }
 if(!best)return;
 s->invader=enemy+1;s->alert_city=best;s->alert_end=now()+7;s->tactics[0]=s->militia[best];
 if(!s->notice)s->notice=25;else s->alerts|=64;
}

static int count_order(u32 parent,int scene){
 const char *q[]={"1회","5회","10회","취소"};int i=scene_select(parent,scene,q,4);
 return i==0?1:i==1?5:i==2?10:0;
}
static void school_menu(u32 parent,EXSave *s){
 u32 t=town(1);if(!t)return;char buf[200];
 if(!list_orders(parent,s,0))return;
 int jobs[13],n=0;for(int k=1;k<=13;k++)if(school_allowed(t,k))jobs[n++]=k;
 if(!n){message(parent,"포룸의 훈련 시설을 확인하세요.");return;}
 for(int base=0;;){
   char lines[3][64];const char *opts[5];int cnt=n-base>3?3:n-base;
   for(int j=0;j<cnt;j++){int k=jobs[base+j];FMT(lines[j],"%s / 예상 Lv%d",legacy_jobs[k],school_level(t,k));opts[j]=lines[j];}
   opts[cnt]="다음 병과";opts[cnt+1]="닫기";
   int sel=roster_jobs(parent,64,opts,cnt+2,jobs+base,cnt,"훈련소 / 모집 병과와 수료 레벨");
   if(sel==cnt){base=base+cnt>=n?0:base+cnt;continue;}
   if(sel<0||sel>=cnt)return;
   scene_say(parent,64,lines[sel],"7일마다 1명 / 수료 시 2만 엘더 / 수료 당시 훈련대장과 시설 기준 / 부족 시 대기");
   int num=count_order(parent,64);if(num)add_order(s,0,jobs[base+sel],num);return;
 }
}
static void repeat_menu(u32 parent,EXSave *s){
 if(!list_orders(parent,s,1))return;
 int id=-1;
 if(!s->factory&&s->recipe&&(s->recipe<=EX_STANDARD_RECIPES||s->recipe>EX_RECIPE_LEGEND_END)){
   const EXRecipe *r=&EX_RECIPES[s->recipe-1];char text[180];
   FMT(text,"추가 1회당 %d 엘더 / 철 %d / 석유 %d / %d일",r->gold,r->iron,r->oil,r->days);
   scene_say(parent,87,r->name,text);
   const char *opt[]={"1회","5회","10회","다른 설계도","취소"};
   int pick=scene_select(parent,87,opt,5);
   if(pick!=3){if(pick>=0&&pick<3)add_order(s,1,s->recipe,pick==0?1:pick==1?5:10);return;}
 }
 int avail[EX_RECIPE_COUNT],num=0;
 for(int j=0;j<EX_RECIPE_COUNT;j++)if((j<EX_STANDARD_RECIPES||j>=EX_RECIPE_LEGEND_END)&&exp_design_available(s,j))avail[num++]=j;
 if(!num){message(parent,"먼저 일반 기체 설계도를 해금하세요.");return;}
 for(int base=0;;){
   const char *opts[5];int n=num-base>3?3:num-base;
   for(int i=0;i<n;i++)opts[i]=EX_RECIPES[avail[base+i]].name;
   opts[n]="다음 설계도";opts[n+1]="닫기";int pick=scene_select(parent,87,opts,n+2);
   if(pick==n){base=base+n>=num?0:base+n;continue;}
   if(pick<0||pick>=n)return;
   id=avail[base+pick];break;
 }
 const EXRecipe *r=&EX_RECIPES[id];char text[180];
 FMT(text,"착수 시 금 %d / 철 %d / 석유 %d / %d일 / 시설·자원 부족 시 대기",r->gold,r->iron,r->oil,r->days);
 scene_say(parent,87,r->name,text);
 const char *choices[]={"1회","5회","10회","취소","지금 제작 / 즉시 선택"};
 int pick=scene_select(parent,87,choices,s->recipe||s->factory?4:5);
 if(pick==4&&!s->recipe&&!s->factory)exp_recipe(parent,id,1);
 else if(pick>=0&&pick<3)add_order(s,1,id+1,pick==0?1:pick*5);
}
static void negotiate(u32 parent,EXSave *s,int prisoners_only){
 int ids[8],n=0;
 for(int i=0;i<8;i++)if(s->recruit_until[i]==ROAM_PRISON||
   (!prisoners_only&&(s->prison&(1u<<i))&&!(s->contracts&(1u<<i))&&s->recruit_until[i]>now()))ids[n++]=i;
 if(!n){message(parent,"포룸 감옥에 떠돌이 지휘관이 없습니다. 야전에서 떠돌이 용병단을 격파하세요.");return;}
 for(int b=0;;){
  const char *opts[5];char name[3][80];int ct=n-b>3?3:n-b;
  for(int j=0;j<ct;j++){
   int i=ids[b+j];u32 row=guest_row(i);
   FMT(name[j],"%s / %s",row?(const char *)(row+0x18):EX_RAIDS[11+i].name,s->recruit_until[i]==ROAM_PRISON?"수감":"협상");
   opts[j]=name[j];
  }
   opts[ct]="다음 명단";opts[ct+1]="닫기";u32 chiefs[5]={0};for(int h=0;h<ct;h++)chiefs[h]=guest_row(ids[b+h]);
   int sel=roster_pick(parent,88,opts,ct+2,chiefs,0,"포로 지휘관 / 영입 협상");
   if(sel==ct){b=b+ct>=n?0:b+ct;continue;}
   if(sel<0||sel>=ct)return;
   int i=ids[b+sel];u32 fee=companies[i].fee/2;char text[148];
  if(s->recruit_until[i]==ROAM_PRISON){release_captain(parent,s,i);return;}
  /* Saves from before captivity retain their remaining half-price offer. */
  FMT(text,"계약금 %d 엘더 / %d일 남음 / 석방하면 포룸 주점에서 90일간 정상가로 영입합니다.",fee,s->recruit_until[i]-now());
  scene_say(parent,48+i,opts[sel],text);
   const char *a[]={"포룸에 영입","석방","보류"};int action=scene_select(parent,88,a,3);
   if(action==0){
     if(!sign_contract(town(1),guest_row(i),fee)){message(parent,"자금 또는 영입 명단을 확인하세요.");return;}
   s->contracts|=1u<<i;s->recruit_until[i]=0;s->prison&=~(1u<<i);
   }
  if(action==1)release_company(s,i);
   return;
 }
}
static void settings_menu(u32 parent,EXSave *s){
 const char *name[]={"주간 자동 저장","제국 침공","일반·영웅 포획","전직 성장 보정","자동 장착","조우 안내"};
 for(int page=0;;){
   const char *opt[5];char line[3][64];
   for(int j=0;j<3;j++){int i=page*3+j;FMT(line[j],"%s / %s",name[i],((s->prefs>>i)&1)==(i==0)?"켬":"끔");opt[j]=line[j];}
   opt[3]="다음 설정";opt[4]="닫기";int k=scene_select(parent,80,opt,5);
   if(k==3){page^=1;continue;}if(k<0||k>=3)return;
   int i=page*3+k;s->prefs^=1u<<i;
   if(!i&&(s->prefs&1)){s->nextsave=0;message(parent,"별도 파일 5개를 순환합니다. 수동 저장도 유지하세요.");}
 }
}
/* Only reserve, unassigned, unequipped regular soldiers can be released.
   Recheck intrusive list links after the confirmation dialog. */
static int releasable(u32 t,u32 p){
 if(!exp_free(t,p)||V(p+8)!=1||p==V(t+0xf4)||(V(p)>13&&!(V(p)==SAMURAI_PERSON&&samurai(p)))||!V(p))return 0;
 for(int i=0;i<4;i++)if(V(p+0xb4+0x10c*i))return 0;
 for(int i=0;i<15;i++){
    u32 army=V(t+0x50654+4*i);if(!army)continue;
    if(V(army+0x34)==p)return 0;
    for(int j=0;j<81;j++)if(V(army+0x60+4*j)==p)return 0;
 }
 return 1;
}
/* Release only an unassigned, town-owned roster node. */
static int can_end_contract(u32 t,u32 p,EXSave *s){
 if(!p||V(p)<=14||V(p)>277||out_of_service(s,V(p))||V(p+8)!=3||!exp_free(t,p)||exp_contains(s->governor,6,V(p)))return 0;
 for(int j=0;j<4;j++)if(V(p+0xb4+0x10c*j))return 0;
 for(int k=0;k<=24;k++)if(V(t+0xa0+k*4)==p)return 0;
 for(int j=0;j<15;j++){
   u32 a=V(t+0x50654+j*4);if(!a)continue;
   if(V(a+0x34)==p||V(a+0x38)==p)return 0;
   for(int k=0;k<81;k++)if(V(a+0x60+k*4)==p)return 0;
 }
 return 1;
}
static void discharge(u32 parent){
 u32 t=town(1);EXRuntime *rt=exp_get(0);if(!rt||!t)return;
 EXSave *s=&rt->save;
 u32 nodes[320],n=0;
 int heroes=0;
 for(int group=0;group<2;group++){
   u32 h=V(t+(group?0x50a58:0x50a4c));
   for(u32 next=h?V(h):0,guard=0;next&&next!=h&&n<320&&guard++<2000;next=V(next)){
     if(group?releasable(t,V(next+8)):can_end_contract(t,V(next+8),s))nodes[n++]=next;
   }
   if(!group)heroes=n;
 }
 if(!n){message(parent,"포룸에서 군단 배치와 장비, 보직을 해제하세요. 비트만은 해고할 수 없습니다.");return;}
 for(u32 b=0;;){
   char rows[3][110];const char *opts[5];int count=n-b>3?3:n-b;
   for(int i=0;i<count;i++){
     u32 p=V(nodes[b+i]+8);
     FMT(rows[i],"%s / %s Lv%d / 기량 %d",b+i<heroes?(const char *)(p+0x18):"일반병",legacy_jobs[V(p+0x38)],V(p+0x48),V(p+0x70));
     opts[i]=rows[i];
   }
   opts[count]="다음 명단";opts[count+1]="닫기";
   u32 roster[5]={0};for(int j=0;j<count;j++)roster[j]=V(nodes[b+j]+8);
   int k=roster_pick(parent,64,opts,count+2,roster,0,"병사 제대 / 영웅 해고");
   if(k==count){b=b+count>=n?0:b+count;continue;}
   if(k<0||k>=count)return;
   u32 node=nodes[b+k],p=V(node+8);int officer=b+k<heroes;
   scene_say(parent,64,rows[k],officer?"이 영웅을 영구 해고하면 본편 사건이나 술집으로도 돌아오지 않습니다. 이 인물이 필요한 사건은 막힐 수 있습니다.":"이 대기병을 제대시키면 복귀할 수 없습니다.");
   const char *choices[]={"유지",officer?"영구 해고 확정":"제대 확정"};
   if(scene_select(parent,64,choices,2)!=1)return;
   u32 prev=V(node+4),after=V(node),len=t+(officer?0x50a50:0x50a5c);
   if(!prev||!after||V(prev)!=node||V(after+4)!=node||V(node+8)!=p||!V(len))return;
   if(officer){
     if(!can_end_contract(t,p,s))return;
      if(V(p)<256)withdraw_guest(V(p));
     s->retired[V(p)/32]|=1u<<(V(p)%32);
   }else if(!releasable(t,p))return;
   V(prev)=after;V(after+4)=prev;V(len)--;
   ((Release)0x4500e6)(p);((Release)0x4500e6)(node);return;
 }
}

/* A mark only lives during the battle. The engine owns target legality. */
EXPORT u32 SC we_pin(u32 board,u32 target){
 if(!board||!MAIN_HWND||!world())return 0;
 EXRuntime *rt=exp_get(target!=0);if(!rt)return 0;
 if(!target){rt->pin_board=rt->pin_target=0;return 0;}
 if(V(board+0x1d8)||!V(board+0x50)||V(board+0x4b0)==target)return 0;
 for(int j=0;j<81;j++)if(lg_actor(board,1,j)==target&&V(target+0x34)==1&&lg_live(target)){
    if(rt->pin_board==board&&rt->pin_target==target){rt->pin_board=rt->pin_target=0;return 2;}
    rt->pin_board=board;rt->pin_target=target;return 1;
 }
 return 0;
}
EXPORT u32 SC we_priority(u32 b,u32 out,u32 side,u32 reach){
 typedef u32 (TC *Check)(u32,u32,u32,u32);
 if(side||!reach||!b||!out||!MAIN_HWND||!world())return 0;
 EXRuntime *rt=exp_get(0);if(!rt||rt->pin_board!=b||!rt->pin_target)return 0;
 for(int k=0;k<81;k++){
   u32 p=lg_actor(b,1,k);if(p!=rt->pin_target)continue;
   if(!lg_live(p))break;
   if(!((Check)0x43b760)(b,side,p,reach))return 0;
   V(out)=k/9;V(out+4)=k%9;return out;
 }
 rt->pin_board=rt->pin_target=0;
 return 0;
}
static int within(u32 a,u32 old,u32 dest){
 int x=(int)V(a+0x20),y=(int)V(a+0x24);
 int dx=x-(int)V(dest+0x20),dy=y-(int)V(dest+0x24);
 int ox=x-(int)V(old+0x20),oy=y-(int)V(old+0x24);
 if(dx>4096||dx< -4096||ox>4096||ox< -4096||dy>4096||dy< -4096||oy>4096||oy< -4096)return 0;
 return dx*dx<=ox*ox&&dy*dy<=oy*oy&&((dx<0)==(ox<0));
}
/* Infantry action recipients. Preserve explicit targets, terrain and noncombat messages. */
EXPORT u32 SC we_target(u32 a,u32 target,u32 allow_focus){
 if(!a||!target||V(a)!=0x46320c)return target;
 u32 b=V(a+4),team=V(a+8);
 if(!b||!team||V(b+0x4c)!=team||!V(b+0x50))return target;
 int known=0;for(int k=0;k<82;k++)if(lg_actor(b,1,k)==target){known=1;break;}if(!known)return target;
 if(V(target)!=0x46320c&&V(target)!=0x463268&&V(target)!=0x463298)return target;
 if(V(target+8)!=V(b+0x50))return target;
 u32 fighter=V(a+0x15c);
 if(samurai(fighter)&&V(V(b+0x50)+0x18)==2)return 0;
 if(!allow_focus||!MAIN_HWND||!world())return target;
 EXRuntime *rt=exp_get(0);
 if(!rt||(rt->pin_board==b&&rt->pin_target==target)||rt->save.formation!=1||!lg_live(target))return target;
 for(int i=0;i<81;i++){
    u32 ally=lg_actor(b,0,i);
    if(!lg_live(ally)||V(ally)!=0x46320c||ally==a)continue;
    u32 mark=V(ally+0x160);if(!mark)continue;
    if(mark==target)return target;
    for(int j=0;j<82;j++)if(lg_actor(b,1,j)==mark&&lg_live(mark)&&V(mark)==V(target)&&within(a,target,mark))return mark;
 }
 return target;
}
static void command_menu(u32 parent,EXRuntime *rt){
 EXSave *s=&rt->save;
 char defense[80],personnel[62],factory[60],training[60];
 int held=soldier_count(s)+hero_count(s)+roaming_count(s),part=0;
 int bands=0;
 for(int i=0;i<6;i++)if(band_live(s,i))bands++;
 int trainees=s->school?s->students:0,production=s->factory?s->repeat:0;
 for(int i=0;i<3;i++){
    if(s->pending[0][i][0])trainees+=s->pending[0][i][1];
    if(s->pending[1][i][0])production+=s->pending[1][i][1];
 }
 for(int i=0;i<10&&s->part_queue[i][0];i++)part++;
 if(s->alert_city)FMT(defense,"[%s] %s · %d일 남음",s->fallen?"탈환":"방어",town_name(s->alert_city),s->alert_end>now()?s->alert_end-now():0);
 else if(s->fallen)FMT(defense,"[함락] %s · 탈환 개시",town_name(s->fallen));
 else if(bands)FMT(defense,"방어 상황 / 잔당 %d부대 · 영지",bands);
 else FMT(defense,"방어 상황 / 영지·제국");
 if(trainees)FMT(training,"훈련 예약 %d명 · %s",trainees,s->alerts&8?"시설·자금 확인":"진행 중");
 else FMT(training,"훈련 예상 / 예약 없음");
 FMT(factory,"기체 생산 예약 %d대 · 부품 %d건%s",production,part,s->alerts&32?" / 보류":"");
 FMT(personnel,"인사 / 포로 %d명 · 집중 공격 %s",held,s->formation?"켬":"끔");
 const char *opts[]={training,factory,personnel,defense,s->prefs&PREF_SNAP?"설정 / 주간 자동 저장 켬":"설정 / 주간 자동 저장 끔"};
 int k=scene_select(parent,ART_COMMAND,opts,5);
 if(k==0)school_menu(parent,s);
 if(k==1){
   if(part){
     const char *jobs[]={"기체 생산 예약","부품 예약 현황","닫기"};
     int tab=scene_select(parent,87,jobs,3);
     if(tab==0)repeat_menu(parent,s);
     if(tab==1)part_queue_menu(parent,s);
   }else repeat_menu(parent,s);
 }
 if(k==2){
  const char *rows[]={"떠돌이 포로 / 협상","제대 / 영구 해고",s->formation?"보병 집중 공격 / 켬":"보병 집중 공격 / 끔","닫기","포룸 감옥 / 일괄 석방"};
   int act=scene_select(parent,88,rows,5);
    if(act==4)prison_menu(parent,rt);
  if(act==0)negotiate(parent,s,0);
   if(act==1)discharge(parent);
   if(act==2){s->formation^=1;message(parent,s->formation?"같은 방향에서 사거리 안의 같은 유형 적을 함께 공격합니다.":"개별 공격으로 돌아갑니다.");}
 }
 if(k==3){
   if(bands){
     const char *options[]={"잔당 추적 / 요격과 방어","영지 방어 및 탈환","닫기"};
     int choice=scene_select(parent,81,options,3);
     if(choice==0)remnant_menu(parent,rt);
     if(choice!=1)return;
   }
   if(s->fallen&&!s->alert_city){
     scene_say(parent,81,town_name(s->fallen),"수비 거점 함락 / 수익 중단 / 탈환 작전을 시작하면 7일 동안 긴급 방어전을 이용할 수 있습니다.");
     const char *a[]={"탈환 개시","나중에"};if(scene_select(parent,81,a,2)!=0)return;
     if(!s->alert_city){s->alert_city=s->fallen;s->alert_end=now()+7;}
   }
   if(s->alert_city){char txt[128];FMT(txt,"%s / %d일 남음 / %s",town_name(s->alert_city),s->alert_end>now()?s->alert_end-now():0,s->fallen?"탈환전 출격":"긴급 방어전 선택");scene_say(parent,82,"방어 요청",txt);}
   district_office(parent,s);
 }
 if(k==4)settings_menu(parent,s);
}

/* Snapshot values only. A market can free its stock as soon as it closes. */
EXPORT void SC we_compare(u32 parent,u32 rec,u32 kind){
 EXRuntime *rt=exp_get(1);
 if(!rt||!parent||!rec||kind<1||kind>2)return;
 char name[33],desc[120],text[300];memset(desc,0,sizeof(desc));
 u32 price=V(rec+(kind==1?0x84:0xe4));
 memcpy(name,(const void *)(rec+(kind==1?4:12)),32);name[32]=0;
 if(kind==2)FMT(desc,"%s / %d 엘더 / HP %d 방어 %d 속도 %d",name,price,V(rec+0x58),V(rec+0x6c),V(rec+0x88));
 else FMT(desc,"%s / %d 엘더 / 대인 %d 대공 %d 대갑 %d",name,price,V(rec+0x58),V(rec+0x5c),V(rec+0x60));
 if(rt->compare_kind!=kind||rt->compare_shop!=parent){
   rt->compare_kind=kind;rt->compare_shop=parent;rt->compare_price=price;
   memcpy(rt->compare_row,desc,120);
   FMT(text,"%s / 다른 상품을 Ctrl 키와 함께 누르면 두 상품을 비교합니다.",desc);
   scene_say(parent,87,"비교 기준 선택",text);
 }else{
   rt->compare_kind=0;
   FMT(text,"기준  %s / 선택  %s / 가격 차이 %d 엘더",rt->compare_row,desc,(int)price-(int)rt->compare_price);
   scene_say(parent,87,"상품 비교",text);
 }
}
