/* Local units and world progression. No native pointers in the save extension. */
static const char *relics[]={"일식의 인장","거신의 철장","창공의 날개","황제의 휘장"};
static int dominion_news(u32 parent,EXSave *s){
 if(s->bulletin){
    const char *notes[]={"","포상금 50만 엘더. 해당 세력의 추가 보복 출격이 중단되며 점령한 본거지는 협약 수비로 전환됩니다.","여섯 전선이 잠잠해졌습니다. 종전 포상 500만 / 매월 국고 수입 50만.","연합군이 진지를 지켰습니다. 다시 출격할 수 있습니다.","전리품을 회수했습니다.","수비대가 패퇴해 주둔 단계가 하나 낮아졌습니다."};
    u32 event=s->bulletin;s->bulletin=0;
    if(event<=5)scene_say(parent,event==4?83:event==5?82:81,"전선 속보",notes[event]);return 1;
 }
 for(int k=0;k<2;k++)if(s->show[k]){
    char line[170];u32 city=s->show[k];s->show[k]=0;
    FMT(line,"%s에 %s이 도착했습니다. 광장에 불이 켜집니다.",town_name(city),route_names[6+k]);
    scene_say(parent,86,"순회 공연",line);
    scene_say(parent,47,"커튼콜","마지막 곡을 마치자 관객들이 일제히 박수를 보냅니다. 공연 수익 22,000 엘더가 정산 장부에 올랐습니다.");
    return 1;
 }
 return 0;
}
static int combat_ready(void){
 return !(G(81)||(G(82)&3)||G(19)||V(0x4880e0)||expedition_battle_active());
}
static int guard_job(const unsigned char *plan,int i){
 int job=(plan[i/2]>>((i&1)*4))&7;
 return job?job:i<9?5:i<19?6:2;
}
EXPORT u32 SC custom_guard(u32 t,const unsigned char *plan,u32 level){
 typedef u32 (SC *NewGuard)(u32,u32,u32,u32,u32);
 const int weapon[]={0,46,46,46,43,45,38,40};
 u32 a=((Allocate)0x450452)(0x55b0);if(!a)return 0;
 memset((void*)a,0,0x55b0);V(a)=12;V(a+4)=t;V(a+0x14)=15;V(a+0x55ac)=0x57454231;
 for(int i=0;i<31;i++){
    int j=guard_job(plan,i);
    if(!((NewGuard)A_PERSON)(a,i?i-1:39,j,level,weapon[j])){
       ((F1)A_DESTROY)(a);return 0;
    }
 }
 return a;
}
static void field_guard(u32 parent,EXRuntime *rt,u32 t){
 EXSave *s=&rt->save;u32 rank=s->militia[s->alert_city];
 if(!rank||rank>3||!combat_ready()||!V(0x4880e8)||!V(0x4880ec))return;
 u32 plan=s->tactics[s->alert_city];
 u32 a=plan==4?custom_guard(t,s->guards[s->alert_city],30+rank*15):((F3)A_ENEMY)(t,plan==1?6:plan==2?7:plan==3?8:40,30+rank*15);
 if(!a){message(parent,"현지 부대를 편성하지 못했습니다.");return;}
 /* Private placeholder number is never registered in a city or the player's army list. */
 V(a)=1;V(a+8)=t;V(a+0x14)=9;
 for(int i=0;i<81;i++){u32 p=V(a+0x60+4*i);if(p)V(p+0x10)=9;}
 s->defense_battle=s->field=s->raid_fighting=rt->raid_battle=1;
 if(!defense_start(s,a,rank)){
    V(a)=12;V(a+8)=0;V(a+0x14)=15;((F1)A_DESTROY)(a);
    s->defense_battle=s->field=s->raid_fighting=rt->raid_battle=0;
    message(parent,"방어전을 열 수 없습니다.");
 }
}
static void war_front(u32 parent,EXSave *s){
 EXRuntime *rt=exp_get(0);
 if(!rt||s->crown!=1){message(parent,s->crown?"연합 전쟁이 끝났습니다.":"먼저 제국을 선포하세요.");return;}
 const u32 profiles[]={21,25,24,26,28,27},levels[]={95,70,65,80,90,85};
 for(int base=0;;base=3-base){
    char lines[3][96];const char *opts[5];
    for(int j=0;j<3;j++){int k=base+j;FMT(lines[j],"%s Lv%d / %s",EX_RAIDS[profiles[k]-21].name,levels[k],(s->peace>>k)&1?"종전":"교전");opts[j]=lines[j];}
    opts[3]=base?"앞 전선 2/2":"다음 전선 1/2";opts[4]="닫기";
    int pick=scene_select(parent,81,opts,5);if(pick==3)continue;if(pick<0||pick>2)return;
    int k=base+pick;if(s->peace&(1u<<k)){
        scene_say(parent,81,town_name(raid_homes[k]),G(96)&(1u<<k)?"종전 / 협약 수비 중. 주력 군단을 철수할 수 있습니다.":"종전 / 보복 출격 중단. 본거지를 점령하면 협약 수비가 시작됩니다.");return;
    }
    u32 t=town(1),a=t?choose_army(parent,t,-1):0;
    if(!army_ok(a)||V(a+8)!=t||V(a+0x18)>=3||!combat_ready()){message(parent,"포룸의 전투군단으로 출격하세요.");return;}
    s->war=k+1;s->raid_fighting=rt->raid_battle=1;
    if(!((F2)A_BATTLE)(a,profiles[k]*256+levels[k])){
        s->war=s->raid_fighting=rt->raid_battle=0;message(parent,"출격 실패");
    }return;
 }
}
static void dominion_menu(u32 parent,EXSave *s){
 char line[192];int held=0;
 for(int i=0;i<6;i++)if(G(94)==0x43504e31u&&(G(96)&(1u<<i)))held++;
 int cleared=0,total=0;
 for(int j=0;j<6;j++)cleared+=(s->peace>>j)&1;
 for(int j=0;j<4;j++)total+=s->loot[j];
 char war[64],stash[64],empire[64];
 FMT(war,"연합 전쟁 / %d/6",cleared);
 FMT(stash,"전리품 / %d개",total);
 FMT(empire,"제국 선포 / %d/3",held>3?3:held);
 const char *rows[]={s->crown?"제국 현황":empire,war,stash,"국가 점령 / 영주","닫기"};
 int pick=scene_select(parent,80,rows,5);
 if(pick==3){nation_menu(parent,s);return;}
 if(pick==0){
    if(s->crown){scene_say(parent,s->crown==1?81:80,"제국 현황",s->crown==1?"월 10만 / 적색은 적 전선, 보라는 점령지입니다. 종전 후 회색은 미점령, 녹색은 협약 수비입니다.":"월 50만 / 녹색 깃발은 협약 수비, 회색은 미점령 본거지입니다.");return;}
    FMT(line,"본거지 %d/3곳 / 포룸 정부청사 %s / 자금 %d만 중 500만 사용. 선포하면 연합 전쟁이 시작됩니다.",held,town(1)&&facility(town(1),3)?"완공":"필요",V(resource(0))/10000);
    scene_say(parent,80,"건국 회의",line);
    if(held<3||!town(1)||!facility(town(1),3)||V(resource(0))<5000000)return;
    const char *opts[]={"500만 지불 / 건국","보류"};
    if(scene_select(parent,80,opts,2)==0&&V(resource(0))>=5000000&&!s->crown){
        V(resource(0))-=5000000;s->crown=1;
        scene_say(parent,80,"제국 선포","여섯 용병단이 연합했습니다. 포룸에서 전선을 선택하세요. 승리하면 보복이 멈추고 점령지 수비 비용이 면제됩니다.");
    }
 }else if(pick==1)war_front(parent,s);
 else if(pick==2){
    char labels[4][72];const char *items[5];
    for(int k=0;k<4;k++){FMT(labels[k],"%s / %d개",relics[k],s->loot[k]);items[k]=labels[k];}
    items[4]="닫기";int k=scene_select(parent,83,items,5);
    if(k<0||k>=4||!s->loot[k])return;
    u32 t=ui_town(parent);if(!t)t=town(1);if(!t)return;
    u32 a=choose_army(parent,t,-1);
    if(!army_ok(a)||V(a+8)!=t){message(parent,"현지 군단을 선택하세요.");return;}
    u32 m=V(0x4880ec);
    for(int j=0;j<80;j++){
        u32 slot=a+0x1a4+j*0x10c;if(V(slot))continue;
        if(m&&((T2)0x4162b0)(m,84+k,slot)){s->loot[k]--;FMT(line,"%s 획득 / 보관 중 %d개. 군단 가방에서 확인하세요.",relics[k],s->loot[k]);scene_say(parent,83,"전리품 인수",line);}
        else message(parent,"장비 자료를 확인하세요.");return;
    }
    message(parent,"군단 가방에 빈칸이 없습니다. 전리품은 보관됩니다.");
 }
}
/* Tavern-local copies live on its own cleanup list. Existing visitors remain
   first in that list for the stock bankroll write-back. */
