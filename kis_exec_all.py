
import atexit
import os
import traceback, threading
import time, random

from kis_common import KisCommon
from kis_stock import KisStock, KisList
import kis_util as ku
import kis_stat as ks
import my_telegram
from mongodb import MongoDb


logger = ku.getLogger("exec_all")
#------------------------------------------------------
class KisExec : 
    hm_start_est = "1015" # 미국동부시
    hm_half_est = "1310"
    hm_end_est = "1540"

    hm_start_kst = "0945" # 한국표준시
    hm_half_kst = "1255"
    hm_end_kst = "1515"
    #------------------------------------------------------------------------------------
    def __init__(self,nation="US"):
        self.nation = nation
        if nation == "US":            
            self.hm_start = KisExec.hm_start_est
            self.hm_half = KisExec.hm_half_est
            self.hm_end = KisExec.hm_end_est
            self.dt_now = ku.dt_et_now # function 
            self.amt_day_upperbound = KisCommon.instance().amt_day_upperbound_us
            self.amt_week_upperbound = KisCommon.instance().amt_week_upperbound_us
        elif nation == "KR":
            self.hm_start = KisExec.hm_start_kst
            self.hm_half = KisExec.hm_half_kst
            self.hm_end = KisExec.hm_end_kst
            self.dt_now = ku.dt_kst_now # function 
            self.amt_day_upperbound = KisCommon.instance().amt_day_upperbound_kr
            self.amt_week_upperbound = KisCommon.instance().amt_week_upperbound_kr
        else :
            raise Exception(f"{self.nation} is an invalid nation. nation = US|KR")
    #------------------------------------------------------------------------------------
    def select_buy_list(self):
        KisList.load_stocks(self.nation)
    
        KisList.update_stocks()
        KisList.calculate_pref_percentages()
        hit_stat = ks.hit_count_stat( [ s.pref_percentage*0.01 for s in KisList.stocks ] ) # 단위가 %이므로 0.01곱해줌
        msg = f"매수확률 :: 1개이상매수확률={hit_stat.get('hit1')}, 2개이상매수확률={hit_stat.get('hit2')}, 3개이상매수확률={hit_stat.get('hit3')}"
        logger.info(msg)
        MongoDb.dblog(msg)

        selected_temp_list = [ s for s in KisList.stocks if s.buy_stock_now == True ]
        selected_temp_list.sort(key=lambda ele:ele.pref_percentage_nobound, reverse=True)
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
        
        logger.info(f"amt_day_upperbound(일일매수금액한도):{self.amt_day_upperbound:,}, amt_week_upperbound(주간매수금액한도):{self.amt_week_upperbound:,}, ")
        logger.info(f"amt_total_mesu_today(오늘 총매수한 금액):{amt_total_mesu_today:,}, amt_total_mesu_week(일주일간 총매수한 금액):{amt_total_mesu_week:,}, ")
        s:KisStock
        for s in selected_temp_list:
            # amt_total_mesu_now += s.value_price
            # 오늘(기존)매수한금액 + 매수대상으로확정된금액 + 매수목록에추가할금액 
            
            total_selected_list_amt = sum([d.value_price for d in selected_list]) # 매수대상으로확정된금액 구하기
            if amt_total_mesu_today + total_selected_list_amt + s.value_price > self.amt_day_upperbound:
                logger.info(f"일일매수금액초과로 {s.code}({s.name})를 매수목록에 추가 할 수 없습니다.")
                logger.info(f"일일매수금액초과. amt_day_upperbound:{self.amt_day_upperbound} < amt_total_mesu_today:{amt_total_mesu_today} + total_selected_list_amt:{total_selected_list_amt} + value_price:{s.value_price} ")            
                # break
                # continue # 2025.3.12
                if random.SystemRandom().uniform(0,100) < 25 : break # 금액초과시 25%확률로 여기서 멈춤.
                else : continue # 금액초과시 75% 확률로 다음매수대상 확인(다음매수대상주식의 단가가 매우 낮아서 포함될 수 도 잇음.) 2025.3.25
            
            if amt_total_mesu_week + total_selected_list_amt + s.value_price > self.amt_week_upperbound:
                logger.info(f"주간매수금액초과로 {s.code}({s.name})를 매수목록에 추가 할 수 없습니다.")
                logger.info(f"주간매수금액초과. amt_week_upperbound:{self.amt_week_upperbound} < amt_total_mesu_week:{amt_total_mesu_week} + total_selected_list_amt:{total_selected_list_amt} + value_price:{s.value_price} ")            
                # break
                # continue # 2025.3.12
                if random.SystemRandom().uniform(0,100) < 25 : break # 금액초과시 25%확률로 여기서 멈춤.
                else : continue # 금액초과시 75% 확률로 다음매수대상 확인(다음매수대상주식의 단가가 매우 낮아서 포함될 수 도 있음.) 2025.3.25
            logger.info(f"매수목록에 추가. {s.code}({s.name})를 매수목록에 추가합니다(price:{s.value_price:,}).")
            selected_list.append(s)

        # 최근 매수를 많이 안했다면 강제로 1개 매수하도록 함 : 매수대상갯수가 0이고, 주간총매수금액 < 주간매수한도금액*2/5 이면 1개 매수
        if len(selected_temp_list) == 0 and amt_total_mesu_week < self.amt_week_upperbound * 2/5 : 
            if random.SystemRandom().uniform(0,100) > 25: # 75% 확률로 강제추가시킴.
                selected_temp_list = [ s for s in KisList.stocks ]
                selected_temp_list.sort(key=lambda ele:ele.pref_percentage_nobound, reverse=True)
                ss = selected_temp_list[0]            
                logger.info(f"(최근매수부족으로인한)매수목록에 강제로 추가. {ss.code}({ss.name})를 매수목록에 추가합니다(price:{ss.value_price:,}).")
                selected_list.append(ss)
            else :
                logger.info(f"(최근매수부족으로인한)매수목록에 강제로 추가 시키려 했으나, 25% 확률로 추가시키지 않음.")
        
        amt_selected_total = sum([ s.value_price for s in selected_list ])

        if self.nation == "US" :
            msg = f"매수대상갯수:{len(selected_list)}, 매수대상금액($):{amt_selected_total:,}"
        else :
           
            msg = f"매수대상갯수:{len(selected_list)}, 매수대상금액(원):{int(amt_selected_total):,}"
            
        logger.info(msg)
        MongoDb.dblog(msg)
        
        return selected_list
    #------------------------------------------------------------------------------------
    def buy_one(self, stock:KisStock):
        msg = f"({stock.code},{stock.name}) 를 25초 후, 가격 {stock.value_price:,} 에 1주 매수신청합니다."
        logger.info(msg)
        MongoDb.dblog(msg)
        time.sleep(25)
        dict = stock.mesu_order()
        if dict.get('rt_cd') == '0' :
            msg = f"{exec_name}. 매수신청완료 ({stock.code},{stock.name}) 현재가:{stock.value_price:,}"
            logger.info(msg)
            MongoDb.dblog(msg)
            try : my_telegram.send(msg)
            except : traceback.print_exc()            
        else :
            msg = f"{exec_name}. 매수신청실패. 3분후 재시도함. ({stock.code},{stock.name}) {dict.get('msg_cd')} {dict.get('msg1')}"
            logger.info(msg)
            MongoDb.dblog(msg)
            try : my_telegram.send(msg)
            except : traceback.print_exc()
            time.sleep(3*60)
            dict = stock.mesu_order()
            msg = f"{exec_name}. 매수재신청완료 ({stock.code},{stock.name}) {dict.get('msg_cd')} {dict.get('msg1')}. 현재가:{stock.value_price:,}"
            logger.info(msg)
            MongoDb.dblog(msg)
            try : my_telegram.send(msg)
            except : traceback.print_exc()

        logger.info(f"({stock.code},{stock.name}) 매수신청결과 : {dict}")
        return dict
    #------------------------------------------------------------------------------------
    def catch_and_buy(self, stock:KisStock):
        check_period = 2*60 # second 확인주기. 4분간격
        logger.info(f"({stock.code},{stock.name} ) coef분석을 시작하여, 매수시점을 선정합니다.")
        for i in range(1,70+1) : # 4분 * 35회 = 140분 = 2시간 20분
            
            # 종료임박이면 그냥 매수함.
            if self.dt_now().strftime('%H%M') >= self.hm_end:
                logger.info(f"({stock.code},{stock.name},{i}) 종료임박으로 바로 매수를 진행하고, catch_mesu_time_from_coef을 종료합니다.")
                dict = self.buy_one(stock)            
                return True
            
            coef_p, coef_p_first, coef_p_second = stock.update_coef_p3()
            logger.info(f"({stock.code},{stock.name},{i}) coef_ps=({round(coef_p,5)},{round(coef_p_first,5)},{round(coef_p_second,5)})")
            if coef_p > 0 and coef_p_second > 0 and coef_p_second > coef_p_first :
                ran = random.SystemRandom().uniform(0,100)
                if (ran < 50) :
                    logger.info(f"({stock.code},{stock.name},{i}) coef_p가 적정값이지만, 50%확률로 이번 loop는 skip(random num {round(ran,3)} is smaller then 50).")
                    time.sleep(check_period)
                    continue

                logger.info(f"({stock.code},{stock.name},{i}) coef_p가 매수하기 적정한 값이 되었습니다(coef_p:{round(coef_p,5)}, coef_p_first:{round(coef_p_first,5)}, coef_p_second:{round(coef_p_second,5)}). 매수를 진행하고, catch_mesu_time_from_coef을 종료합니다.")
                dict = self.buy_one(stock)
                return True
        
            logger.info(f"({stock.code},{stock.name},{i}) coef_p가 적절치 않으므로 매수하지 않고 {check_period/60}분후 다시확인(coef_p:{round(coef_p,5)}, coef_p_first:{round(coef_p_first,5)}, coef_p_second:{round(coef_p_second,5)})")
            time.sleep(check_period)
            continue
            
            
        logger.info(f"({stock.code},{stock.name} ) iteration이 끝났으므로 바로 매수를 진행하고, catch_and_buy를 종료합니다.")
        dict = self.buy_one(stock)
        return True
    #------------------------------------------------------------------------------------
    def proc(self):
        time.sleep(2.2)

        if KisCommon.instance().is_holiday(self.nation): # 휴장일인경우 바로 proc종료
            KisCommon.instance().modify_process_info(self.nation) # 실행기록은 하고 종료.
            msg = f"{self.nation} 휴장일 입니다. proc종료"
            logger.info(msg)
            MongoDb.dblog(msg)
            return False

        ra = random.SystemRandom().randint(1,16)
        msg = f"{self.nation} {ra}분 후에 proc를 실행합니다."
        logger.info(msg)
        MongoDb.dblog(msg)
        time.sleep(ra*60)

        
        
        KisCommon.instance().update_properties()
        KisCommon.instance().modify_process_info(self.nation) # process실행정보 갱신. (kis.properties process_us* 갱신)
        
        selected_list = self.select_buy_list() # 매수신청대상 선정
        
        msg = ""
        if len(selected_list) == 0:
            msg = f"{self.nation} 매수신청대상 건 수 없음\n"
        else :        
            stock:KisStock
            for stock in selected_list:
                msg += f"*{self.nation} 매수신청대상 : [{stock.code}, {stock.name}, {stock.value_price:,}]\n"
        
        msg += f"매수가능금액:{KisCommon.instance().ps_amt(self.nation):,}"
        logger.info(msg)
        try : my_telegram.send(f"{exec_name}. {self.nation} \n{msg}")
        except : traceback.print_exc()
        MongoDb.dblog(msg)
        
        t_list:list = []
        for stock in selected_list: # stock만큼 thread로 실행시킴.
            t = threading.Thread(target=self.catch_and_buy, args=(stock,),daemon=True) # 매수타이밍Iteration 및 매수
            t.start()
            t_list.append(t)        
            time.sleep(0.7)

        t:threading.Thread
        for t in t_list:
            t.join()

        msg = f"{self.nation} proc를 정상 종료합니다."
        logger.info(msg)
        MongoDb.dblog(msg)

        return True
    #------------------------------------------------------------------------------------
    def exec(self):
        logMsg = f"{self.nation} kis_exec를 시작합니다."
        logger.info(logMsg)
        MongoDb.dblog(logMsg)

        # try
        while True :
        
            logger.info(f"{self.nation} time check... NOW:{self.dt_now()}, start from {self.hm_start} end to {self.hm_end}")
            if self.dt_now().weekday() in [5,6] : # 토요일, 일요일
                logger.info(f"{self.nation} 주말입니다. 다음날 아침까지 sleep.")
                time.sleep(1*60) # 1분간 sleep후 호출
                ku.sleep_until(self.hm_start,self.dt_now) # 주말이면 다음날 9시 30분까지 sleep
                continue
            if self.dt_now().strftime("%H%M") < self.hm_start :
                logger.info(f"{self.nation} 장 시작 전입니다. 시작시간까지 sleep.")
                ku.sleep_until(self.hm_start,self.dt_now) # 9시 30분이전이면, 9시 30분까지 sleep
                continue
            if self.dt_now().strftime("%H%M") > self.hm_end :
                logger.info(f"{self.nation} 장 마감입니다. 다음날 아침까지 sleep")
                ku.sleep_until(self.hm_start,self.dt_now) # 15시 15분 이후이면, 다음날 9시 30분까지 sleep
                continue
            # 오늘오전에 이미 한번 실행했다면 오후까지 슬립
            KisCommon.instance().init_process_count_today(self.nation) # 프로세스실행날짜에 따른 카운트 초기화
            today_high_noon = f"{self.dt_now().strftime('%Y-%m-%d')} {self.hm_half[:2]}:{self.hm_half[2:]}:00"

            if self.nation == "US":
                process_daily_run_count = KisCommon.instance().process_us_daily_run_count 
                process_last_run_dt = KisCommon.instance().process_us_last_run_est
            else :
                process_daily_run_count = KisCommon.instance().process_kr_daily_run_count 
                process_last_run_dt = KisCommon.instance().process_kr_last_run_kst

            logger.info(f"{self.nation} process_daily_run_count:{process_daily_run_count}, process_last_run_dt:{process_last_run_dt}, today_high_noon:{today_high_noon}")
            if process_daily_run_count == 1 and process_last_run_dt < today_high_noon and self.dt_now().strftime("%Y-%m-%d %H:%M:%S") <  today_high_noon:
                logger.info(f"{self.nation} process가 이미 오전에 1번 실행됨. 정오까지 sleep")
                ku.sleep_until(self.hm_half, self.dt_now)
                continue
            # 오늘 2번이나 실행했다면 다음날 9시 30분까지 sleep            
            if process_daily_run_count >= 2 :
                logger.info(f"{self.nation} process를 오늘은 이미 2번 실행했습니다. 다음날 아침까지 sleep")
                ku.sleep_until(self.hm_start, self.dt_now)
                continue
            
            th = threading.Thread(target=self.proc,daemon=True)
            th.start()
            logger.info(f"{self.nation} kis_process을 thread로 실행했습니다. kis_exec는 30분간 sleep합니다.")
            time.sleep(30*60) # kis_process실행후 30분간은 kis_exec를 sleep.                
        
