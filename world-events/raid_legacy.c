/* Late-campaign activities. Persistent data contains only values and town IDs. */
static const u32 raid_homes[]={63,65,66,67,69,71};
/* Native class 14 is distinct from the protagonist's character id 14. */
#define SAMURAI_JOB 14u
#define SAMURAI_PERSON 278u
static int samurai(u32 p){return p&&V(p+0x38)==SAMURAI_JOB;}
static u32 class_record(u32 m,u32 job){
 if(!m||!V(m+4)||!job||job>SAMURAI_JOB)return 0;
 u32 id=job==SAMURAI_JOB?SAMURAI_PERSON:job;
 if(id>V(m))return 0;
 u32 row=V(m+4)+(id-1)*0x4e4;
 return V(row+0x38)==job?row:0;
}
static void set_samurai(u32 p){
 u32 row=class_record(V(0x4880e8),SAMURAI_JOB);
 if(V(p+8)==1)V(p)=SAMURAI_PERSON;
 V(p+0x38)=SAMURAI_JOB;V(p+0x44)=1u<<SAMURAI_JOB;
 if(row){
   if(V(p+8)==1)V(p+0xa8)=V(row+0xa8);
   V(p+0xac)=V(row+0xac);V(p+0xb0)=V(row+0xb0);
   if(!V(p+0x50))V(p+0x50)=V(row+0x50);
 }
}
static const char *legacy_jobs[]={"","동원병","경보병","중보병","장갑척탄병","해병","장갑보병","중장갑보병","과학자","파일럿","드라이버","기술자","건축가","댄서","사무라이"};