EXPORT void SC we_inn_seat(u32 ui){
 if(!ui||!V(ui+0x50)||!town(1))return;
 EXRuntime *rt=exp_get(1);if(!rt)return;
 u32 city=V(V(ui+0x50)+4),head=V(ui+0xac);
 if(!head||!V(head+4)||V(V(head+4))!=head)return;
 for(int i=0;i<6;i++){u32 p=V(ui+0x88+4*i);if(p&&V(p)>=256&&V(p)<=276)return;}
 int n=0;
 for(int j=0;j<(city==1?13:8)&&n<3;j++){
    int i=city==1?(j+now()%13)%13:j;
    if(city==1?now()<i*5:(companies[i].inn!=city||rt->save.recruit_until[i]<=now()||(rt->save.contracts&(1u<<i))))continue;
    u32 row=city==1?officer_template(i):guest_row(i);
    if(!row||officer_owned(town(1),V(row)))continue;
    int slot=-1;
    for(int k=2;k<6;k++)if(!V(ui+0x88+4*k)){slot=k;break;}
    if(slot<0){if(n)break;slot=5;}
    u32 node=((Allocate)0x450452)(12+0x4e4);if(!node)return;
    u32 p=node+12;
    memcpy((void*)p,(void*)row,0x4e4);V(p+0xa4)=0;
    u32 tail=V(head+4);V(node)=head;V(node+4)=tail;V(node+8)=p;V(tail)=node;V(head+4)=node;V(ui+0xb0)++;
    if(!V(ui+0x88+4*slot))V(ui+0x60)++;
    V(ui+0x88+4*slot)=p;V(ui+0x64+4*slot)=0;n++;
 }
}
EXPORT u32 SC we_inn_sign(u32 ui,u32 p){
 if(!p||V(p)<256||V(p)>276)return 0;
 if(!ui||!V(ui+0x50)||!town(1))return 1;
 u32 id=V(p),city=V(V(ui+0x50)+4),i=id<269?id-256:id-269;
 EXRuntime *rt=exp_get(1);if(!rt)return 1;
 u32 fee=id<269?20000+i*5000:companies[i].fee;
 if(id<269?(city!=1||now()<i*5):(city!=companies[i].inn||rt->save.recruit_until[i]<=now()||(rt->save.contracts&(1u<<i))))return 1;
 if(officer_owned(town(1),id)){message(ui,"이미 계약했습니다.");return 1;}
 char line[120];FMT(line,"%s Lv%d / 계약금 %d 엘더 / 포룸 합류",(const char *)(p+0x18),V(p+0x48),fee);
 scene_say(ui,35+id-256,"영입 계약",line);
 const char *opts[]={"계약","취소"};if(scene_select(ui,35+id-256,opts,2)!=0)return 1;
 /* Tavern holds the player's cash until exit. Charge that wallet only on success. */
 u32 owner=V(ui+0xa0),wallet=owner?owner+0xa4:resource(0);
 if((int)V(wallet)<(int)fee||!sign_contract(town(1),id<269?officer_template(i):guest_row(i),0)){message(ui,"계약금과 명단을 확인하세요.");return 1;}
 V(wallet)-=fee;
 if(id>=269){rt->save.contracts|=1u<<i;rt->save.prison&=~(1u<<i);rt->save.recruit_until[i]=0;}
 scene_say(ui,88,"계약 성사","포룸 막사에 합류했습니다.");return 1;
}
/* Independent parties use the same half-scale town positions as the stock minimap. */
typedef void (TC *RouteBox)(u32,int,int,int,int,int,int);
EXPORT void SC we_route_map(u32 panel){
 if(!panel||!world()||!MAIN_HWND||V(0x4880e0))return;
 u32 mini=V(panel+0x38),surface=V(panel+0x14);
 if(!surface||!mini||V(mini)!=0x460a6c||V(mini+0x28)!=world())return;
 EXRuntime *rt=exp_get(0);if(!rt)return;
 EXSave *s=&rt->save;int locked=0;
 for(int i=0;i<8;i++){
    if(!s->route[i])continue;
    u32 src=town_actor((s->origin[i]&255)?(s->origin[i]&255):1),dst=town_actor(s->route[i]);
    if(!src||!dst)continue;
    int hours=(i<3?12:i<6?9:10)*24;
    int remain=(int)(s->arrival[i]*24-V(0x48d388));
    if(remain<0)remain=0;if(remain>hours)remain=hours;
    if(i>=6&&(s->origin[i]&255)>1)remain=remain>hours-24?hours:remain*hours/(hours-24);
    int x=((int)V(src+0x34)*remain+(int)V(dst+0x34)*(hours-remain))/(2*hours)+(int)V(mini+0x3c);
    int y=((int)V(src+0x38)*remain+(int)V(dst+0x38)*(hours-remain))/(2*hours)+(int)V(mini+0x40);
    if(x<2||y<2||x>93||y>74)continue;
    x+=(int)V(mini+4)-(int)V(panel+4);y+=(int)V(mini+8)-(int)V(panel+8);
    if(x<2||y<2||x+2>=(int)V(panel+12)||y+2>=(int)V(panel+16))continue;
    if(!locked){((u32 (TC *)(u32))0x403a70)(surface);locked=1;}
    ((RouteBox)0x403f90)(surface,x-2,y-2,x+2,y+2,0,0);
    ((RouteBox)0x403f90)(surface,x-1,y-1,x+1,y+1,i<3?0xd2:i<6?0xa0:182,0);
 }
 if(locked)((u32 (TC *)(u32))0x403a90)(surface);
}

