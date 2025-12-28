import kis_util as ku
from kis_common import KisCommon
from kis_calc import KisCalc
import inspect
import datetime
import random
import time
logger = ku.getLogger("stock")
class KisStock:

    def __init__(self, code) :
        self.code = code
        sect = ku.read_section(code)
        self.nation = sect.get('nation')
        self.name = sect.get('name')
        self.pref_score = float(sect.get("pref_score")) if sect.get("pref_score") else 5
        self.__dailyprice_avg = float(sect.get('dailyprice_avg')) if sect.get('dailyprice_avg') else 0
        # self.__dailyprice_expired_kst=sect.get('dailyprice_expired_kst') if sect.get('dailyprice_expired_kst') else '0000-00-00 00:00:00'
        self.__buy_1=int(float(sect.get('buy_1'))) if sect.get('buy_1') else 0
        self.__buy_1_amt = float(sect.get('buy_1_amt')) if sect.get('buy_1_amt') else 0
        self.__buy_5=int(float(sect.get('buy_5'))) if sect.get('buy_5') else 0
        self.__buy_5_amt = float(sect.get('buy_5_amt')) if sect.get('buy_5_amt') else 0
        self.__buys_updated_kst=sect.get('buys_updated_kst') if sect.get('buys_updated_kst') else '0000-00-00 00:00:00'
        
        self.__value_price = float(sect.get('value_price')) if sect.get('value_price') else 0
        self.__value_rate = float(sect.get('value_rate')) if sect.get('value_rate') else 0
        self.__values_updated_kst = sect.get('values_updated_kst') if sect.get('values_updated_kst') else '0000-00-00 00:00:00'

        self.daily_coef_p = 0.0
        self.minute_coef_p = 0.0
        self.minute_coef_p_first = 0.0
        self.minute_coef_p_second = 0.0
        self.pref_percentage = 0.0 # 매수가능 %, calculate_pref_percentage 에서 계산
        self.buy_stock_now = False # 오늘 매수할지 말지(KisList.decide_buy_stock 에서 계산 후 세팅됨)

        self.pref_percentage_nobound = 0.0 # bound[min:2,max:92] 하기 전의 값.

    def calculate_pref_percentage(self):    
        calc = KisCalc()

        calc.nation = self.nation
        calc.code = self.code
        calc.name = self.name

        calc.pref_score = self.pref_score
        calc.value_rate = self.value_rate
        calc.value_price = self.value_price
        calc.dailyprice_avg = self.dailyprice_avg
        calc.buy_1 = self.buy_1
        calc.buy_5 = self.buy_5

        calc.calc()
        
        self.pref_percentage = calc.pref_percentage
        self.buy_stock_now = calc.buy_stock_now
        self.pref_percentage_nobound = calc.pref_percentage_nobound

        print(self.pref_percentage, self.buy_stock_now)
        


    def update_dailyprice(self):
        self.dailyprice_avg = round( KisCommon.instance().overseas_dailyprice_avg(self.code) if self.nation=='US' else KisCommon.instance().inquire_daily_avg(self.code) , 2 )
    
    def update_daily_coef_p(self, count=15):
        self.daily_coef_p = KisCommon.instance().overseas_dailyprice_coef_p(self.code,count) if self.nation=="US" else KisCommon.instance().inquire_daily_coef_p(self.code, count)
        
    
    def update_coef_p(self, count=15)->float:
        self.minute_coef_p = KisCommon.instance().overseas_minute_coef_p(self.code, count) if self.nation=='US' else KisCommon.instance().inquire_minute_coef_p(self.code, count)
        return self.minute_coef_p
    
    def update_coef_p3(self, count=32)->tuple:
        self.minute_coef_p, self.minute_coef_p_first, self.minute_coef_p_second = KisCommon.instance().overseas_minute_coef_p3(self.code, count) if self.nation=='US' else KisCommon.instance().inquire_minute_coef_p3(self.code, count)
        return (self.minute_coef_p, self.minute_coef_p_first, self.minute_coef_p_second)

    def update_buys(self):
        dt_now = ku.dt_et_now if self.nation == "US" else ku.dt_kst_now
        dt_from = (dt_now()-datetime.timedelta(days=6)).strftime('%Y%m%d')
        dt_to = dt_now().strftime('%Y%m%d')
        # logger.info(f"[{self.code}] update_buys. {dt_from}~{dt_to}")
        ll = KisCommon.instance().overseas_inquire_ccnl_list(dt_from,dt_to,self.code) if self.nation=='US' else KisCommon.instance().inquire_ccld_list(dt_from,dt_to,self.code)
        self.update_buys_from_list(ll)

    def update_buys_from_list(self, result_list:list):
        dt_now = ku.dt_et_now if self.nation == "US" else ku.dt_kst_now
        today = dt_now().strftime('%Y%m%d')
        self.buy_1 = int(sum([d.get('count') for d in result_list if d.get('pdno')==self.code and d.get('dt')==today ]))
        self.buy_1_amt = sum([d.get('count')*d.get('price') for d in result_list if d.get('pdno')==self.code and d.get('dt')==today ])
        self.buy_5 = int(sum([d.get('count') for d in result_list if d.get('pdno')==self.code ]))
        self.buy_5_amt = sum([d.get('count')*d.get('price') for d in result_list if d.get('pdno')==self.code])
        self.buys_updated_kst = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    def update_current_values(self):
        di = KisCommon.instance().overseas_price_values(self.code) if self.nation=='US' else KisCommon.instance().inquire_price_values(self.code)
        price:float = di.get("price")
        rate:float = di.get("rate")
        self.value_price = price
        self.value_rate = rate
        self.values_updated_kst = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        return price

    def update_properties_all(self):
        self.update_dailyprice()
        # self.update_coef_p()
        self.update_buys()
        self.update_current_values()

    def mesu_order(self)->dict:
        result = {}
        price = self.update_current_values()

        if self.nation == 'US':
            order_price = price + price*0.002 # 0.2% 높은 가격으로 
            order_price = round(order_price,2)
            logger.info(f"해외매수주문실행. [{self.code},{self.name}] 현재가:{price:,}, 주문가:{order_price:,}")
            result = KisCommon.instance().overseas_mesu_order(self.code, order_price)
            result['order_price'] = order_price
            
        elif self.nation == 'KR':
            logger.info(f"국내(시장가)매수주문실행. [{self.code},{self.name}] 현재가:{price:,}")
            result = KisCommon.instance().order_cash(self.code)            

        result['current_price'] = price
        logger.info(f"매수주문결과 ::: {result}")
        return result

    @property
    def dailyprice_avg(self): return self.__dailyprice_avg
    @dailyprice_avg.setter
    def dailyprice_avg(self,v):
        self.__dailyprice_avg = v
        ku.write_property(self.code, inspect.currentframe().f_code.co_name ,v)
        
    
    @property
    def buy_1(self): return self.__buy_1
    @buy_1.setter
    def buy_1(self,v):
        self.__buy_1 = v
        ku.write_property(self.code, inspect.currentframe().f_code.co_name ,v)

    @property
    def buy_1_amt(self): return self.__buy_1_amt
    @buy_1_amt.setter
    def buy_1_amt(self,v):
        self.__buy_1_amt = v
        ku.write_property(self.code, inspect.currentframe().f_code.co_name ,v)

    @property
    def buy_5(self): return self.__buy_5
    @buy_5.setter
    def buy_5(self,v):
        self.__buy_5 = v
        ku.write_property(self.code, inspect.currentframe().f_code.co_name ,v)

    @property
    def buy_5_amt(self): return self.__buy_5_amt
    @buy_5_amt.setter
    def buy_5_amt(self,v):
        self.__buy_5_amt = v
        ku.write_property(self.code, inspect.currentframe().f_code.co_name ,v)

    @property
    def buys_updated_kst(self): return self.__buys_updated_kst
    @buys_updated_kst.setter
    def buys_updated_kst(self,v):
        self.__buys_updated_kst = v
        print(self.code, inspect.currentframe().f_code.co_name ,v)
        ku.write_property(self.code, inspect.currentframe().f_code.co_name ,v)

    
    @property
    def value_price(self): return self.__value_price
    @value_price.setter
    def value_price(self,v): 
        self.__value_price = v
        ku.write_property(self.code, inspect.currentframe().f_code.co_name ,v)

    @property
    def value_rate(self): return self.__value_rate
    @value_rate.setter
    def value_rate(self,v):
        self.__value_rate = v
        ku.write_property(self.code, inspect.currentframe().f_code.co_name ,v)

    @property
    def values_updated_kst(self): return self.__values_updated_kst
    @values_updated_kst.setter
    def values_updated_kst(self,v):
        self.__values_updated_kst = v
        ku.write_property(self.code, inspect.currentframe().f_code.co_name ,v)

    