static int raid_faction(u32 home){
    for(int i=0;i<6;i++)if(raid_homes[i]==home)return i;
    return -1;
}
static int siege_index(u32 t);
static void raid_count_levels(u32 army,u32 *sum,u32 *count){
    for(int k=0;k<81;k++){
        u32 p=V(army+0x60+4*k);
        if(p&&V(p+0x48)>0&&V(p+0x48)<=99){*sum+=V(p+0x48);++*count;}
    }
}
EXPORT void SC we_raid_contact(u32 player,u32 foe){
    EXRuntime *rt=exp_get(0);
    if(rt)rt->siege_foe=0;
    if(rt){rt->prison_count=rt->prison_foe=0;rt->candidate=0;rt->order_board=0;rt->order=0;rt->enemy_home=0;rt->enemy_level=0;}
    if(!player||!foe||V(player)!=1||!V(foe+4)||V(foe+0x55ac)==0x57454231)return;
    /* The native battle detaches a defeated garrison before we_raid_win. */
    int k=V(foe+8)?siege_index(V(foe+8)):-1;
    if(k>=0){
        if(!rt)rt=exp_get(1);
        if(rt&&(k<6||rt->save.crown)){rt->siege_foe=foe;rt->siege_native=k;}
    }
    u32 home=V(foe+4),id=V(home+4);
    int group=raid_faction(id);
 if(group<0||V(foe)!=id-51){
    if(V(foe)>=2&&V(foe)<=11&&id>=2&&id<=62){
        if(!rt)rt=exp_get(1);
        if(rt)identify_foe(rt,player,foe,6);
    }
    return;
 }
    if(!rt)rt=exp_get(1);
    if(!rt)return;
    u32 sum=0,count=0;
    identify_foe(rt,player,foe,group);
 raid_count_levels(foe,&sum,&count);
    for(int k=0;k<81;k++){
       u32 p=V(foe+0x60+4*k);
       if(!p||p==V(foe+0x34)||!alive(p)||!V(p)||V(p)>13||V(p+8)>1)continue;
       u32 job=V(p+0x38),lv=V(p+0x48);
       if(job>=1&&job<=13&&lv<=99&&lv>(rt->candidate>>8))rt->candidate=(lv<<8)|job;
    }
    for(int i=0;i<15;i++){
        u32 a=V(home+0x50654+4*i);
        if(a&&a!=foe&&V(a)==V(foe)&&V(a+4)==home)raid_count_levels(a,&sum,&count);
    }
    rt->enemy_home=id;rt->enemy_level=count?sum/count:0;
}
static void raid_set(EXSave *s,u32 kind,u32 city,u32 level){
    s->raid_origin=0;s->raid_kind=kind;s->raid_town=city;s->raid_level=level>99?99:level;s->raid_news=1;
}
EXPORT void SC we_raid_win(u32 foe){
    if(!foe||!V(foe+4))return;
    EXRuntime *rt=exp_get(0);if(!rt)return;
    EXSave *s=&rt->save;
    if(rt->siege_foe==foe){
        unsigned char *stage=&s->siege[rt->siege_native];
        if(*stage<3)(*stage)++;
        rt->siege_foe=0;
    }
    u32 id=V(V(foe+4)+4),avg=rt->enemy_level;
    int faction=raid_faction(id);
    if(V(foe+0x55ac)==0x57454231||(rt->prison_foe&&rt->prison_foe!=foe))return;
    if(faction<0){
        if(V(foe)>=2&&V(foe)<=11&&id>=2&&id<=62)commit_prisoner(rt,foe,6);
        return;
    }
    if(V(foe)!=id-51||id!=rt->enemy_home)return;
    commit_prisoner(rt,foe,faction);
    rt->enemy_home=rt->enemy_level=0;
    if(!avg)return;
    if(s->crown&&(s->peace&(1u<<faction)))return;
    if(s->pressure[faction]<4)s->pressure[faction]++;
    if(s->pressure[faction]<4||s->raid_kind||now()<s->raid_after||exp_random(s)%100>=12)return;
    u32 city=0,a=V(foe+8);
    if(a&&V(a+4)>=2&&V(a+4)<=62)city=V(a+4);
    if(!city)city=25+exp_random(s)%3;
    raid_set(s,id==63?1+exp_random(s)%2:1,city,avg+5);
    s->pressure[faction]=0;s->raid_origin=id;
}
static void swap_raid(EXSave *s){
 u32 kind=s->raid_kind,city=s->raid_town,level=s->raid_level,end=s->boss_deadline;
 s->raid_kind=s->reserve_kind;s->raid_town=s->reserve_city;
 s->raid_level=s->reserve_level;s->boss_deadline=s->reserve_deadline;
 s->reserve_kind=kind;s->reserve_city=city;
 s->reserve_level=level;s->reserve_deadline=end;
}
static void raid_monthly(EXRuntime *rt){
    EXSave *s=&rt->save;u32 month=now()/30+1;
    if(s->raid_month==month)return;
    s->raid_month=month;
    if(s->wave||s->reserve_kind||(s->raid_kind&&s->raid_kind<3)||s->raid_fighting||now()<s->raid_after)return;
    int cleared=0;
    for(int i=0;i<4;i++)if(s->ruins[i].used)cleared++;
    const u32 chances[]={15,20,15,10},levels[]={85,55,70,95};
    const u32 sites[]={25,26,27,20,41,52};
    for(int i=3;i>=0;i--){
        if(i==3&&((s->boss_wins&7)!=7||s->emperor_year==exp_year()))continue;
        if(s->raid_kind==3+i||cleared<(i==2?2:1)||now()<s->boss_until[i]||exp_random(s)%100>=chances[i])continue;
        u32 city=sites[exp_random(s)%6];
        if(!town(city)||(s->raid_kind&&city==s->raid_town))continue;
        if(s->raid_kind)swap_raid(s);
        raid_set(s,3+i,city,levels[i]+exp_random(s)%(i==3?5:i==0?6:11));
        s->boss_deadline=now()+60;
        if(i==3)s->emperor_year=exp_year();
        return;
    }
}
/* Old saves stored 1 or 2 for every faction. Resolve the stored home at
   presentation and at dispatch so a pending raid keeps its town and level. */
