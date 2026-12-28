/* Today's two legs, one unit each. No sale is reserved and no cargo is
   moved by the planner. Compute quotes once per modal, never per frame. */
static int xb_prefer(const struct TradeRoute *a,const struct TradeRoute *b,int safe){
    if(!b->city)return 1;
    if(safe){
        int clear=(100-a->risk)*(100-a->backrisk),other=(100-b->risk)*(100-b->backrisk);
        if(clear!=other)return clear>other;
    }
    int diff=a->out+a->home-b->out-b->home;
    return diff?diff>0:a->distance<b->distance;
}
static int xb_load(const Exchange *b){
    const CargoHold *h=b->no?b->s->holds+b->no-1:0;
    return (h?load_count(h):0)+(h&&h->lot[b->g].units?0:b->q);
}
/* The outbound ranking and the after-sale shortcut both quote today's
   best return good. Recalculate at the actual stop after sales settle. */
static int xb_return_good(const Exchange *b,u32 seller,int skip,const int *bid,int *profit){
    int best=-1;
    *profit=0;
    for(int j=0;j<GOODS;j++){
        if(j==skip||!market_stock(seller,j))continue;
        int gain=bid[j]-quotation(b->s,seller,j,1);
        if(gain>*profit){*profit=gain;best=j;}
    }
    return best;
}
static void xb_return_offer(Exchange *b,int source,int sold,int quantity){
    b->returnCity=0;
    if(!source||source>62||town(source)==b->t||!trade_destination(town(source)))return;
    int bid[GOODS];
    for(int j=0;j<GOODS;j++)bid[j]=quotation(b->s,town(source),j,0);
    int g=xb_return_good(b,b->t,sold,bid,&b->returnProfit);
    if(g<0)return;
    b->returnCity=source;b->returnGood=g;b->returnQty=quantity;
}
static void xb_plan(Exchange *b){
    memset(b->routes,0,sizeof(b->routes));
    int here=V(b->t+4),g=b->g;
    if(g<0||g>=GOODS||!town_actor(here))return;
    if(!market_stock(b->t,g)&&!(b->no&&b->s->holds[b->no-1].lot[g].units))return;
    int basis=xb_origin_cost(b,1),units=xb_load(b),bid[GOODS];
    for(int j=0;j<GOODS;j++)bid[j]=quotation(b->s,b->t,j,0);
    for(int id=1;id<=62;id++){
        u32 t=town(id);
        if(id==here||!trade_destination(t)||!town_actor(id))continue;
        int out=quotation(b->s,t,g,0)-basis;
        if(out<=0)continue;
        struct TradeRoute r={id,-1,out,0,0,0,dist(town_actor(here),town_actor(id))};
        r.back=xb_return_good(b,t,g,bid,&r.home);
        r.risk=caravan_risk(b->s,here,id,units);
        if(r.back>=0)r.backrisk=caravan_risk(b->s,id,here,units);
        for(int k=0;k<3;k++)if(xb_prefer(&r,b->routes+k,b->safe)){
            for(int l=2;l>k;l--)b->routes[l]=b->routes[l-1];
            b->routes[k]=r;break;
        }
    }
}
static void xb_routes(Exchange *b,CmdPanel *p){
    char text[128];
    int here=V(b->t+4),g=b->g,owned=b->no?b->s->holds[b->no-1].lot[g].units:0;
    trade_icon(p,14,76,g,1);
    if(!market_stock(b->t,g)&&!owned)FMT(text,"%s · 현지 미취급",wares[g].name);
    else if(!xb_live(b))FMT(text,"%s · 열람 중 · 적재 %d개 기준",wares[g].name,xb_load(b));
    else if(!owned&&b->q>xb_limit(b,1))FMT(text,"%s %d개 요청 · %d개까지 매입 가능",wares[g].name,b->q,xb_limit(b,1));
    else FMT(text,"%s %d개 %s · 총 적재 %d개 기준",wares[g].name,owned?owned:b->q,owned?"보유":"매입 예정",xb_load(b));
    cmd_text(p,41,80,text,56,209);
    xb_button(b,p,XB_GAIN,387,72,111,28,"차익 높은 순",!b->safe);
    xb_button(b,p,XB_SAFE,501,72,112,28,"위험 낮은 순",b->safe);
    cmd_box(p,10,104,603,19,91);
    cmd_text(p,18,107,"판매처",6,209);
    cmd_text(p,135,107,"출발 / 귀환",12,80);
    cmd_text(p,251,107,"개당 차익",9,80);
    cmd_text(p,323,107,"습격 위험",9,80);
    cmd_text(p,422,107,"왕복 차익",9,209);
    cmd_text(p,539,107,"행동",4,80);
    for(int i=0;i<3&&b->routes[i].city;i++){
        const struct TradeRoute *r=b->routes+i;
        int y=125+65*i;
        xb_area(b,p,XB_PICK+i,10,y,603,62,0);
        cmd_text(p,18,y+12,town_name(r->city),18,209);
        FMT(text,"거리 %d",r->distance);
        cmd_text(p,18,y+37,text,18,80);
        for(int leg=0;leg<2;leg++){
            int good=leg?r->back:g,risk=leg?r->backrisk:r->risk,top=y+12+25*leg;
            if(good<0){cmd_text(p,136,top,"귀환 추천 상품 없음",19,80);break;}
            trade_icon(p,135,top-4,good,1);
            cmd_text(p,160,top,wares[good].name,12,leg?80:208);
            xb_diff(p,304,top,100*(leg?r->home:r->out));
            FMT(text,"%s %d%%",leg?caravan_road(r->city,here):caravan_road(here,r->city),risk);
            cmd_text(p,323,top,text,14,risk>=50?68:risk>=25?209:32);
        }
        cmd_number(p,477,y+24,100*(r->out+r->home),209);
        xb_button(b,p,XB_PICK+i,506,y+12,95,37,owned?"출발":"매입",owned||b->q<=xb_limit(b,1));
    }
    if(!b->routes[0].city){
        cmd_text(p,26,180,!owned&&!market_stock(b->t,g)?
            "이곳에서 매입할 수 없습니다. 도시 비교에서 매입처를 찾으세요.":
            "오늘은 이 상품으로 이익을 낼 판매처가 없습니다. 다른 상품을 선택하세요.",88,208);
    }
    cmd_text(p,17,325,"오늘 가격으로 갈 때와 올 때 1개씩 거래한 예상 차익입니다. 습격 손실은 제외합니다.",98,208);
    cmd_text(p,17,343,"양쪽 습격 위험은 같은 적재량 기준입니다. 귀환 상품은 도착한 뒤 직접 매입하세요.",98,80);
    cmd_box(p,10,362,603,40,91);
    FMT(text,"%s 상회 %d단계   ·   상인 명성 %d",town_name(here),guild_level(b->s,b->t),guild_fame(b->s));
    cmd_text(p,19,375,text,70,209);
    xb_button(b,p,XB_GUILD,474,365,132,33,"상회 투자",0);
}
