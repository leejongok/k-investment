import random

import kis_util as ku
from kis_common import KisCommon

logger = ku.getLogger("calc")

class KisCalc :
    def __init__(self):
        self.nation:str = None # 국장:KR, 미장:US
        self.code:str = None 
        self.name:str = None 

        self.pref_score:float = None 
        self.value_price:float = None # 현재가
        self.value_rate:float = None # 전일대비등락율
        self.dailyprice_avg:float = None # 15일평균가
        self.buy_1:int = None # 오늘매수
        self.buy_5:int = None # 일주일간매수(5영업일)

        self.pref_percentage:float = None # result
        self.buy_stock_now:bool = None # result

        self.pref_percentage_nobound:float = None # bound[min:2,max:92] 하기 전의 값을 저장함
        
    def calc(self):
        rate15day = ((self.value_price-self.dailyprice_avg)/self.dailyprice_avg) * 100
        rate15day = round(rate15day,3)
        rate_of_pref = self.pref_score * 0.01
        logger.info(f"---- calculate_pref_percentage. {self.code}, {self.name} ----")
        logger.info(f"---- [pref_score:{self.pref_score}] [RateOfPref:{rate_of_pref}] [전일대비등락율:{self.value_rate}] [15일평균대비등락율:{rate15day}] [금일체결수량:{int(self.buy_1)}] [주간체결수량:{int(self.buy_5)}] ----")
        
        pref_coef = KisCommon.instance().pref_coef_us if self.nation == 'US' else KisCommon.instance().pref_coef_kr

        self.pref_percentage = self.pref_score * pref_coef
        logger.info(f"({self.code}, init : pref_score * pref_coef)\t {self.pref_score} * {pref_coef} => {round(self.pref_percentage,4)} ")

        # multiple_rate = -15 # 전일대비등락율배수
        multiple_rate = -12 # 전일대비등락율배수
        self.pref_percentage += multiple_rate * self.value_rate * rate_of_pref
        logger.info(f"({self.code}, {multiple_rate} * 전일대비등락율 * rate_of_pref)\t {multiple_rate} * {self.value_rate} * {rate_of_pref} => {round(self.pref_percentage,4)}")

        # logger.info(f"({self.code}, 15일평균가대비등략율 :  (당일가격 - 15일평균가격) / 15일평균가격) * 100\t ({self.value_price} - {self.dailyprice_avg}) / {self.dailyprice_avg} * 100 => {rate15day}")
        # multiple_15rate = -22 # 15일평균대비등락율
        # multiple_15rate = -23 # 15일평균대비등락율
        multiple_15rate = -18 # 15일평균대비등락율
        self.pref_percentage += multiple_15rate * rate15day * rate_of_pref
        logger.info(f"({self.code}, {multiple_15rate} * 15일평균대비등락율 * rate_of_pref)\t {multiple_15rate} * {rate15day} * {rate_of_pref} => {round(self.pref_percentage,4)}")
        
        # multiple_buytoday = -100 # 금일체결수량
        multiple_buytoday = -75 # 금일체결수량
        self.pref_percentage += multiple_buytoday * self.buy_1 * rate_of_pref
        logger.info(f"({self.code}, {multiple_buytoday} * 금일체결수량 * rate_of_pref)\t {multiple_buytoday} * {self.buy_1} * {rate_of_pref} => {round(self.pref_percentage,4)}")

        # multiple_buyweek = -26 # 주간체결수량
        # multiple_buyweek = -20 # 주간체결수량
        multiple_buyweek = -16 # 주간체결수량
        self.pref_percentage += multiple_buyweek * self.buy_5 * rate_of_pref
        logger.info(f"({self.code}, {multiple_buyweek} * 주간체결수량 * rate_of_pref)\t {multiple_buyweek} * {self.buy_5} * {rate_of_pref} => {round(self.pref_percentage,4)}")

        self.pref_percentage = max( 2, self.pref_percentage )
        self.pref_percentage = min( 92, self.pref_percentage )
        self.pref_percentage = round(self.pref_percentage,4)
        self.pref_percentage_nobound = self.pref_percentage
        logger.info(f"({self.code}, bound[min:2,max:92]) => {self.pref_percentage}")   
        rnd = round(random.SystemRandom().uniform(0,100),4)
        self.buy_stock_now = rnd < self.pref_percentage 
        logger.info(f"({self.code}, random value < pref_percentage)\t {rnd} < {self.pref_percentage} => buy_stock_now : {self.buy_stock_now}")
        return (self.pref_percentage, self.buy_stock_now)
    


