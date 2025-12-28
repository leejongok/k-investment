
import kis_util as ku
import time
import random
import threading
from kis_stock import KisList, KisStock
from kis_common import KisCommon
import kis_stat
import traceback
import threading
import atexit
import my_telegram
import os
from mongodb import MongoDb

logger = ku.getLogger("exec_kr")



def select_mesu_list(nation="KR")->list:
    KisList.load_stocks(nation)
    
    KisList.update_stocks()
    KisList.calculate_pref_percentages()
    hit_stat = kis_stat.hit_count_stat( [ s.pref_percentage*0.01 for s in KisList.stocks ] ) # 단위가 %이므로 0.01곱해줌
    msg = f"매수확률 :: 1개이상매수확률={hit_stat.get('hit1')}, 2개이상매수확률={hit_stat.get('hit2')}, 3개이상매수확률={hit_stat.get('hit3')}"
    logger.info(msg)
    MongoDb.dblog(msg)

    selected_temp_list = [ s for s in KisList.stocks if s.buy_stock_now == True ]
    selected_temp_list.sort(key=lambda ele:ele.pref_percentage, reverse=True)
    print(len(selected_temp_list))
    for s in selected_temp_list:
        print(s.__dict__)

    amt_total_mesu_today = 0 # 오늘 매수한 주식들의 총금액
    amt_total_mesu_week = 0 # 일주일간 매수한 주식들의 총금액
    for s in KisList.stocks:
        amt_total_mesu_today += s.buy_1_amt
        amt_total_mesu_week += s.buy_5_amt
    
    amt_total_mesu_today = round(amt_total_mesu_today,4)
    amt_total_mesu_week = round(amt_total_mesu_week,4)

    selected_list:list = []
    if nation == 'US':
        amt_day_upperbound = KisCommon.instance().amt_day_upperbound_us
        amt_week_upperbound = KisCommon.instance().amt_week_upperbound_us
    else:
        amt_day_upperbound = KisCommon.instance().amt_day_upperbound_kr
        amt_week_upperbound = KisCommon.instance().amt_week_upperbound_kr
    logger.info(f"amt_day_upperbound(일일매수금액한도):{amt_day_upperbound:,}, amt_week_upperbound(주간매수금액한도):{amt_week_upperbound:,}, ")
    logger.info(f"amt_total_mesu_today(오늘 총매수한 금액):{amt_total_mesu_today:,}, amt_total_mesu_week(일주일간 총매수한 금액):{amt_total_mesu_week:,}, ")
    s:KisStock
    for s in selected_temp_list:
        # amt_total_mesu_now += s.value_price
        # 오늘(기존)매수한금액 + 매수대상으로확정된금액 + 매수목록에추가할금액 
        
        total_selected_list_amt = sum([d.value_price for d in selected_list]) # 매수대상으로확정된금액 구하기
        if amt_total_mesu_today + total_selected_list_amt + s.value_price > amt_day_upperbound:
            logger.info(f"일일매수금액초과로 {s.code}({s.name})를 매수목록에 추가 할 수 없습니다.")
            logger.info(f"일일매수금액초과. amt_day_upperbound:{amt_day_upperbound} < amt_total_mesu_today:{amt_total_mesu_today} + total_selected_list_amt:{total_selected_list_amt} + value_price:{s.value_price} ")            
            break
        if amt_total_mesu_week + total_selected_list_amt + s.value_price > amt_week_upperbound:
            logger.info(f"주간매수금액초과로 {s.code}({s.name})를 매수목록에 추가 할 수 없습니다.")
            logger.info(f"주간매수금액초과. amt_week_upperbound:{amt_week_upperbound} < amt_total_mesu_week:{amt_total_mesu_week} + total_selected_list_amt:{total_selected_list_amt} + value_price:{s.value_price} ")            
            break
        logger.info(f"매수목록에 추가. {s.code}({s.name})를 매수목록에 추가합니다(price:{s.value_price:,}).")
        selected_list.append(s)

    
    amt_selected_total = sum([ s.value_price for s in selected_list ])

    if nation == "US" :
        msg = f"매수대상갯수:{len(selected_list)}, 매수대상금액($):{amt_selected_total:,}"
    else :
        d2_excc_amt = KisCommon.instance().inquire_balance_d2_excc_amt() # 국내주식은 예수금 포함.
        msg = f"매수대상갯수:{len(selected_list)}, 매수대상금액(원):{int(amt_selected_total):,}, D2예수금:{int(d2_excc_amt):,}"
        
    logger.info(msg)
    MongoDb.dblog(msg)
    
    if nation == 'KR':
        if amt_selected_total > d2_excc_amt:
            msg = f"예수금이 부족합니다. 사용자가 입금할 때까지 3분을 기다린 후 매수를 실시합니다."
            logger.info(msg)        
            try : my_telegram.send(f"{exec_name}. \n{msg}")
            except : traceback.print_exc()
            MongoDb.dblog(msg)
            # send atelegram message.
            time.sleep(3*60)
    
    return selected_list
