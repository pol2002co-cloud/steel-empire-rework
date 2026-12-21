/* Prices are in 100-gelder units. One CargoHold per Forum legion.
   The 11 markets have separate supply shocks, shared across local towns. */
typedef struct {const char *name;int base,producer,buyer;} Commodity;
static const Commodity wares[GOODS]={
    {"비단",120,1,8},{"향신료",254,3,6},{"차 잎",86,5,11},{"도자기",182,2,9},
    {"염료",155,4,7},{"모피",230,10,3},{"유리 공예",328,8,1},{"회중시계",416,6,5},
    {"포도주",164,0,3},{"천일염",78,0,10},{"커피콩",135,0,2},{"올리브유",118,0,8},
    {"양모",102,0,5},{"진주",336,0,4},{"은괴",285,0,7},{"화약",192,0,11},
    {"황동 나침반",241,0,9},{"약초",96,0,6},{"향수",215,0,1},{"사탕수수",84,0,7},
    {"흑단",158,0,2},{"설원 수정",372,0,3},{"청강석",298,0,8},{"공국 훈장",405,0,1}
};
static int trade_destination(u32 t){
    if(!t)return 0;
    if(t==town(1))return 1;
    u32 id=V(t+4),flags=V(t+0x10);
    if(id<2||id>62||id==28||(flags&1))return 0;
    if(country(t)!=6)return !(flags&2);
    /* Eposos is a capital even after liberation. Do not bypass the story siege. */
    if((flags&2)&&id!=27)return 0;
    if(G(11)==10)return 1;
    if(G(11)||id<25||id>27)return 0;
    EXRuntime *rt=exp_get(0);
    return rt&&axeros_stage(&rt->save)>id-25;
}
static int trade_region(u32 t){
    if(t==town(1))return 1;
    int c=country(t);
    return c>=1&&c<=11?c:1+V(t+4)%11;
}
/* Two bits per region. The upper ten hold lifetime merchant fame. */
static int guild_level(const EXSave *s,u32 t){
    return t?(s->guilds>>(2*(trade_region(t)-1)))&3:0;
}
static int guild_fame(const EXSave *s){return s->guilds>>22;}
static int guild_need(int level){return level==1?20:level==2?80:0;}
static int guild_fee(int level){return level==0?50000:level==1?120000:level==2?240000:0;}
static int market_stock(u32 t,int g){
    /* Indexed by town.dat id. 28 is the non-trading airport. */
    static const unsigned char local[63][2]={
    {0,0},{8,12},{8,16},{9,12},{11,17},{12,19},{10,16},
    {10,14},{10,17},{19,18},{10,11},{13,18},{10,19},{9,10},{14,18},{17,19},
    {15,14},{14,17},{15,12},
    {18,11},{8,11},{8,18},{19,11},{13,11},{8,17},
    {9,14},{12,14},{16,14},{0,0},{15,9},{12,17},
    {13,16},{9,11},{13,9},{20,13},
    {15,16},{10,8},{20,15},{8,13},{13,10},{16,11},{8,14},{20,9},{13,15},{15,17},{16,18},
    {20,12},{20,14},{11,14},{15,8},{10,12},{18,17},{16,12},
    {20,18},{14,13},{15,10},{16,17},
    {20,19},{10,20},{16,9},{13,19},{16,19},{20,16}
    };
    u32 id=t?V(t+4):0;
    if(!id||id>62||id==28||g<0||g>=GOODS)return 0;
    return g<TRADE_BASE||local[id][0]==g||local[id][1]==g||(g>=21&&id==g+4);
}
static int market_producer(u32 t,int g){
    return g<TRADE_BASE?trade_region(t)==wares[g].producer:market_stock(t,g);
}
static int market_buyer(u32 t,int g){
    return trade_region(t)==wares[g].buyer&&!market_producer(t,g);
}
/* Each town places one ten-day import order. Skip local goods so the
   higher bid rewards transport and never creates same-counter arbitrage. */