#====================================================================================


def kis_exec(nation="US"):
    if nation == 'US' : KisExec("US").exec()
    elif nation == 'KR' : KisExec("KR").exec()
#------------------------------------------------------
def kis_brief(nation="US"): # 매일 아침 마다 snp nasdaq schd의 등략율 로그출력
    logger.info(f"{nation} kis_brief 시작")
    if nation == "US" : dt_now = ku.dt_et_now
    else : dt_now = ku.dt_kst_now
    dt_now = ku.dt_et_now if nation=="US" else ku.dt_kst_now
    brief_hm = "0947" if nation=="US" else "0917"
    # brief_hm = "0941" if nation=="US" else "1640"
    
    while True:        
        if dt_now().weekday() in [5,6] : # 토요일, 일요일
            logger.info(f"{nation} weekday")
            time.sleep(1*60) # 1분간 sleep후 호출
            ku.sleep_until(brief_hm, dt_now)
            continue
        elif dt_now().strftime("%H%M") < brief_hm :
            logger.info(f"{nation} {dt_now().strftime('%H%M')} < {brief_hm} ")
            ku.sleep_until(brief_hm, dt_now)
            continue
        elif dt_now().strftime("%H%M") > brief_hm :
            logger.info(f"{nation} {dt_now().strftime('%H%M')} > {brief_hm} ")
            ku.sleep_until(brief_hm, dt_now)
            continue
        elif KisCommon.instance().is_holiday(nation):
            logger.info(f"{nation} holiday")
            time.sleep(1*60)
            ku.sleep_until(brief_hm, dt_now)
            continue
        
        # KODEX미국S&P500, KODEX미국나스닥100, KODEX미국배당다우존스
        target_list = ['SCHX','SCHG','SCHD'] if nation=="US" else ['379800','379810','489250'] 
        KisCommon.instance().update_properties()
        rstr = ""
        for target in target_list:
            stock = KisStock(target)
            stock.update_current_values()
            stock.update_coef_p()
            stock.update_daily_coef_p()
            stock.update_dailyprice()
            dailyprice_avg_rate = round( (stock.value_price - stock.dailyprice_avg) / stock.dailyprice_avg * 100 , 2)
            rstr += f"*{stock.code}({stock.name})-today:{stock.value_rate}(coef:{round(stock.minute_coef_p,4)}),15day:{dailyprice_avg_rate}(coef:{round(stock.daily_coef_p,4)})\n"
        rstr = rstr[:-1]
        logger.info(rstr)
        MongoDb.dblog(logMsg)
        try : my_telegram.send(rstr)
        except : traceback.print_exc()
        time.sleep(60)
        
        

