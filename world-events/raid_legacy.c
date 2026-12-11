/* Late-campaign activities. Persistent data contains only values and town IDs. */
static const u32 raid_homes[]={63,65,66,67,69,71};
static const char *legacy_jobs[]={"","동원병","경보병","중보병","장갑척탄병","해병","장갑보병","중장갑보병","과학자","파일럿","드라이버","기술자","건축가","댄서"};

static int raid_faction(u32 home){
    for(int i=0;i<6;i++)if(raid_homes[i]==home)return i;
    return -1;
}
static void raid_count_levels(u32 army,u32 *sum,u32 *count){
    for(int k=0;k<81;k++){
        u32 p=V(army+0x60+4*k);
        if(p&&V(p+0x48)>0&&V(p+0x48)<=99){*sum+=V(p+0x48);++*count;}
    }
}
EXPORT void SC we_raid_contact(u32 player,u32 foe){
    EXRuntime *rt=exp_get(0);
    if(rt){rt->order_board=0;rt->order=0;rt->enemy_home=0;rt->enemy_level=0;}
    if(!player||!foe||V(player)!=1||!V(foe+4)||V(foe+0x55ac)==0x57454231)return;
    u32 home=V(foe+4),id=V(home+4);
    if(raid_faction(id)<0||V(foe)!=id-51)return;
    if(!rt)rt=exp_get(1);
    if(!rt)return;
    u32 sum=0,count=0;
    raid_count_levels(foe,&sum,&count);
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
    u32 id=V(V(foe+4)+4),avg=rt->enemy_level;
    int faction=raid_faction(id);
    if(faction<0||V(foe)!=id-51||id!=rt->enemy_home||!avg||V(foe+0x55ac)==0x57454231)return;
    rt->enemy_home=rt->enemy_level=0;
    if(s->pressure[faction]<4)s->pressure[faction]++;
    if(s->pressure[faction]<4||s->raid_kind||now()<s->raid_after||exp_random(s)%100>=12)return;
    u32 city=0,a=V(foe+8);
    if(a&&V(a+4)>=2&&V(a+4)<=62)city=V(a+4);
    if(!city)city=25+exp_random(s)%3;
    raid_set(s,id==63?1+exp_random(s)%2:1,city,avg+5);
    s->pressure[faction]=0;s->raid_origin=id;
}
static void raid_monthly(EXRuntime *rt){
    EXSave *s=&rt->save;u32 month=now()/30+1;
    if(s->raid_month==month)return;
    s->raid_month=month;
    if(s->raid_kind||now()<s->raid_after)return;
    u32 best=0;
    for(int i=0;i<4;i++)if(s->ruins[i].used)best=75;
    if(!best)return;
    if(exp_random(s)%100>=15)return;
    const int sites[]={25,26,27,EX_RUINS[0].town,EX_RUINS[1].town,EX_RUINS[2].town};
    u32 city=sites[exp_random(s)%6];
    if(town(city))raid_set(s,3,city,85+exp_random(s)%6);
}
/* Old saves stored 1 or 2 for every faction. Resolve the stored home at
   presentation and at dispatch so a pending raid keeps its town and level. */