static int market_days(u32 day){return 10-day%10;}
static int market_festival(u32 t,int g,u32 day){
    if(!t||g<TRADE_BASE||g>=GOODS)return 0;
    u32 period=day/10,city=V(t+4);
    int wanted=TRADE_BASE+(city+period*5)%(GOODS-TRADE_BASE);
    while(market_stock(t,wanted))wanted=wanted+1<GOODS?wanted+1:TRADE_BASE;
    return g==wanted?25+10*((city+period)%3):0;
}
static int market_bonus(const EXSave *s,u32 t,int g,u32 day){
    int bonus=market_festival(t,g,day);
    return bonus&&guild_level(s,t)==3?bonus+20:bonus;
}
static const char *market_reason(u32 t,int g,u32 day){
    static const char *const reasons[GOODS-TRADE_BASE]={
    "왕실연회","소금비축","상인총회","풍년제","동계징집","혼례철","조폐발주","군수발주",
    "함대정비","긴급구호","궁정무도","과자축제","조선특수","수정전시","제철특수","서훈식"
    };
    return market_festival(t,g,day)?reasons[g-TRADE_BASE]:"";
}
/* Each region has a staple in short supply and a different surplus each
   week. Seasons, daily local fluctuations and prices require no saved RNG. */
static int market_shock(int region_id,int good,u32 week){
    int scarce=(week*5+region_id*3+week/8)%8;
    if(good==scarce)return 15;
    if(good==(scarce+3)%8)return -13;
    return 0;
}
static int market_season(int g,u32 day){
    static const signed char cycle[12]={-8,-6,-4,-2,1,4,7,9,7,4,0,-4};
    return cycle[(day/30+5*g)%12];
}
static int market_baseline(const EXSave *s,u32 t,int good,u32 day){
    const Commodity *m=wares+good;
    int c=trade_region(t),city=V(t+4);
    u32 week=day/7;
    int rate=market_producer(t,good)?67:c==m->buyer?146:89+(c*19+good*23)%24;
    rate+=(int)((city*13+good*17)%15)-7;
    rate+=market_season(good,day)+market_shock(c,good,week);
    rate+=(int)((week*13+c*7+good*3+city)%15)-7;
    rate+=(int)((day*(3+city%5)+c*3+good*7+city)%9)-4;
    /* 179 is the last integer at which the 5% research discount cannot
       erase the spread across all ten pressure points. */
    return (rate<39?39:rate>179?179:rate)+market_bonus(s,t,good,day);
}
static int market_pressure(const EXSave *s,int c,int g){
    u32 age=now()/7-s->market_week;
    /* One week later half the imbalance carries over into the new market. */
    return age>2?0:s->demand[c-1][g]/(1<<age);
}
static int quotation(const EXSave *s,u32 t,int good,int buy){
    const Commodity *m=wares+good;
    int rate=market_baseline(s,t,good,now())+market_pressure(s,trade_region(t),good);
if(buy){
        /* Producers peak at 109 before pressure. A three-point rebate
           still leaves a spread with full demand and the network discount. */
        int price=m->base*(rate+20-(market_producer(t,good)?guild_level(s,t):0));
return (price*((s->completed&TRADE_NETWORK)?95:100)+9999)/10000;
}
    return m->base*rate/100;
}
static void traded(EXSave *s,u32 t,int g,int delta){
    if(s->market_week!=now()/7){
        for(int i=0;i<11;i++)for(int j=0;j<GOODS;j++)
            s->demand[i][j]=market_pressure(s,i+1,j);
        s->market_week=now()/7;
    }
    signed char *p=&s->demand[trade_region(t)-1][g];
    int v=*p+delta;*p=v>5?5:v< -5?-5:v;
}
static int load_count(const CargoHold *h){
    int count=0;
    for(int i=0;i<GOODS;i++)count+=h->lot[i].units;
    return count;
}
static int market_capacity(const EXSave *s,u32 a){
    return (V(a+0x18)==3?36:18)+((s->completed&TRADE_LICENSE)?12:0);
}
static int market_present(u32 t,u32 a){
    if(!trade_destination(t)||!army_ok(a)||V(a+0x14)<1||V(a+0x14)>9||V(a+8)!=t||V(a+4)!=town(1)||!V(V(a+0x34)))return 0;
    for(int i=0;i<15;i++)if(V(t+0x50654+4*i)==a)return 1;
    return 0;
}
static int guild_invest(EXSave *s,u32 t,u32 army,int level){
    u32 fee=guild_fee(level);
    if(!fee||!market_present(t,army)||level!=guild_level(s,t)||
       guild_fame(s)<guild_need(level)||V(resource(0))<fee)return 0;
    V(resource(0))-=fee;
    s->guilds+=1u<<(2*(trade_region(t)-1));
    return 1;
}
static u32 market_carrier(u32 parent,EXSave *s,u32 t,int selling){
    u32 list[9];int count=0;
    for(int j=0;j<15&&count<9;j++){
        u32 a=V(t+0x50654+4*j);
        if(!market_present(t,a))continue;
        CargoHold *h=s->holds+V(a+0x14)-1;
        if(selling&&!load_count(h))continue;
        list[count++]=a;
    }
    if(!count){
        message(parent,selling?"이 도시에 화물을 실은 군단이 없습니다. 화물 장부에서 위치를 확인하세요.":"이 도시에 포룸 소속 군단을 주둔시키세요. 민간군단은 두 배의 기본 적재량을 가집니다.");
        return 0;
    }
    int pick=0;
    if(count>1)for(int base=0;;){
        const char *rows[5];char names[3][92];u32 actors[5]={0};
        int n=count-base<3?count-base:3;
        for(int i=0;i<n;i++){
            u32 a=list[base+i];int no=V(a+0x14);
            FMT(names[i],"제%d군단 %s / 화물 %d / %d",no,(const char *)(V(a+0x34)+0x18),load_count(s->holds+no-1),market_capacity(s,a));
            actors[i]=a;rows[i]=names[i];
        }
        rows[n]=count>3?"다음 군단":"닫기";rows[n+1]="닫기";
        pick=roster_pick(parent,ART_CONVOY,rows,n+1+(count>3),actors,1,"교역소 / 운송 군단 선택");
        if(pick<0||pick>n)return 0;
        if(pick<n){pick+=base;break;}
        if(count<=3)return 0;
        base=base+n<count?base+n:0;
    }
    u32 a=list[pick];if(!market_present(t,a))return 0;
    CargoHold *h=s->holds+V(a+0x14)-1;
    if(h->chief&&h->chief!=V(V(a+0x34))){
        const char *options[]={"이전 군단장의 화물 폐기","화물 유지"};
        message(parent,"적재 당시의 군단장으로 복귀하면 화물을 쓸 수 있습니다. 폐기하면 매입금도 사라집니다.");
        if(scene_select(parent,ART_CONVOY,options,2)!=0)return 0;
        memset(h,0,sizeof(*h));if(selling)return 0;
    }
    return a;
}
/* Total value is exact even after buying at several different prices. */
static int lot_average(const CargoLot *l){return l->units?(l->cost+l->units/2)/l->units:0;}
static int market_goods(u32 parent,const EXSave *s,u32 t,const CargoHold *h){
    int index[GOODS],count=0;
    for(int g=0;g<GOODS;g++)if(h?h->lot[g].units:market_stock(t,g))index[count++]=g;
    if(!count)return -1;
    for(int base=0;;){
        char names[3][88],page[60];const char *rows[5];
        int n=count-base<3?count-base:3;
        for(int j=0;j<n;j++){
            int g=index[base+j],sell=quotation(s,t,g,0)*100;
            if(h)FMT(names[j],"%s %d개 / 매각 %d · 손익 %d",wares[g].name,h->lot[g].units,sell,sell-lot_average(h->lot+g)*100);
            else FMT(names[j],"%s%s / 매입 %d · 매각 %d",wares[g].name,
                market_producer(t,g)?" [산지]":market_buyer(t,g)?" [수요]":"",
                quotation(s,t,g,1)*100,sell);
            rows[j]=names[j];
        }
        if(count>3){FMT(page,"다음 상품 / %d/%d쪽",base/3+1,(count+2)/3);rows[n]=page;}
        rows[n+(count>3)]="닫기";
        int pick=scene_select(parent,ART_TRADE,rows,n+1+(count>3));
        if(pick<0||pick>=n+(count>3))return -1;
        if(pick<n)return index[base+pick];
        base=base+n<count?base+n:0;
    }
}
/* No destination is locked in. Recommendations use today's bid, after fees. */
static void market_rank(const EXSave *s,u32 here,int g,int ids[3],int offers[3],int buy){
    for(int j=0;j<3;j++)ids[j]=offers[j]=0;
    for(int i=1;i<=62;i++){
        u32 t=town(i);
        if(!trade_destination(t)||t==here||(buy&&!market_stock(t,g)))continue;
        int quote=quotation(s,t,g,buy);
        for(int j=0;j<3;j++)if(!ids[j]||(buy?quote<offers[j]:quote>offers[j])){
            for(int k=2;k>j;k--){ids[k]=ids[k-1];offers[k]=offers[k-1];}
            ids[j]=i;offers[j]=quote;break;
        }
    }
}
static void market_offers(const EXSave *s,u32 here,int g,int ids[3],int offers[3]){
    market_rank(s,here,g,ids,offers,0);
}
static void market_sources(const EXSave *s,u32 here,int g,int ids[3],int prices[3]){
    market_rank(s,here,g,ids,prices,1);
}
static void market_destination(u32 parent,EXSave *s,u32 here,int g,int cost,u32 army,int dest){
    u32 t=dest?town(dest):0;
    if(!trade_destination(t)||t==here)return;
    char line[216],event[56]={0};
    int offer=quotation(s,t,g,0),bonus=market_bonus(s,t,g,now());
    if(bonus)FMT(event,"%s +%d%%p, %d일 남음. ",market_reason(t,g,now()),bonus,market_days(now()));
    const CargoHold *hold=army&&market_present(here,army)?s->holds+V(army+0x14)-1:0;
    const CargoLot *lot=hold?hold->lot+g:0;
    if(lot&&lot->units){
        int origin=V(here+4),risk=caravan_risk(s,origin,dest,load_count(hold));
        FMT(line,"%s / %s %d개 / 예상 손익 %d겔더. %s도착 시세 적용. %s 조우 위험 %d%%",
            town_name(dest),wares[g].name,lot->units,(offer*lot->units-lot->cost)*100,event,caravan_road(origin,dest),risk);
    }
    else FMT(line,"%s / %s / 현재 한 개 %d겔더, 차익 %d겔더. %s도착 시세로 거래합니다.",town_name(dest),wares[g].name,offer*100,(offer-cost)*100,event);
    scene_say(parent,ART_TRADE,"판매처 시세",line);
    if(army&&market_present(here,army))order_city_move(parent,dest,0,0,army);
}
static void market_routes(u32 parent,EXSave *s,u32 here,int g,int cost,u32 army){
    int ids[3],offers[3],count=0;
    market_offers(s,here,g,ids,offers);
    char names[3][108],manual[72];const char *rows[5];
    for(;count<3&&ids[count];count++){
        FMT(names[count],"%s / 매각 %d · 차익 %d",town_name(ids[count]),offers[count]*100,(offers[count]-cost)*100);
        rows[count]=names[count];
    }
    FMT(manual,"직접 선택 / %s · 원가 %d",wares[g].name,cost*100);
    rows[count]=manual;rows[count+1]="닫기";
    int pick=scene_select(parent,ART_ROUTE,rows,count+2);
    if(pick<0||pick>count)return;
    int dest=pick==count?field_pick_city(parent,FIELD_TRADE):ids[pick];
    market_destination(parent,s,here,g,cost,army,dest);
}
static int market_quantity(u32 parent,int max,int price,const CargoLot *lot){
    int amounts[3],n=0;
    char names[3][96];const char *rows[4];
    for(int i=0;i<3;i++){
        int q=!i?1:i==1?5:max;
        if(q>max||(n&&q<=amounts[n-1]))continue;
        amounts[n]=q;
        if(lot)FMT(names[n],"%d개 / 대금 %d · 손익 %d",q,price*100*q,(price*q-lot->cost*q/lot->units)*100);
        else FMT(names[n],"%d개 / 매입액 %d겔더",q,price*100*q);
        rows[n]=names[n];n++;
    }
    rows[n]="취소";
    int pick=scene_select(parent,ART_TRADE,rows,n+1);
    return pick>=0&&pick<n?amounts[pick]:0;
}
/* Month 1 is the game's first 30 days. A read never rotates the ledger.
   Stamps distinguish a skipped month from the last month with a sale. */