#------------------------------------------------------
def say_goodbye():
    logMsg = "KIS ALL를 종료합니다."
    logger.info(logMsg)
    try : my_telegram.send(f"{exec_name}. {logMsg}")
    except : traceback.print_exc()
    MongoDb.dblog(logMsg)
    pass
        
#------------------------------------------------------
exec_name = os.path.splitext( os.path.basename(__file__) )[0]
if __name__ == '__main__':
    logMsg = "KIS ALL를 시작합니다."
    logger.info(logMsg)
    try : my_telegram.send(f"{exec_name}. {logMsg}")
    except : traceback.print_exc()
    MongoDb.dblog(logMsg)
    atexit.register(say_goodbye)

    try :
        th1 = threading.Thread(target=kis_exec, args=("US",), daemon=True)
        th2 = threading.Thread(target=kis_exec, args=("KR",), daemon=True)
        th3 = threading.Thread(target=kis_brief, args=("US",), daemon=True)
        th4 = threading.Thread(target=kis_brief, args=("KR",), daemon=True)
        
        th1.start()
        time.sleep(2.5)
        th2.start()
        time.sleep(2.5)
        th3.start()
        time.sleep(0.5)
        th4.start()
        time.sleep(0.5)
        
        th1.join()
        th2.join()
        th3.join()
        th4.join()
    except KeyboardInterrupt as ee:
        logger.info("KeyboardInterrupt로 kis_exec_all를 종료합니다.")