#------------------------------------------------------
def mesu_order(stock:KisStock) -> dict :
    msg = f"({stock.code},{stock.name}) 를 40초 후, 가격 {int(stock.value_price):,} 에 1주 매수신청합니다."
    logger.info(msg)
    MongoDb.dblog(msg)
    time.sleep(40)
    dict = stock.mesu_order()
    logger.info(f"({stock.code},{stock.name}) 매수신청결과 : {dict}")
    return dict

#------------------------------------------------------
def catch_mesu_time_from_coef(stock:KisStock)->bool:
    logger.info(f"({stock.code},{stock.name} ) coef분석을 시작하여, 매수시점을 선정합니다.")
    for i in range(1,35+1) : # 4분 * 35회 = 140분 = 2시간 20분
        
        # 종료임박이면 그냥 매수함.
        if dt_now().strftime('%H%M') >= hm_end:
            logger.info(f"({stock.code},{stock.name} ) 종료임박으로 바로 매수를 진행하고, catch_mesu_time_from_coef을 종료합니다.")
            dict = mesu_order(stock)            
            return True
        
        # coef_p = stock.update_coef_p()
        # if coef_p > 0 :
        #     logger.info(f"({stock.code}-{i},{stock.name}) coef_p가 매수하기 적정한 값이 되었습니다(coef_p:{round(coef_p,5)}). 매수를 진행하고, catch_mesu_time_from_coef을 종료합니다.")
        #     dict = mesu_order(stock)            
        #     return True
        coef_p, coef_p_first, coef_p_second = stock.update_coef_p3()
        logger.info(f"({stock.code}-{i},{stock.name}) coef_ps=({coef_p},{coef_p_first},{coef_p_second})")
        if coef_p > 0 and coef_p_second > 0 and coef_p_second > coef_p_first :
            logger.info(f"({stock.code}-{i},{stock.name}) coef_p가 매수하기 적정한 값이 되었습니다(coef_p:{round(coef_p,5)}, coef_p_first:{round(coef_p_first,5)}, coef_p_second:{round(coef_p_second,5)}). 매수를 진행하고, catch_mesu_time_from_coef을 종료합니다.")
            dict = mesu_order(stock)
            return True
    
        logger.info(f"({stock.code}-{i},{stock.name}) coef_p가 낮으므로 매수하지 않고 4분후 다시확인(coef_p:{round(coef_p,5)}, coef_p_first:{round(coef_p_first,5)}, coef_p_second:{round(coef_p_second,5)})")
        time.sleep(4*60)
        continue
        
        
    logger.info(f"({stock.code},{stock.name} ) iteration이 끝났으므로 바로 매수를 진행하고, catch_mesu_time_from_coef을 종료합니다.")
    dict = mesu_order(stock)
    return True

#------------------------------------------------------
def kis_process(nation="KR"):
    time.sleep(2.2)
    ra = random.randint(1,5)
    msg = f"{ra}분 후에 kis_process를 실행합니다."
    logger.info(msg)
    MongoDb.dblog(msg)
    time.sleep(ra*60)
    
    KisCommon.instance().update_properties()
    KisCommon.instance().modify_process_info_kr() # process실행정보 갱신. (kis.properties process_us* 갱신)
    selected_list = select_mesu_list() # 매수신청대상 선정
    
    msg = ""
    if len(selected_list) == 0:
        msg = "매수신청대상 건 수 없음"
    else :        
        stock:KisStock
        for stock in selected_list:
            msg += f"- 매수신청대상 : [{stock.code}, {stock.name}, {int(stock.value_price)}]\n"
    logger.info(msg)
    try : my_telegram.send(f"{exec_name}.\n{msg}")
    except : traceback.print_exc()
    MongoDb.dblog(msg)
    
    t_list:list = []
    for stock in selected_list: # stock만큼 thread로 실행시킴.
        t = threading.Thread(target=catch_mesu_time_from_coef, args=(stock,),daemon=True) # 매수타이밍Iteration 및 매수
        t.start()
        t_list.append(t)        
        time.sleep(0.7)

    t:threading.Thread
    for t in t_list:
        t.join()

    msg = f"kis_process를 정상 종료합니다."
    logger.info(msg)
    MongoDb.dblog(msg)

    return True