static u32 trade_month(void){return now()/30+1;}
static u32 market_sum(const u32 *items){
    u32 sum=0;
    for(int i=0;i<GOODS;i++)sum+=items[i];
    return sum;
}
/* Preserve v0.40's 4-byte lots. City IDs are <=62, so a full ship can
   store bit 16 of its exact purchase basis in bit 7 of source. Land lots
   never reach that threshold. Bit 6 stays reserved and fails ID checks. */
static int lot_origin(const CargoLot *l){return l->source&127;}
static int lot_cost(const CargoLot *l){return l->cost+((l->source&128)<<9);}
static int lot_basis(const CargoLot *l,int q){return l->units?lot_cost(l)*q/l->units:0;}
static void write_lot(CargoLot *l,int origin,int units,int cost){
    l->cost=(u16)cost;l->units=units;
    l->source=units?origin|((cost>>16)<<7):0;
}
/* Both a docked ship and a stationed army use the same treasury, lot
   arithmetic, local demand, regional fame and monthly statement. */
static int settle_lot(EXSave *s,u32 t,CargoLot *l,int free,int g,int buy,int price,int q){
    if(q<1||q>132||g<0||g>=GOODS||(buy&&!market_stock(t,g))||price!=quotation(s,t,g,buy))return 0;
    u32 total=100*price*q;
    if(buy){
        int cost=lot_cost(l)+price*q;
        if(q>free||q+l->units>132||cost>131071||V(resource(0))<total)return 0;
        V(resource(0))-=total;
        /* Topping up resets the whole lot's origin for fame purposes. */
        write_lot(l,V(t+4),l->units+q,cost);
    }else{
        if(q>l->units)return 0;
        u32 month=trade_month(),income=price*q,basis=lot_basis(l,q);
        struct TradeMonth *m=&s->ledger[(month-1)%2];
        if(m->month==month&&(market_sum(m->units)>~0u-q||
           market_sum(m->income)>~0u-income||market_sum(m->basis)>~0u-basis))return 0;
        if(!exp_credit(total,0,0))return 0;
        if(m->month!=month){memset(m,0,sizeof(*m));m->month=month;}
        m->units[g]+=q;m->income[g]+=income;m->basis[g]+=basis;
        if(income>basis&&lot_origin(l)!=V(t+4)){
            int room=1023-guild_fame(s);
            s->guilds+=(u32)(q<room?q:room)<<22;
        }
        write_lot(l,lot_origin(l),l->units-q,lot_cost(l)-basis);
    }
    traded(s,t,g,buy?q:-q);
    return 1;
}
static int market_settle(EXSave *s,u32 t,u32 a,int no,int g,int buy,int price,int q){
    if(!market_present(t,a)||V(a+0x14)!=no||g<0||g>=GOODS||q>60)return 0;
    CargoHold *h=s->holds+no-1;
    if(h->chief&&h->chief!=V(V(a+0x34)))return 0;
    if(!settle_lot(s,t,h->lot+g,market_capacity(s,a)-load_count(h),g,buy,price,q))return 0;
    h->chief=load_count(h)?V(V(a+0x34)):0;
    /* A trader can buy and depart in the same paused tick, even with goods
       from a previous stop still aboard. Risk must use this dock. */
    struct Convoy *c=&s->convoy[no-1];
    if(c->kind<CV_WON&&s->convoy_battle!=(u32)no){
        c->chief=h->chief;c->origin=V(t+4);
        c->target=c->due=c->kind=0;
    }
    return 1;
}
static void market_deal(u32 parent,EXSave *s,u32 t,int buy){
    u32 a=market_carrier(parent,s,t,!buy);if(!a)return;
    int no=V(a+0x14);CargoHold *h=s->holds+no-1;
    int g=market_goods(parent,s,t,buy?0:h);if(g<0)return;
    CargoLot *l=h->lot+g;
    int price=quotation(s,t,g,buy);
    int limit=buy?market_capacity(s,a)-load_count(h):l->units;
    if(buy&&limit>(int)(V(resource(0))/100/price))limit=V(resource(0))/100/price;
    if(limit<=0){message(parent,"빈 적재 칸과 보유 겔더를 확인하세요.");return;}
    int q=market_quantity(parent,limit,price,buy?0:l);if(!q)return;
    u32 total=100*price*q;
    char final[112],info[120];const char *rows[]={final,"취소"};
    FMT(final,"%s %s %d개 / 제%d군단 · %d겔더",buy?"매입":"매각",wares[g].name,q,no,total);
    if(scene_select(parent,ART_TRADE,rows,2)!=0)return;
    int basis=buy||!l->units?0:l->cost*q/l->units;
    if(!market_settle(s,t,a,no,g,buy,price,q)){
        message(parent,"군단장, 겔더 한도, 화물과 현재 시세를 확인하세요.");return;
    }
    if(buy)market_routes(parent,s,t,g,lot_average(l),a);
    else{
        FMT(info,"%s %d개 · 대금 %d겔더 / 실현 손익 %d겔더",wares[g].name,q,total,(price*q-basis)*100);
        scene_say(parent,ART_REWARD,"매각 완료",info);
    }
}
static const u32 exchange_table[5];
static int exchange_board(u32 parent,EXSave *s,u32 t,int ledger);
static void market_old(u32 parent,EXSave *s,u32 t);
static void cargo_log(u32 parent,EXSave *s){
    if(exchange_board(parent,s,ui_town(parent),1))return;
    int old=(s->artifacts>>5)&511u;
    if(old){
        char label[100];
        FMT(label,"이전 계약 / 제%d군단 · %s",(s->completed>>16)&15u,town_name(old&127));
        const char *actions[]={label,"상품 장부 / 군단별 운송","닫기"};
        int pick=scene_select(parent,ART_CONVOY,actions,3);
        if(pick==0)market_old(parent,s,ui_town(parent));
        if(pick!=1)return;
    }
    int groups[9],n=0;
    for(int i=0;i<9;i++)if(load_count(&s->holds[i]))groups[n++]=i;
    if(!n){message(parent,"상품 매입 후 추천 판매처로 이동하세요. 도착한 군단을 선택해 현지 교역소에서 매각합니다.");return;}
    for(int base=0;;){
        const char *rows[5];char names[3][104];u32 actors[5]={0};
        int k=n-base<3?n-base:3;
        for(int j=0;j<k;j++){
            int id=groups[base+j];u32 key[8]={0,0,0,1,id+1};
            u32 a=resolve_army(key);
            const char *loc=!army_ok(a)||V(V(a+0x34))!=s->holds[id].chief?"군단장 확인":
                V(a+8)?town_name(V(V(a+8)+4)):"이동 중";
            FMT(names[j],"제%d군단 화물 %d개 / %s",id+1,load_count(&s->holds[id]),loc);rows[j]=names[j];
            if(army_ok(a))actors[j]=a;
        }
        rows[k]=n>3?"다음 군단":"닫기";rows[k+1]="닫기";
        int pick=roster_pick(parent,ART_CONVOY,rows,k+1+(n>3),actors,1,"화물 장부 / 운송 군단");
        if(pick<0||pick>k)return;
        if(pick==k){if(n<=3)return;base=base+k<n?base+k:0;continue;}
        int id=groups[base+pick];CargoHold *h=s->holds+id;
        u32 key[8]={0,0,0,1,id+1},a=resolve_army(key),t=ui_town(parent);
        int g=market_goods(parent,s,t,h);if(g<0)return;
        u32 at=market_present(t,a)&&V(V(a+0x34))==h->chief?a:0;
        market_routes(parent,s,t,g,lot_average(h->lot+g),at);return;
    }
}
static void market_compare(u32 parent,EXSave *s,u32 t){
    int g=market_goods(parent,s,t,0);
    if(g>=0)market_routes(parent,s,t,g,quotation(s,t,g,1),0);
}
/* Retire the single old order only after a successful payment. No new
   contract is issued in this format. */