#---------------------------------------------------------------------------
class KisList:
    stocks:list = []
    
    @staticmethod
    def load_stocks(nation="US"):
        KisList.stocks.clear()
        props = ku.read_properties()
        for key in props:
            print( key, props[key], props[key].get('nation') )
            if props[key].get('nation') != None and props[key].get('nation').upper() == nation: # US:미국주식, KR:한국주식
                KisList.stocks.append( KisStock(key) )  
                
    @staticmethod
    def update_stocks():
        if len(KisList.stocks)==0: raise Exception("Error. load_stocks first!")
        s:KisStock
        for s in KisList.stocks:
            s.update_properties_all()
            time.sleep(0.4)
        
    @staticmethod
    def calculate_pref_percentages():
        if len(KisList.stocks)==0: raise Exception("Error. load_stocks first!")
        s:KisStock
        for s in KisList.stocks:
            s.calculate_pref_percentage()
            
    
#---------------------------------------------------------------------------

if __name__ == '__main__':
    # stock = KisStock("493420") # SOL 미국배당다우존스TR
    # # stock.update_dailyprice()
    # stock.update_properties_all()
    # KisList.load_stocks("KR")
    # KisList.update_stocks()
    # stock = KisStock("SCHD")
    # stock.update_properties_all()
    # stock.calculate_pref_percentage()
    # print(stock.pref_score, stock.pref_percentage)
    # stock = KisStock("458730") # TIGER Div DowJones
    # a,b,c = stock.update_coef_p3()
    # print(a,b,c)
    # stock.calculate_pref_percentage()
    KisCommon.instance().update_properties()
    KisList.load_stocks("US")
    KisList.update_stocks()
    KisList.calculate_pref_percentages()
    import kis_stat as ks
    hit_stat = ks.hit_count_stat( [ s.pref_percentage*0.01 for s in KisList.stocks ] ) # 단위가 %이므로 0.01곱해줌
    msg = f"매수확률 :: 1개이상매수확률={hit_stat.get('hit1')}, 2개이상매수확률={hit_stat.get('hit2')}, 3개이상매수확률={hit_stat.get('hit3')}"
    print(msg)
    # KisCommon.instance().update_properties()
    # stock = KisStock("379780")
    # stock.update_current_values()
    # stock.update_dailyprice()
    # dailyprice_avg_rate = round( (stock.value_price - stock.dailyprice_avg) / stock.dailyprice_avg * 100 , 3)
    # print(stock.code, stock.name, stock.value_price, stock.value_rate, stock.dailyprice_avg, dailyprice_avg_rate)
    
    





    