static const EXRaid *raid_roster(const EXSave *s){
    if(s->raid_kind>=4)return &EX_RAIDS[8+s->raid_kind-4];
    if(s->raid_kind==3)return &EX_RAIDS[2];
    if(s->raid_origin==63)return &EX_RAIDS[s->raid_kind==2?1:0];
    for(unsigned i=3;i<sizeof(EX_RAIDS)/sizeof(EX_RAIDS[0]);i++)
        if(EX_RAIDS[i].home==s->raid_origin)return &EX_RAIDS[i];
    return &EX_RAIDS[s->raid_kind==2?1:0];
}
static void raid_report(u32 parent,const EXSave *s){
    const EXRaid *r=raid_roster(s);char line[300];
    FMT(line,"%s 방면 / 적 Lv%d / %s. 해당 도시에 전투군단을 주둔시킨 뒤 레이드 출격을 선택하세요.",town_name(s->raid_town),s->raid_level,r->roster);
    scene_say(parent,s->raid_kind>=4?56+s->raid_kind-4:s->raid_kind==3?34:ART_GARRISON,r->name,line);
}
/* A field click already identifies the requested raid. */
static void raid_sortie_at(u32 parent,EXRuntime *rt,int slot){
    EXSave *s=&rt->save;
    if(!s->raid_kind){message(parent,"현재 출현한 레이드가 없습니다.");return;}
    if(s->reserve_kind&&!s->wave){
        const EXRaid *second=&EX_RAIDS[s->reserve_kind==3?2:8+s->reserve_kind-4];
        const char *choices[]={raid_roster(s)->name,second->name,"닫기"};
    int selected=slot<0?scene_select(parent,ART_GARRISON,choices,3):slot;
        if(selected==1)swap_raid(s);
        else if(selected!=0)return;
    }
    raid_report(parent,s);
    u32 t=town(s->raid_town);if(!t)return;
    u32 a=choose_army(parent,t,-2);
    if(!army_ok(a)||V(a+8)!=t||V(a+0x18)>=3){message(parent,"목표 도시에 아군 전투군단이 필요합니다.");return;}
    if(G(81)||(G(82)&3)||G(19)||V(0x4880e0)||expedition_battle_active())return;
    const char *rows[]={s->raid_kind>=3?"보스전 / 2턴 증원":"레이드 출격","돌아가기"};
    if(scene_select(parent,s->raid_kind>=3?90:ART_GARRISON,rows,2)!=0)return;
    rt->raid_battle=s->raid_fighting=1;
    u32 profile=raid_roster(s)->profile;
    if(s->raid_kind>=3)s->wave=1;
    if(!((F2)A_BATTLE)(a,profile*256+s->raid_level)){
        s->wave=0;
        rt->raid_battle=s->raid_fighting=0;message(parent,"전투를 시작하지 못했습니다. 편성을 확인하세요.");
    }
}
static void raid_sortie(u32 parent,EXRuntime *rt){raid_sortie_at(parent,rt,-1);}
static int legacy_ok(u32 p){
    return p&&alive(p)&&(V(p+8)==1||V(p+8)==3)&&V(p+0x48)==99&&V(p+0x38)>=1&&V(p+0x38)<=14;
}
/* The save format ends at +a8. Sprite handles belong to the current
   process; restore them from the selected job's native character template. */