static const EXRaid *raid_roster(const EXSave *s){
    if(s->raid_kind==3)return &EX_RAIDS[2];
    if(s->raid_origin==63)return &EX_RAIDS[s->raid_kind==2?1:0];
    for(unsigned i=3;i<sizeof(EX_RAIDS)/sizeof(EX_RAIDS[0]);i++)
        if(EX_RAIDS[i].home==s->raid_origin)return &EX_RAIDS[i];
    return &EX_RAIDS[s->raid_kind==2?1:0];
}
static void raid_report(u32 parent,const EXSave *s){
    const EXRaid *r=raid_roster(s);char line[300];
    FMT(line,"%s 방면 / 적 Lv%d / %s. 해당 도시에 전투군단을 주둔시킨 뒤 레이드 출격을 선택하세요.",town_name(s->raid_town),s->raid_level,r->roster);
    scene_say(parent,s->raid_kind==3?34:ART_GARRISON,r->name,line);
}
static void raid_menu(u32 parent,EXRuntime *rt){
    EXSave *s=&rt->save;
    if(!s->raid_kind){message(parent,"현재 출현한 레이드가 없습니다.");return;}
    raid_report(parent,s);
    u32 t=town(s->raid_town);if(!t)return;
    u32 a=choose_army(parent,t,-1);
    if(!army_ok(a)||V(a+8)!=t||V(a+0x18)>=3){message(parent,"목표 도시에 아군 전투군단이 필요합니다.");return;}
    if(G(81)||(G(82)&3)||G(19)||V(0x4880e0)||expedition_battle_active())return;
    const char *rows[]={"레이드 출격","돌아가기"};
    if(scene_select(parent,s->raid_kind==3?34:ART_GARRISON,rows,2)!=0)return;
    rt->raid_battle=s->raid_fighting=1;
    if(!((F2)A_BATTLE)(a,raid_roster(s)->profile*256+s->raid_level)){
        rt->raid_battle=s->raid_fighting=0;message(parent,"전투를 시작하지 못했습니다. 편성을 확인하세요.");
    }
}
static int legacy_ok(u32 p){
    return p&&alive(p)&&(V(p+8)==1||V(p+8)==3)&&V(p+0x48)==99&&V(p+0x38)>=1&&V(p+0x38)<=13;
}
/* The save format ends at +a8. Sprite handles belong to the current
   process; restore them from the selected job's native character template. */
static void legacy_job_portrait(u32 p,u32 m){
 if(!p||!(V(p+0x80)&0x40000000u)||!m||!V(m+4))return;
 u32 job=V(p+0x38);if(job<1||job>13||job>V(m))return;
 u32 row=V(m+4)+(job-1)*0x4e4;
 if(V(row+0x38)!=job||!V(row+0xa8))return;
 if(V(p+8)==1)V(p+0xa8)=V(row+0xa8);
 V(p+0xac)=V(row+0xac);V(p+0xb0)=V(row+0xb0);
}
EXPORT void SC we_restore_job_portrait(u32 p){
 legacy_job_portrait(p,V(0x4880e8));
}
EXPORT u32 SC we_legacy_apply(u32 p,u32 job){
    if(!legacy_ok(p)||job<1||job>13)return 0;
    u32 m=V(0x4880e8);
    if(!m||!V(m+4)||V(m)<job)return 0;
    u32 row=V(m+4)+(job-1)*0x4e4;
    if(V(row+0x38)!=job||!V(row+0x50))return 0;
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
    V(p+0x80)|=0x40000000u;legacy_job_portrait(p,m);
    V(p+0x48)=1;V(p+0x4c)=0;V(p+0x50)=V(row+0x50);
    return 1;
}
static void legacy_candidate(u32 p,u32 a,u32 start,u32 *count,u32 *list,u32 *groups){
    if(!legacy_ok(p))return;
    if(*count>=start&&*count<start+3){list[*count-start]=p;groups[*count-start]=a;}
    ++*count;
}
static void legacy_menu(u32 parent,u32 t){
    u32 start=0,p=0,a=0;
    for(;;){
        u32 list[3],groups[3],count=0;char lines[3][96];const char *choices[5];
        for(int i=0;i<15;i++){
            u32 g=V(t+0x50654+4*i);if(!army_ok(g)||V(g+8)!=t)continue;
            for(int k=0;k<81;k++)legacy_candidate(V(g+0x60+4*k),g,start,&count,list,groups);
            u32 chief=V(g+0x34);int found=0;
            for(int k=0;k<81;k++)if(V(g+0x60+k*4)==chief)found=1;
            if(!found)legacy_candidate(chief,g,start,&count,list,groups);
        }
        for(int j=0;j<2;j++){u32 h=V(t+(j?0x50a58:0x50a4c)),node=h?V(h):0;
            for(int k=0;node&&node!=h&&k<10000;k++,node=V(node)){
                u32 q=V(node+8);if(q&&!V(q+0x10)&&!V(q+0x14))legacy_candidate(q,0,start,&count,list,groups);
            }
        }
        if(!count){message(parent,"포룸에 생존한 99레벨 대원이나 군단장이 필요합니다.");return;}
        int n=count-start<3?count-start:3;
        for(int i=0;i<n;i++){FMT(lines[i],"%s / %s", (const char *)(list[i]+0x18),legacy_jobs[V(list[i]+0x38)]);choices[i]=lines[i];}
        int options=n;if(count>3)choices[options++]="다음 명단";choices[options++]="닫기";
        int pick=scene_select(parent,ART_GARRISON,choices,options);
        if(pick<0||pick==options-1)return;
        if(pick==n){start=start+3<count?start+3:0;continue;}
        p=list[pick];a=groups[pick];break;
    }
    for(int i=0;i<4;i++)if(V(p+0xb4+i*0x10c)){message(parent,"전승할 인물의 무기와 보조 장비를 먼저 해제하세요.");return;}
    if(a)for(int i=0;i<9;i++){u32 vehicle=V(a+0x3c+i*4);if(vehicle&&(V(vehicle+0x8c)==p||V(vehicle+0x90)==p)){message(parent,"탑승 장비에서 내린 뒤 전승하세요.");return;}}
    const char *routes[]={"보병 계열","전문 병과","돌아가기"};
    int route=scene_select(parent,ART_GARRISON,routes,3);if(route<0||route>1)return;
    int first=route?8:1,last=route?13:7;
    for(int base=first;;){
        const char *rows[5];int n=last-base+1;if(n>3)n=3;
        for(int j=0;j<n;j++)rows[j]=legacy_jobs[base+j];
        rows[n]="다음 병과";rows[n+1]="돌아가기";
        int role=scene_select(parent,ART_GARRISON,rows,n+2);
        if(role<0||role==n+1)return;
        if(role==n){base=base+n<=last?base+n:first;continue;}
        u32 job=base+role;char line[190];
        FMT(line,"%s / %s Lv1로 전승. 새 병과 기본치에 HP +20~40, 방어 +4~10, 명중·회피 +2~4, 사기 +5~15, 기량 +4~12. 경험치는 초기화됩니다.",(const char *)(p+0x18),legacy_jobs[job]);
        scene_say(parent,ART_GARRISON,"전승 확인",line);
        const char *ok[]={"전승 확정","취소"};
        if(scene_select(parent,ART_GARRISON,ok,2)==0)
            message(parent,we_legacy_apply(p,job)?"전승을 마쳤습니다. 새 병과로 다시 성장합니다.":"전승 조건을 확인하세요.");
        return;
    }
}