/* Battle actors have been constructed and initialized before we hold the rear
   guard. The board owns them again before any stock result or cleanup pass. */
EXPORT void SC we_reserves(u32 b,u32 step){
 if(!b||!V(b+0x50)||V(V(b+0x50)+0x55ac)!=0x57454231||!MAIN_HWND||!world())return;
 EXRuntime *rt=exp_get(0);if(!rt)return;
 if(step==0){
    if(rt->save.wave!=1||!rt->raid_battle||rt->reserve_board)return;
    u32 n=0;
    for(int i=80;i>=0&&n<2;i--){
        u32 slot=b+0x36c+4*i,a=V(slot);
        if(!a||a==V(b+0x204)||V(a+8)!=V(b+0x50)||!V(a+0x138))continue;
        rt->reserve_slot[n]=slot;rt->reserve_unit[n]=a;n++;
        V(slot)=0;
    }
    if(n)rt->reserve_board=b;
    return;
 }
 if(rt->reserve_board!=b)return;
 if(step==1&&V(b+0x1e0)<2&&V(b+0x204)&&V(V(b+0x204)+0x138))return;
 for(int i=0;i<2;i++){
    u32 slot=rt->reserve_slot[i],unit=rt->reserve_unit[i];
    if(unit&&slot>=b+0x36c&&slot<b+0x4b0&&!V(slot))V(slot)=unit;
    rt->reserve_slot[i]=rt->reserve_unit[i]=0;
 }
 rt->reserve_board=0;
}