static void legacy_job_portrait(u32 p,u32 m){
 if(!p||!(V(p+0x80)&0x40000000u)||!m||!V(m+4))return;
 u32 row=class_record(m,V(p+0x38));if(!row||!V(row+0xa8))return;
    if(V(p+8)==1)V(p+0xa8)=V(row+0xa8);
 V(p+0xac)=V(row+0xac);V(p+0xb0)=V(row+0xb0);
}
EXPORT void SC we_restore_job_portrait(u32 p){
 /* Only the exact former eastern-school sentinel is migrated. */
    if(p&&(samurai(p)||(V(p+0x38)==5&&V(p+0x44)==0x4000))){
        set_samurai(p);return;
    }
    legacy_job_portrait(p,V(0x4880e8));
}
EXPORT u32 SC we_legacy_apply(u32 p,u32 job){
    if(!legacy_ok(p)||job<1||job>14)return 0;
    int east=job==14;
    if(east){EXRuntime *rt=exp_get(0);if(!rt||rt->save.east_stage!=5)return 0;}
    u32 m=V(0x4880e8),row=class_record(m,job);
    if(!row||!V(row+0x50))return 0;
    for(int i=0;i<4;i++)if(V(p+0xb4+i*0x10c))return 0;
    const u32 offsets[]={0x58,0x5c,0x60,0x64,0x6c,0x70};
    const u32 minimum[]={20,4,2,2,5,4},maximum[]={40,10,4,4,15,12};
    for(int i=0;i<6;i++){
        u32 base=V(row+offsets[i]),bonus=V(p+offsets[i])/12;
        if(bonus>maximum[i])bonus=maximum[i];
        if(bonus<minimum[i])bonus=minimum[i];
        V(p+offsets[i])=base+bonus;
    }
    V(p+0x54)=V(p+0x58);V(p+0x68)=V(p+0x6c);
    if(V(p+8)==1)V(p)=job;
    V(p+0x38)=job;V(p+0x44)=V(row+0x44)|(1u<<job);
    if(east)set_samurai(p);
    V(p+0x80)|=0x40000000u;legacy_job_portrait(p,m);
    V(p+0x48)=1;V(p+0x4c)=0;V(p+0x50)=V(row+0x50);
    return 1;
}
/* +80 stores the eight stock specials and the existing prestige bit.
   Reserve bits 16..18 and 19..21 in the same per-person save record.
   Bit 22 marks owned choices. Refuse to overwrite other legacy payloads. */
#define LG_MARK 0x40000000u
#define LG_PICK 0x003f0000u
#define LG_EQUIPPED 0x00400000u
static const char *const lg_actions[]={"미선택","협공 표식","호위 교대","전파 교란","긴급 장전","재집결","발도 일섬"};
static const char *const lg_traits[]={"미선택","관측 사격","최후의 보루","증원 감시","예비 장갑","군기 계승","흘려치기"};
static const char *const lg_action_text[]={"",
 "협공 표식  /  최대 HP 1위 적에게 아군 3기 직격 시 추가 피해",
 "호위 교대  /  체력이 높은 아군이 2회 절반씩 분담",
 "전파 교란  /  적 2기 발사 3초 지연, 보스 1초",
 "긴급 장전  /  기체 3기 남은 장전 시간 절반",
 "재집결  /  사기 60% 보장, 이번 라운드 사기 보호",
 "발도 일섬  /  일본도 첫 직격에 추가 피해와 지연"};
static const char *const lg_trait_text[]={"",
 "관측 사격  /  빗나간 적에게 다른 아군 첫 공격 필중",
 "최후의 보루  /  HP 35% 이하 아군의 전사 1회 방지",
 "증원 감시  /  첫 적 증원 3기 발사 2초 지연",
 "예비 장갑  /  기체마다 첫 피해 최대 HP 8% 흡수",
 "군기 계승  /  첫 아군 전사 시 생존자 사기 20% 회복",
 "흘려치기  /  일본도 직격 후 다음 피해 40% 감소"};