static void market_old(u32 parent,EXSave *s,u32 t){
    static const int costs[]={30000,45000,25000,20000,48000,55000,32000,64000};
    u32 order=(s->artifacts>>5)&511u,dest=order&127;
    int good=(order>>7)+((s->completed&TRADE_GOOD_HIGH)?4:0);
    u32 amount=costs[good],key[8]={0,0,0,1,(s->completed>>16)&15u};
    u32 a=resolve_army(key);
    char label[120];
    int deliver=town_actor(1)&&town_actor(dest)&&V(t+4)==dest&&market_present(t,a)&&V(V(a+0x34))==(s->completed>>20);
    if(deliver){
        int d=dist(town_actor(1),town_actor(dest));
        amount=amount*(120+(d>250?250:d)/5)/100;
    }
    FMT(label,"%s / %d겔더",deliver?"기존 계약 정산":"기존 계약 취소 · 원금 환급",amount);
    const char *rows[]={label,"계약 유지"};
    if(scene_select(parent,ART_HANDOVER,rows,2)!=0)return;
    if(!exp_credit(amount,0,0)){message(parent,"겔더 보관 한도를 확인하세요.");return;}
    s->artifacts&=~(511u<<5);s->completed&=0xdfffu;
    message(parent,"기존 계약을 마감했습니다. 교역소에서 새 상품을 매입하세요.");
}
static u32 supply_price(u32 m){
    u32 gold=V(m+0xd8),iron=V(m+0xdc),oil=V(m+0xe0);
    if(gold>10000000||iron>100000||oil>100000)return 0;
    return (gold+100u*iron+200u*oil)*13/10;
}
static void supply_office(u32 parent){
    u32 home=town(1);
    if(!home||home!=ui_town(parent)){message(parent,"포룸에서 F7을 열고 교역소의 조합 기체 납품을 선택하세요.");return;}
    u32 head=V(home+0x50a64),count=V(home+0x50a68),node=head?V(head):0;
    if(!node||!count||count>10000){message(parent,"포룸 정비창에 조합한 예비 기체를 준비하세요. 배치·수리 중인 기체는 제외됩니다.");return;}
    for(;;){
        u32 units[3],prices[3];char labels[3][112];const char *rows[5];int n=0;
        while(node&&node!=head&&count&&n<3){
            u32 m=V(node+8);
            node=V(node);count--;
            if(!m||V(m+4)<0x10001||V(m+0x4c)!=1||!supply_price(m)||
               ((F2)A_FIND_MACHINE)(home,V(m+4))!=m)continue;
            char name[33];memcpy(name,(const char *)(m+12),32);name[32]=0;
            units[n]=m;prices[n]=supply_price(m);
            FMT(labels[n],"%s %s / %d겔더",V(m+0x50)?"항공기":"전차",name,prices[n]);
            rows[n]=labels[n];n++;
        }
        if(!n){message(parent,"포룸 정비창에 직접 조합한 전차 또는 항공기를 준비하세요. 배치와 승무원을 해제하고 수리를 마치면 납품할 수 있습니다.");return;}
        int more=node&&node!=head&&count;
        rows[n]=more?"다음 기체":"닫기";rows[n+1]="닫기";
        int k=scene_select(parent,ART_FACTORY,rows,n+1+more);
        if(k<0||k>n)return;
        if(k==n){if(more)continue;return;}
        u32 m=units[k],price=prices[k],id=V(m+4);
        const char *confirm[]={"납품 확정 / 기체 1대 인도","취소"};
        scene_say(parent,ART_HANDOVER,"포룸 조합 기체 납품",labels[k]);
        if(scene_select(parent,ART_HANDOVER,confirm,2)!=0)return;
        if(V(resource(0))>2000000000u-price){message(parent,"겔더 보관 한도를 확인하세요.");return;}
        if(((F2)A_FIND_MACHINE)(home,id)!=m||supply_price(m)!=price||!((F2)A_TAKE_MACHINE)(home,id))return;
        V(resource(0))+=price;
        scene_say(parent,ART_REWARD,"납품 완료",labels[k]);return;
    }
}
static void commerce_menu(u32 parent,EXSave *s){
    u32 t=ui_town(parent);
    if(!trade_destination(t)){
        message(parent,t&&country(t)==6&&G(11)!=10?"엑제로스는 탈환한 마을 또는 파멸의 달 승리 후 안전한 도시에서 교역하세요.":"포룸 또는 안전한 일반 도시에서 교역하세요.");
        return;
    }
    if(exchange_board(parent,s,t,0))return;
    char buy[92],sell[88];int here=0;
    for(int j=0;j<15;j++){
        u32 a=V(t+0x50654+4*j);
        if(market_present(t,a))here+=load_count(&s->holds[V(a+0x14)-1]);
    }
    int count=0;
    for(int g=0;g<GOODS;g++)count+=market_stock(t,g);
    FMT(buy,"상품 매입 / %s · %d종",town_name(V(t+4)),count);
    FMT(sell,"화물 매각 / 현지 %d개",here);
    u32 old=(s->artifacts>>5)&511u;
    const char *rows[]={buy,sell,"시세표 / 추천 판매처",old?"화물 장부 / 이전 계약 · 정산":"화물 장부 / 군단별 운송",t==town(1)?"조합 기체 납품 / 포룸 정비창":"교역 안내 / 매입부터 매각까지"};
    int k=scene_select(parent,ART_COMMERCE,rows,5);
    if(k==0||k==1)market_deal(parent,s,t,k==0);
    if(k==2)market_compare(parent,s,t);
    if(k==3)cargo_log(parent,s);
    if(k==4){
        if(t==town(1))supply_office(parent);
        else scene_say(parent,ART_TRADE,"교역 안내","산지에서 상품을 사고 추천 도시로 군단을 이동하세요. 도착 후 F7 교역소에서 매각합니다. 특산품은 산지에서 사고, 10일마다 바뀌는 특별 수요를 노리세요.");
    }
}