/* Old builds recorded the stat inheritance but no individual prestige flag.
   Let the owner identify an already-transferred commander in an old save. */
static void legacy_office(u32 parent,u32 t,EXRuntime *rt){
 if(!(rt->save.officer_letters&0x80000000u)){legacy_menu(parent,t);return;}
 const char *routes[]={"99레벨 전승","구버전 전승 기록 복구","닫기"};
 int opt=scene_select(parent,ART_GARRISON,routes,3);
 if(opt==0){legacy_menu(parent,t);return;}if(opt!=1)return;
 u32 army=choose_army(parent,t,-1);
 if(!army_ok(army)||V(army+8)!=t)return;
 u32 p=V(army+0x34),m=V(0x4880e8);
 if(!p||V(p)>255||!alive(p)||(V(p+8)!=3&&V(p+8)!=1)||V(p+0x38)<1||V(p+0x38)>13||!m||!V(m+4)||V(m)<V(p+0x38))return;
 if(V(p+0x80)&0x40000000u){message(parent,"이미 전승 효과를 사용할 수 있습니다.");return;}
 u32 base=V(m+4)+(V(p+0x38)-1)*0x4e4;
 if(V(p+0x58)<V(base+0x58)+20||V(p+0x5c)<V(base+0x5c)+4||V(p+0x70)<V(base+0x70)+4){
   message(parent,"선택한 군단장은 이전 전승의 기본 능력 조건을 충족하지 않습니다.");return;
 }
 char line[200];FMT(line,"%s의 이전 전승 여부는 구버전 저장에서 식별할 수 없습니다. 직접 전승시킨 인물이 맞으면 기록을 복구하세요. 현재 레벨과 능력치는 유지됩니다.",(const char *)(p+0x18));
 scene_say(parent,ART_GARRISON,"이전 전승 확인",line);
 const char *confirm[]={"이 인물의 전승 복구","취소"};
 if(scene_select(parent,ART_GARRISON,confirm,2)==0){V(p+0x80)|=0x40000000u;legacy_job_portrait(p,m);message(parent,"전승 지휘 효과를 복구했습니다.");}
}