static u32 lg_choice(u32 p,int passive){
 u32 bits=V(p+0x80),a=(bits>>16)&7,t=(bits>>19)&7;
 if(!(bits&LG_EQUIPPED)||!a||a>6||!t||t>6)return 0;
 return passive?t:a;
}
static int lg_picker(u32 parent,int passive){
 const char *const *info=passive?lg_trait_text:lg_action_text;
 int i=1;
 for(;;){
    const char *rows[]={info[i],info[i+1],info[i+2],i==1?"다음 3개 / 1페이지":"이전 3개 / 2페이지","돌아가기"};
    int n=scene_select(parent,passive?ART_GARRISON:91,rows,5);
    if(n<0||n>=4)return 0;
    if(n<3)return i+n;
    i=4-(i-1);
 }
}
static void lg_equip(u32 parent,u32 p){
 if(!p||!(V(p+0x80)&LG_MARK))return;
 u32 job=V(p+0x38),a=lg_choice(p,0),t=lg_choice(p,1);
 if(!a&&(V(p+0x80)&(LG_PICK|LG_EQUIPPED))){
    message(parent,"기존 능력 기록과 겹쳐 전술을 변경할 수 없습니다. 기존 기록은 유지됩니다.");return;
 }
 u32 rec=job==14?6:job==13?5:(job>=9&&job<=11)?4:job==8?3:(job==3||job==6||job==7||job==12)?2:1;
 for(;;){
    char first[88],act[96],trait[96];
    FMT(first,"%s 추천 / %s + %s",(const char *)(p+0x18),lg_actions[rec],lg_traits[rec]);
    FMT(act,"전술 변경 / %s",a?lg_action_text[a]:lg_actions[0]);
    FMT(trait,"특성 변경 / %s",t?lg_trait_text[t]:lg_traits[0]);
    const char *rows[]={first,act,trait,"선택 적용 / 군단장 임명 후 전투 중 T","나중에 선택 / 현재 전술 유지"};
    int r=scene_select(parent,ART_GARRISON,rows,5);
    if(r<0||r>=4)return;
    if(!r){a=t=rec;}
    else if(r==1||r==2){
        u32 k=lg_picker(parent,r==2);if(k){if(r==1)a=k;else t=k;}continue;
    }
    if(!a||!t){message(parent,"전술과 특성을 하나씩 선택하세요. 첫 줄을 누르면 추천 조합을 적용합니다.");continue;}
    int blade=a==6||t==6,gun=a==4||t==4;
    if(blade||gun){
        const char *confirm[]={blade&&gun?"일본도 사무라이와 기체 필요 / 적용":blade?"일본도 사무라이 필요 / 적용":"차량 또는 항공기 필요 / 적용","다시 선택"};
        if(scene_select(parent,ART_GARRISON,confirm,2)!=0)continue;
    }
    V(p+0x80)=(V(p+0x80)&~LG_PICK)|LG_EQUIPPED|(a<<16)|(t<<19);
    char result[160];
    FMT(result,"%s / %s + %s. 군단장일 때 전투 준비 중 T로 확인 후 다시 T로 발동합니다.",(const char *)(p+0x18),lg_actions[a],lg_traits[t]);
    message(parent,result);return;
 }
}
/* IDs 1..14 and 278 denote shared unit types. Only individual officers
   (including not-yet-hired interview templates) have a persistent star. */