/* World camera uses pixel coordinates, town positions are 32-pixel tiles.
   Draw non-interactive carriages on the game surface before its child windows. */
static int party_point(EXSave *s,int i,u32 camera,int *x,int *y,int *left,int *span){
    u32 src=town_actor((s->origin[i]&255)?(s->origin[i]&255):1),dst=town_actor(s->route[i]);
    if(!src||!dst)return 0;
    int hours=(i<3?12:i<6?9:10)*24;
    int remain=(int)(s->arrival[i]*24-V(0x48d388));
    if(remain<0)remain=0;if(remain>hours)remain=hours;
    if(i>=6&&(s->origin[i]&255)>1)remain=remain>hours-24?hours:remain*hours/(hours-24);
    *x=32*((int)V(src+0x34)*remain+(int)V(dst+0x34)*(hours-remain))/hours+8-(int)V(camera+8);
    *y=32*((int)V(src+0x38)*remain+(int)V(dst+0x38)*(hours-remain))/hours+8-(int)V(camera+12);
    *left=remain;*span=hours;
    return V(src+0x34)>V(dst+0x34)?-1:1;
}
/* The last six days of a leg move to the next camp. Keep a single
   rendezvous for the native army picker until the month changes. */
static int patrol_point(int i,u32 cam,int *x,int *y){
 if(!cam||!patrol_xy(i,x,y))return 0;
 *x+=20-(int)V(cam+8)-(i%2?0:14);
 *y+=17-(int)V(cam+12)+(i>=4?13:0);
 return 1;
}
static void march_order(u32 parent,EXRuntime *rt){
 EXSave *s=&rt->save;int x,y;
 if(!march_xy(s,&x,&y))return;
 u32 a=field_interceptor(x,y);
 char line[160];
 u32 ac=march_find(),force=ac?V(ac+0x808):0;
 if(force)FMT(line,"%s %s / Lv%d · %d명 · 차량 %d대 / %d일 남음. 두 칸 이내에서 요격 가능.",
   town_name(s->alert_city),march_data(ac)->progress==144?"포위 중":"진군 중",20+10*march_data(ac)->rank,
   V(force+0x1c),V(force+0x20),s->alert_end-now());
 else FMT(line,"%s 진군 대기 / %d일 남음. 도시에서 방어할 수 있습니다.",town_name(s->alert_city),s->alert_end-now());
 scene_say(parent,81,town_name(raid_homes[s->invader-1]),line);
 if(!a||!combat_ready())return;
 char label[56];FMT(label,"제%d군단 요격",V(a+0x14));
 const char *rows[]={label,"통과"};
 if(scene_select(parent,82,rows,2)!=0||!combat_ready()||!march_xy(s,&x,&y)||field_interceptor(x,y)!=a)return;
 u32 rank=s->militia[s->alert_city];if(!rank||rank>3)return;
 rt->raid_battle=s->raid_fighting=s->defense_battle=1;
 if(!defense_start(s,a,rank)){
   rt->raid_battle=s->raid_fighting=s->defense_battle=0;message(parent,"요격을 시작할 수 없습니다.");
 }
}
EXPORT u32 SC we_party_pick(u32 parent,u32 event){
 if(!event||!(V(event+0x14)&2)||!parent||V(parent)!=0x461954||!V(parent+0x38)||!MAIN_HWND||!world()||
    (G(82)&(AUTO_BUSY|3))||G(19)||V(0x4880e0)||expedition_battle_active())return 0;
 EXRuntime *rt=exp_get(0);if(!rt)return 0;
 EXSave *s=&rt->save;
 int px=V(event),py=V(event+4),which[8],n=0;
 for(int i=0;i<8;i++){
    int x,y,t,h;
    if(!s->route[i]||!party_point(s,i,V(parent+0x38),&x,&y,&t,&h))continue;
    if(x<0||y<0||x+16>=(int)V(parent+12)||y+14>=(int)V(parent+16))continue;
    if(px>=x&&px<x+16&&py>=y&&py<y+13)which[n++]=i;
 }
 if(!n){
    int mx,my;
    if(march_xy(s,&mx,&my)){
      mx+=8-(int)V(V(parent+0x38)+8);my-=14+(int)V(V(parent+0x38)+12);
      if((px>=mx&&px<mx+14&&py>=my&&py<my+13)||
        (march_find()&&px>=mx-8&&px<mx+24&&py>=my+13&&py<my+45)){
        G(82)|=AUTO_BUSY;march_order(parent,rt);G(82)&=~AUTO_BUSY;return 1;
      }
    }
    for(int i=7;i>=0;i--){
        int x,y;
        if((s->contracts&(1u<<i))||s->recruit_until[i]>now()||!patrol_point(i,V(parent+0x38),&x,&y))continue;
        if(x<0||y<0||x+14>=(int)V(parent+12)||y+13>=(int)V(parent+16))continue;
        if(px<x||px>=x+14||py<y||py>=y+13)continue;
        G(82)|=AUTO_BUSY;company_meet(parent,rt,i);G(82)&=~AUTO_BUSY;return 1;
    }
    return 0;
 }
 G(82)|=AUTO_BUSY;
 int pick=0;
 if(n>1){
    const char *names[5];
    for(int base=0;;){
        int count=n-base;if(count>3)count=3;
        for(int j=0;j<count;j++)names[j]=route_names[which[base+j]];
        names[count]="다음 부대";names[count+1]="취소";
        pick=scene_select(parent,85,names,count+2);
        if(pick==count){base+=count;if(base>=n)base=0;continue;}
        pick=pick>=0&&pick<count?base+pick:-1;break;
    }
 }
 if(pick>=0)manage_party(parent,s,which[pick]);
 G(82)&=~AUTO_BUSY;return 1;
}
static void route_field(u32 parent,u32 surface){
 u32 camera=V(parent+0x38);
 if(!camera||!MAIN_HWND)return;
 EXRuntime *rt=exp_get(0);if(!rt)return;
 EXSave *s=&rt->save;
 const char *wagon[]={"      xx        ","      xCCC      ","      x         ","   xxxxxxxx     ","  xWWWWWWWWx    "," xWCCCCCCCCWx   "," xCCCCCCCCCCx   "," xWWWWWWWWWWx   "," xxxxxxxxxxxx   "," xGGGGGGGGGGxxx "," xxxxxxxxxxxxxx ","  xWWx   xWWx   ","  xxxx   xxxx   "};
 int locked=0;
 /* Anchor flags above the town; shields below. No hit region is added. */
 const char *flag[]={" xx           ","xGGx          "," xx xxxxxxx   "," xCxCCCCCCCxxx"," xCxCWCCCWCxx "," xCxCWWWWWCx  "," xCxCCGGGCCxx "," xCxCCCCCCCxxx"," xCxxxxxxxx   "," xGx          "," xGx          "," xGx          "," xxx          "};
 const char *shield[]={"     xxxx     ","  xxxGGGGxxx  "," xGGGxxxxGGGx "," xGxWCCCCWxGx "," xGxCWCCWCxGx "," xGxCCWWCCxGx "," xGxCWCCWCxGx ","  xGWCCCCWGx  ","  xGxCCCCxGx  ","   xGGxxGGx   ","    xxGGxx    ","      xx      ","              "};
 for(int j=0;j<15;j++){
    int march=j==14,home=j<6,i=march?0:home?j:j-6,x,y;
    if(march){
       if(!march_xy(s,&x,&y))continue;
       x+=8-(int)V(camera+8);y-=14+(int)V(camera+12);
    }else if(home){
       if((G(94)!=0x43504e31u||!(G(96)&(1u<<i)))&&!s->crown)continue;
       u32 point=town_actor(raid_homes[i]);if(!point)continue;
       x=32*(int)V(point+0x34)+2-(int)V(camera+8);
       y=32*(int)V(point+0x38)-13-(int)V(camera+12);
    }else if((s->contracts&(1u<<i))||now()<s->recruit_until[i]||!patrol_point(i,camera,&x,&y))continue;
    if(x<0||y<0||x+14>=(int)V(parent+12)||y+13>=(int)V(parent+16))continue;
    if(!locked){((u32 (TC *)(u32))0x403a70)(surface);locked=1;}
    x+=(int)V(surface+0x48);y+=(int)V(surface+0x4c);
    int pitch=V(surface+0x6c);unsigned char *px=(unsigned char*)V(surface+0x50);
    if(!px||pitch<14||x<0||y<0||x+14>pitch||x<(int)V(surface+0x54)||y<(int)V(surface+0x58)||x+14>(int)V(surface+0x5c)||y+13>(int)V(surface+0x60))continue;
    int pacified=home&&s->crown&&(s->peace&(1u<<i));
    int occupied=home&&G(94)==0x43504e31u&&(G(96)&(1u<<i));
    int dye=march?182:!home?127:!occupied?(pacified?255:127):pacified?87:s->crown?182:114;
    for(int r=0;r<13;r++)for(int c=0;c<14;c++){
        char a=((home||march)?flag:shield)[r][c];if(a!=' ')px[(y+r)*pitch+x+c]=a=='x'?1:a=='W'?0xa0:a=='G'?0xd2:dye;
    }
 }
 for(int i=0;i<8;i++){
    if(!s->route[i])continue;
    int x,y,remain,hours;
    int reverse=party_point(s,i,camera,&x,&y,&remain,&hours);
    if(!reverse)continue;
    if(x<0||y<0||x+16>=(int)V(parent+12)||y+14>=(int)V(parent+16))continue;
    if(!locked){((u32 (TC *)(u32))0x403a70)(surface);locked=1;}
    int left=x+(int)V(surface+0x48),top=y+(int)V(surface+0x4c);
    int pitch=V(surface+0x6c);unsigned char *pixels=(unsigned char*)V(surface+0x50);
    if(!pixels||pitch<16||left<0||top<0||left+16>pitch||left<(int)V(surface+0x54)||top<(int)V(surface+0x58)||left+16>(int)V(surface+0x5c)||top+14>(int)V(surface+0x60))continue;
    /* At a performance stop, show two dancers on the town tile for one day. */
    if(i>=6&&(s->origin[i]&255)>1&&remain>hours-24){
        NoticeApi api;
        int beat=notice_api(&api)?(api.ticks()/300)&1:0;
        for(int q=0;q<2;q++){
            int x0=left+4+7*q,y0=top+1+(beat^q);
            for(int k=0;k<3;k++)for(int j=-1;j<=1;j++)
                pixels[(y0+k)*pitch+x0+j]=k?0xd2:1;
            for(int k=3;k<9;k++)for(int j=-(k/3);j<=k/3;j++)
                pixels[(y0+k)*pitch+x0+j]=q?182:127;
            for(int j=1;j<=3;j++){
                pixels[(y0+4+(beat?-j:j))*pitch+x0+j]=0xd2;
                pixels[(y0+4+(beat?j:-j))*pitch+x0-j]=0xd2;
            }
            for(int k=9;k<11;k++){
                pixels[(y0+k)*pitch+x0-1]=0xa0;
                pixels[(y0+k)*pitch+x0+1]=0xa0;
            }
        }
        continue;
    }
    for(int r=0;r<13;r++)for(int c=0;c<16;c++){
        char ink=wagon[r][c];if(ink==' ')continue;
        int col=reverse<0?15-c:c;
        pixels[(top+r)*pitch+left+col]=ink=='x'?1:ink=='W'?0xa0:ink=='G'?0xd2:i<3?0xd2:i<6?114:182;
    }
 }
 if(locked)((u32 (TC *)(u32))0x403a90)(surface);
}