#------------------------------------------------------

# hm_start_est = "0930"
# hm_end_est = "1600"
hm_start_est = "1000"
hm_half_est = "1245"
hm_end_est = "1540"


# hm_start_kst = "9000"
# hm_end_kst = "1530"
hm_start_kst = "0930"
hm_half_kst = "1220"
hm_end_kst = "1515"

hm_start = hm_start_kst
hm_half = hm_half_kst
hm_end = hm_end_kst

# dt_now = ku.dt_et_now # 미국시간
dt_now = ku.dt_kst_now # 한국시간
def kis_exec():
    logMsg = "kr kis_exec를 시작합니다."
    logger.info(logMsg)
    MongoDb.dblog(logMsg)
    th:threading.Thread    
    try :
        while True :
        
            logger.info(f"time check... NOW:{dt_now()}, start from {hm_start} end to {hm_end}")
            if dt_now().weekday() in [5,6] : # 토요일, 일요일
                logger.info("주말입니다. 다음날 아침까지 sleep.")
                ku.sleep_until(hm_start,dt_now) # 주말이면 다음날 9시 30분까지 sleep
                continue
            if dt_now().strftime("%H%M") < hm_start :
                logger.info("장 시작 전입니다. 시작시간까지 sleep.")
                ku.sleep_until(hm_start,dt_now) # 9시 30분이전이면, 9시 30분까지 sleep
                continue
            if dt_now().strftime("%H%M") > hm_end :
                logger.info("장 마감입니다. 다음날 아침까지 sleep")
                ku.sleep_until(hm_start,dt_now) # 15시 15분 이후이면, 다음날 9시 30분까지 sleep
                continue
            # 오늘오전에 이미 한번 실행했다면 오후까지 슬립
            KisCommon.instance().init_process_info_today_kr() # 프로세스실행날짜에 따른 카운트 초기화
            today_high_noon = f"{dt_now().strftime('%Y-%m-%d')} {hm_half[:2]}:{hm_half[2:]}:00"
            process_daily_run_count = KisCommon.instance().process_kr_daily_run_count
            process_last_run_dt = KisCommon.instance().process_kr_last_run_kst
            logger.info(f"process_kr_daily_run_count:{process_daily_run_count}, process_last_run_dt:{process_last_run_dt}, today_high_noon:{today_high_noon}")
            if process_daily_run_count == 1 and process_last_run_dt < today_high_noon and dt_now().strftime("%Y-%m-%d %H:%M:%S") <  today_high_noon:
                logger.info("process가 이미 오전에 1번 실행됨. 정오까지 sleep")
                ku.sleep_until(hm_half, dt_now)
                continue
            # 오늘 2번이나 실행했다면 다음날 9시 30분까지 sleep            
            if process_daily_run_count >= 2 :
                logger.info("process를 오늘은 이미 2번 실행했습니다. 다음날 아침까지 sleep")
                ku.sleep_until(hm_start, dt_now)
                continue
            
            th = threading.Thread(target=kis_process,daemon=True)
            th.start()
            logger.info(f"kis_process을 thread로 실행했습니다. kis_exec는 30분간 sleep합니다.")
            time.sleep(30*60) # kis_process실행후 30분간은 kis_exec를 sleep.
            
        # while True        
    except KeyboardInterrupt as ee:
        logger.info("KeyboardInterrupt로 kr kis_exec를 종료합니다.")
    except Exception as ee:
        logger.info(f"error 로 kr kis_exec를 종료합니다. {ee}")

    

    
#------------------------------------------------------

def say_goodbye():
    logMsg = "KIS KR를 종료합니다."
    logger.info(logMsg)
    try : my_telegram.send(f"{exec_name}. {logMsg}")
    except : traceback.print_exc()
    MongoDb.dblog(logMsg)
    pass
        
#------------------------------------------------------
exec_name = os.path.splitext( os.path.basename(__file__) )[0]
if __name__ == '__main__':
    logMsg = "KIS KR를 시작합니다."
    logger.info(logMsg)
    try : my_telegram.send(f"{exec_name}. {logMsg}")
    except : traceback.print_exc()
    MongoDb.dblog(logMsg)
    atexit.register(say_goodbye)
    kis_exec()
    # select_mesu_list()
    # stock = KisStock("458730") # TIGER Div DowJones
    # catch_mesu_time_from_coef(stock)
    pass