enum { ROSTER_SORT=3, ROSTER_HIRE=4, ROSTER_REFRESH=-2 };
static u32 favorite_id(u32 p,int mode){
    if(!p||mode==2)return 0;
    if(mode==1){p=V(p+0x34);if(!p)return 0;}
    u32 id=V(p);
    if(mode==ROSTER_HIRE)return id>=256&&id<=268?id:0;
    return V(p+8)==3&&id>14&&id<=277?id:0;
}
static int favorite(EXSave *s,u32 id){
    return s&&id&&id<=277&&(s->favorites[id/32]&(1u<<(id%32)))!=0;
}
static void legacy_candidate(u32 p,u32 a,u32 start,u32 *count,u32 *list,u32 *groups,int equip,EXSave *s,int pinned){
    if(equip){
        if(!p||!alive(p)||(V(p+8)!=1&&V(p+8)!=3)||!(V(p+0x80)&LG_MARK)||V(p+0x38)<1||V(p+0x38)>14)return;
    }else if(!legacy_ok(p))return;
    if(favorite(s,favorite_id(p,0))!=pinned)return;
    if(*count>=start&&*count<start+3){list[*count-start]=p;groups[*count-start]=a;}
    ++*count;
}
static void legacy_menu(u32 parent,u32 t,int equip){
    u32 start=0,p=0,a=0;
    EXRuntime *runtime=exp_get(1);EXSave *s=runtime?&runtime->save:0;
    for(;;){
        u32 list[5]={0},groups[3],count=0;char lines[3][96];const char *choices[5];
        for(int pinned=1;pinned>=0;pinned--){
        for(int i=0;i<15;i++){
            u32 g=V(t+0x50654+4*i);if(!army_ok(g)||V(g+8)!=t)continue;
            for(int k=0;k<81;k++)legacy_candidate(V(g+0x60+4*k),g,start,&count,list,groups,equip,s,pinned);
            u32 chief=V(g+0x34);int found=0;
            for(int k=0;k<81;k++)if(V(g+0x60+k*4)==chief)found=1;
            if(!found)legacy_candidate(chief,g,start,&count,list,groups,equip,s,pinned);
        }
        for(int j=0;j<2;j++){u32 h=V(t+(j?0x50a58:0x50a4c)),node=h?V(h):0;
            for(int k=0;node&&node!=h&&k<10000;k++,node=V(node)){
                u32 q=V(node+8);if(q&&!V(q+0x10)&&!V(q+0x14))legacy_candidate(q,0,start,&count,list,groups,equip,s,pinned);
            }
        }
        }
        if(!count){message(parent,equip?"포룸에 전승한 대원이나 군단장을 데려오세요.":"포룸에 생존한 99레벨 대원이나 군단장이 필요합니다.");return;}
        int n=count-start<3?count-start:3;
        for(int i=0;i<n;i++){
            u32 q=list[i];
            if(equip)FMT(lines[i],"%s / %s + %s",(const char *)(q+0x18),lg_actions[lg_choice(q,0)],lg_traits[lg_choice(q,1)]);
            else FMT(lines[i],"%s / %s",(const char *)(q+0x18),legacy_jobs[V(q+0x38)]);
            choices[i]=lines[i];
        }
        int options=n;if(count>3)choices[options++]="다음 명단";choices[options++]="닫기";
        int pick=roster_pick(parent,ART_GARRISON,choices,options,list,ROSTER_SORT,equip?"전승 전술 / 군단장 효과":"전승 훈련 / 레벨 99");
        if(pick==ROSTER_REFRESH){start=0;continue;}
        if(pick<0||pick==options-1)return;
        if(pick==n){start=start+3<count?start+3:0;continue;}
        p=list[pick];a=groups[pick];break;
    }
    if(equip){lg_equip(parent,p);return;}
    for(int i=0;i<4;i++)if(V(p+0xb4+i*0x10c)){message(parent,"전승할 인물의 무기와 보조 장비를 먼저 해제하세요.");return;}
    if(a)for(int i=0;i<9;i++){u32 vehicle=V(a+0x3c+i*4);if(vehicle&&(V(vehicle+0x8c)==p||V(vehicle+0x90)==p)){message(parent,"탑승 장비에서 내린 뒤 전승하세요.");return;}}
    EXRuntime *rt=exp_get(0);int eastern=rt&&rt->save.east_stage==5;
    const char *routes[]={"보병 계열","전문 병과","돌아가기","사무라이"};
    int route=scene_select(parent,ART_GARRISON,routes,eastern?4:3);
    if(route==3&&eastern){
        const char *confirm[]={"사무라이 전승","취소"};
        scene_say(parent,91,"동방 전승","레벨 1로 전승합니다. 해병의 기본치에 전승 보정과 회피 20이 더해집니다. 일본도만 사용할 수 있습니다.");
        if(scene_select(parent,91,confirm,2)==0){
            if(we_legacy_apply(p,14))lg_equip(parent,p);
            else message(parent,"전승 조건을 확인하세요.");
        }
        return;
    }
    if(route<0||route>1)return;
    int first=route?8:1,last=route?13:7;
    for(int base=first;;){
        const char *rows[5];int jobs[3]={base,base+1,base+2};int n=last-base+1;if(n>3)n=3;
        for(int j=0;j<n;j++)rows[j]=legacy_jobs[base+j];
        rows[n]="다음 병과";rows[n+1]="돌아가기";
        int role=roster_jobs(parent,ART_GARRISON,rows,n+2,jobs,n,"전승할 병과 / 기본 능력 비교");
        if(role<0||role==n+1)return;
        if(role==n){base=base+n<=last?base+n:first;continue;}
        u32 job=base+role;char line[190];
        FMT(line,"%s / %s Lv1로 전승. 새 병과 기본치에 HP +20~40, 방어 +4~10, 명중·회피 +2~4, 사기 +5~15, 기량 +4~12. 경험치는 초기화됩니다.",(const char *)(p+0x18),legacy_jobs[job]);
        scene_say(parent,ART_GARRISON,"전승 확인",line);
        const char *ok[]={"전승 확정","취소"};
        if(scene_select(parent,ART_GARRISON,ok,2)==0){
            if(we_legacy_apply(p,job))lg_equip(parent,p);
            else message(parent,"전승 조건을 확인하세요.");
        }
        return;
    }
}

