/* Membership is shared by all towns of the same trade region. */
static const char *guild_name(int region){
    return region==1?"포룸":nation_name(region-2);
}
static void xb_guild(Exchange *b,CmdPanel *p){
    const EXSave *s=b->s;
    int region=trade_region(b->t),level=guild_level(s,b->t),fame=guild_fame(s);
    char text[116];
    cmd_box(p,10,72,204,26,91);
    cmd_text(p,18,79,"권역별 상회",11,209);
    cmd_text(p,158,79,"단계",4,80);
    for(int i=1;i<=11;i++){
        int y=101+(i-1)*24,rank=(s->guilds>>((i-1)*2))&3;
        cmd_box(p,10,y,204,23,i==region?91:94);
        if(i==region)cmd_box(p,10,y,3,23,245);
        cmd_text(p,18,y+5,guild_name(i),21,i==region?209:rank?208:80);
        for(int j=0;j<3;j++)cmd_box(p,156+17*j,y+8,13,7,rank>j?245:93);
    }
    xb_button(b,p,XB_PATH,10,369,204,33,"왕복 교역로로 돌아가기",0);
    cmd_box(p,220,72,393,50,91);
    cmd_sprite(p,229,78,PIC_GOLD);
    FMT(text,"%s 상회  ·  %d단계",guild_name(region),level);
    cmd_text(p,254,80,text,39,209);
    FMT(text,"명성 %d",fame);
    cmd_text(p,507,80,text,15,208);
    cmd_text(p,232,101,"이 권역 모든 도시의 산지 매입과 수송에 적용됩니다.",60,208);
    static const char *const levels[]={"상점","상단","대상회"};
    for(int i=0;i<3;i++){
        int y=128+46*i,owned=i<level;
        cmd_box(p,220,y,393,43,i==level?91:94);
        cmd_box(p,220,y,3,43,owned?32:i==level?245:93);
        FMT(text,"%d. %s",i+1,levels[i]);cmd_text(p,232,y+7,text,14,owned?32:209);
        FMT(text,"명성 %d  /  %d겔더",guild_need(i),guild_fee(i));
        cmd_text(p,320,y+7,text,31,208);
        cmd_text(p,529,y+7,owned?"투자 완료":i==level?"다음 단계":"미개방",12,owned?32:i==level?209:80);
        FMT(text,"산지 -%d%%p  ·  습격 -%d%%p%s",i+1,3*(i+1),i==2?"  ·  특수 수요 +20%p":"");
        cmd_text(p,232,y+25,text,60,80);
    }
    cmd_box(p,220,269,393,57,94);
    for(int g=TRADE_BASE;g<GOODS;g++){
        int bonus=market_bonus(s,b->t,g,now());
        if(!bonus)continue;
        trade_icon(p,231,280,g,2);
        FMT(text,"%s · %s +%d%%p  /  %d일 남음",market_reason(b->t,g,now()),wares[g].name,bonus,market_days(now()));
        cmd_text(p,273,280,text,55,209);
        cmd_text(p,273,301,"위쪽 행사 이름을 눌러 매입처를 확인하세요.",54,208);
        break;
    }
    cmd_box(p,220,330,393,32,91);
    if(level==3)FMT(text,"최고 단계 · 특수 수요 추가 할증이 시세에 포함됩니다.");
    else if(fame<guild_need(level))FMT(text,"다음 투자까지 명성 %d점 · 이익을 내고 판매하세요.",guild_need(level)-fame);
    else if(!xb_live(b))FMT(text,"현지에 주둔한 군단을 선택하면 투자할 수 있습니다.");
    else if(V(resource(0))<(u32)guild_fee(level))FMT(text,"투자하려면 %d겔더가 더 필요합니다.",guild_fee(level)-V(resource(0)));
    else FMT(text,"투자 후 잔액 %d겔더 · 명성은 소모되지 않습니다.",V(resource(0))-guild_fee(level));
    cmd_text(p,232,340,text,61,208);
    if(level<3){
        FMT(text,"%s  /  %d겔더 투자",levels[level],guild_fee(level));
        xb_button(b,p,XB_INVEST,220,369,393,33,text,xb_live(b)&&fame>=guild_need(level)&&V(resource(0))>=(u32)guild_fee(level));
    }else xb_button(b,p,XB_LIST,220,369,393,33,"시세 · 매매로 이동",1);
}
static void xb_guild_ticket(Exchange *b,CmdPanel *p){
    char text[90];
    int level=b->price,fee=guild_fee(level);
    cmd_box(p,125,146,374,162,95);cmd_box(p,126,147,372,160,245);
    cmd_box(p,127,148,370,158,94);cmd_box(p,129,150,366,28,91);
    FMT(text,"%s 상회 · %d단계 투자",guild_name(trade_region(b->t)),level+1);
    cmd_text(p,144,158,text,54,209);
    FMT(text,"투자금 %d겔더",fee);cmd_text(p,144,189,text,52,208);
    FMT(text,"투자 후 잔액 %d겔더",(int)V(resource(0))-fee);cmd_text(p,144,211,text,52,209);
    cmd_text(p,144,233,"해당 권역에 바로 적용되며 취소할 수 없습니다.",55,208);
    xb_button(b,p,XB_YES,143,260,161,32,"투자 확정 · Enter",1);
    xb_button(b,p,XB_NO,318,260,161,32,"취소 · Esc",0);
}