/* Old builds recorded the stat inheritance but no individual prestige flag.
   Let the owner identify an already-transferred commander in an old save. */
static void legacy_office(u32 parent,u32 t,EXRuntime *rt){
 int old=(rt->save.officer_letters&0x80000000u)!=0;
 const char *routes[]={"99레벨 전승 / 기존 기술 강화","전승 전술 / 액티브와 패시브 선택",old?"구버전 전승 기록 복구":"닫기","닫기"};
 int opt=scene_select(parent,ART_GARRISON,routes,3+old);
 if(opt==0||opt==1){legacy_menu(parent,t,opt);return;}if(!old||opt!=2)return;
 u32 army=choose_army(parent,t,-1);
 if(!army_ok(army)||V(army+8)!=t)return;
 u32 p=V(army+0x34),m=V(0x4880e8);
 if(!p||V(p)>SAMURAI_PERSON||!alive(p)||(V(p+8)!=3&&V(p+8)!=1)||V(p+0x38)<1||V(p+0x38)>14||!m||!V(m+4)||V(m)<V(p+0x38))return;
 if(V(p+0x80)&0x40000000u){message(parent,"이미 전승 효과를 사용할 수 있습니다.");return;}
 u32 base=class_record(m,V(p+0x38));if(!base)return;
 if(V(p+0x58)<V(base+0x58)+20||V(p+0x5c)<V(base+0x5c)+4||V(p+0x70)<V(base+0x70)+4){
   message(parent,"선택한 군단장은 이전 전승의 기본 능력 조건을 충족하지 않습니다.");return;
 }
 char line[200];FMT(line,"%s의 이전 전승 여부는 구버전 저장에서 식별할 수 없습니다. 직접 전승시킨 인물이 맞으면 기록을 복구하세요. 현재 레벨과 능력치는 유지됩니다.",(const char *)(p+0x18));
 scene_say(parent,ART_GARRISON,"이전 전승 확인",line);
 const char *confirm[]={"이 인물의 전승 복구","취소"};
 if(scene_select(parent,ART_GARRISON,confirm,2)==0){
    V(p+0x80)|=0x40000000u;legacy_job_portrait(p,m);message(parent,"전승 지휘 효과를 복구했습니다.");}
}
