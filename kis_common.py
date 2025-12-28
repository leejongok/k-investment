
import datetime
import requests, json
import numpy as np
import kis_stat as ks
import kis_util as ku
import inspect

logger = ku.getLogger("common")

class KisCommon :

    __kc = None
    @staticmethod
    def instance():
        if KisCommon.__kc != None : 
            return KisCommon.__kc
        else : 
            KisCommon.__kc = KisCommon()
            return KisCommon.__kc
    #----------------------------------------------------------
    def __init__(self) :        
        self.url = ""
        self.appKey = ""
        self.appSecret = ""
        self.acntNo = ""
        self.acntPrdtCd = ""
        self.acntPrdtCd_p = ""
        self.accessToken = ""
        self.accessToken_expired_kst = ""
        self.pref_coef_us = 1.0 # pref_score에 곱해주는 값. pref_coef가 높으면 매수확률이 올라감.
        self.pref_coef_kr = 1.0
        self.amt_day_upperbound_us = 0.0 # 하루 최대 매수가능금액(단위:달러). 미국주식매수시 사용
        self.amt_week_upperbound_us = 0.0 # 일주일 최대 매수가능금액(단위:달러). 미국주식매수시 사용
        self.amt_day_upperbound_kr = 0 # 한국주식 매수시 사용
        self.amt_week_upperbound_kr = 0 # 한국주식 매수시 사용

        self.__process_us_last_run_est = "" # 미국주식 프로세스 마지막으로 실행한 일시(0000-00-00 00:00:00)
        self.__process_us_daily_run_count = 0 # 미국주식 프로세스 오늘 실행한 횟수
        self.__process_kr_last_run_kst = "" # 미국주식 프로세스 마지막으로 실행한 일시(0000-00-00 00:00:00)
        self.__process_kr_daily_run_count = 0 # 미국주식 프로세스 오늘 실행한 횟수

        self.update_properties()
    #----------------------------------------------------------
    @property
    def process_us_last_run_est(self): return self.__process_us_last_run_est
    @process_us_last_run_est.setter
    def process_us_last_run_est(self,v) :
        self.__process_us_last_run_est = v
        ku.write_property("DEFAULT", inspect.currentframe().f_code.co_name ,v)
    
    @property
    def process_us_daily_run_count(self): return self.__process_us_daily_run_count
    @process_us_daily_run_count.setter
    def process_us_daily_run_count(self,v) :
        self.__process_us_daily_run_count = v
        ku.write_property("DEFAULT", inspect.currentframe().f_code.co_name ,v)

    @property
    def process_kr_last_run_kst(self): return self.__process_kr_last_run_kst
    @process_kr_last_run_kst.setter
    def process_kr_last_run_kst(self,v) :
        self.__process_kr_last_run_kst = v
        ku.write_property("DEFAULT", inspect.currentframe().f_code.co_name ,v)

    @property
    def process_kr_daily_run_count(self): return self.__process_kr_daily_run_count
    @process_kr_daily_run_count.setter
    def process_kr_daily_run_count(self,v) :
        self.__process_kr_daily_run_count = v
        ku.write_property("DEFAULT", inspect.currentframe().f_code.co_name ,v)
    #----------------------------------------------------------
    def init_process_count_today_us(self): # 이전날짜에 실행되었다면, count는 0
        nowdt = ku.dt_et_now().strftime("%Y-%m-%d %H:%M:%S")
        if self.process_us_last_run_est[:10] < nowdt[:10]: 
            self.process_us_daily_run_count = 0

    def init_process_count_today_kr(self):
        nowdt = ku.dt_kst_now().strftime("%Y-%m-%d %H:%M:%S")
        if self.process_kr_last_run_kst[:10] < nowdt[:10]: 
            self.process_kr_daily_run_count = 0

    def init_process_count_today(self,nation="US"):
        if nation == "US": self.init_process_count_today_us()
        else : self.init_process_count_today_kr()

    def modify_process_info_us(self) :
        nowdt = ku.dt_et_now().strftime("%Y-%m-%d %H:%M:%S")
        if nowdt[:10] == self.process_us_last_run_est[:10] : # 현재날짜와 최근실행날짜가 동일하면, 당일에 이미 실행을 했었으므로, 카운트를 올림
            self.process_us_daily_run_count += 1
        else : # 날짜가 다르면, 당일 처음 실행하는 것이므로, 카운트를 1로 변경
            self.process_us_daily_run_count = 1
        self.process_us_last_run_est = nowdt # 실행일시 갱신

    def modify_process_info_kr(self) :
        nowdt = ku.dt_kst_now().strftime("%Y-%m-%d %H:%M:%S")
        if nowdt[:10] == self.process_kr_last_run_kst[:10] : # 현재날짜와 최근실행날짜가 동일하면, 당일에 이미 실행을 했었으므로, 카운트를 올림
            self.process_kr_daily_run_count += 1
        else : # 날짜가 다르면, 당일 처음 실행하는 것이므로, 카운트를 1로 변경
            self.process_kr_daily_run_count = 1
        self.process_kr_last_run_kst = nowdt # 실행일시 갱신

    def modify_process_info(self, nation="US") :
        if nation=="US": self.modify_process_info_us()
        else : self.modify_process_info_kr()


    #----------------------------------------------------------
    def update_properties(self):
        logger.info(f"loading properties")
        
        df = ku.read_section("DEFAULT")

        self.url =  df['url']
        self.appKey = df['appKey']
        self.appSecret = df['appSecret']
        self.acntNo = df['acntNo']
        self.acntPrdtCd = df['acntPrdtCd']
        self.acntPrdtCd_p = df['acntPrdtCd_p']
        self.accessToken = df['accessToken']
        self.accessToken_expired_kst = df['accesstoken_expired_kst']
        self.pref_coef_us = float(df['pref_coef_us'])
        self.pref_coef_kr = float(df['pref_coef_kr'])
        self.amt_day_upperbound_us = float(df['amt_day_upperbound_us'])
        self.amt_week_upperbound_us = float(df['amt_week_upperbound_us'])
        self.amt_day_upperbound_kr = float(df['amt_day_upperbound_kr'])
        self.amt_week_upperbound_kr = float(df['amt_week_upperbound_kr'])

        self.__process_us_last_run_est = df['process_us_last_run_est']
        self.__process_us_daily_run_count = int(float(df['process_us_daily_run_count']))
        self.__process_kr_last_run_kst = df['process_kr_last_run_kst']
        self.__process_kr_daily_run_count = int(float(df['process_kr_daily_run_count']))

        

    #----------------------------------------------------------
    def __check_and_update_token(self):
        
        now = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S') # 2024-11-13 00:21:20
        if now >= self.accessToken_expired_kst : 
            logger.info(f"the token expired. now:{now}, expired:{self.accessToken_expired_kst}")
            self.__update_token()            
            logger.info(f"the token updated. now:{now}, expired:{self.accessToken_expired_kst}")
            return True
        else : 
            return False
        
    #----------------------------------------------------------
    def __update_token(self):
        
        
        body = {"grant_type":"client_credentials",
                "appkey":self.appKey, 
                "appsecret":self.appSecret}

        sendUrl = self.url + '/oauth2/tokenP'
        res = requests.post(sendUrl, data=json.dumps(body))
        json_data = res.json()
        self.accessToken = json_data['access_token']
        self.accessToken_expired_kst =  json_data['access_token_token_expired']
        logger.info(f"token updated.")
        # 토큰 변경되었으면 프로퍼티파일에 저장.
        ku.write_property('DEFAULT','accessToken',self.accessToken)
        ku.write_property('DEFAULT','accesstoken_expired_kst',self.accessToken_expired_kst)
        
    #----------------------------------------------------------
    def __str__(self) :
        return f"""token : {self.accessToken}\nexpired : {self.accessToken_expired_kst}"""
    #----------------------------------------------------------
    def overseas_price(self, symb:str)->dict: # 해외주식 현재체결가[v1_해외주식-009],        
        # base	전일종가, last	현재가, diff	대비, rate	등락율
        self.__check_and_update_token()
        sendUrl = self.url + '/uapi/overseas-price/v1/quotations/price'
        headers = { 
            "content-type":"application/json; charset=utf-8",
            'appKey': self.appKey,
            'appSecret': self.appSecret,
            'authorization': 'Bearer ' + self.accessToken,
            'tr_id':'HHDFS00000300',         
            }
        params = {
            'AUTH':"", # 사용자권한정보
            'EXCD':"AMS", # 거래소코드, NYS : 뉴욕, NAS : 나스닥, AMS : 아멕스
            'SYMB' : symb, # 종목코드        
        }
        res = requests.get(sendUrl, headers=headers, params=params)    
        json_res = res.json()
        return json_res
    #----------------------------------------------------------
    def overseas_price_values(self, symb:str)->dict:
        json_res = self.overseas_price(symb)
        output:dict = json_res.get('output')
        price = float(output.get("last"))
        rate = float(output.get('rate'))
        return {"price":price, "rate":rate}
    
    #----------------------------------------------------------
    def overseas_dailyprice(self, symb:str)->dict: # 해외주식 기간별시세[v1_해외주식-010]
        self.__check_and_update_token()
        # xymd 일자(YYYYMMDD), clos	종가, rate	등락율, tvol	거래량
        sendUrl = self.url + '/uapi/overseas-price/v1/quotations/price'
        headers = { 
            "content-type":"application/json; charset=utf-8",
            'appKey': self.appKey,
            'appSecret': self.appSecret,
            'authorization': 'Bearer ' + self.accessToken,
            'tr_id':'HHDFS76240000',         
            }
        params = {
            'AUTH':"", # 사용자권한정보
            'EXCD':"AMS", # 거래소코드, NYS : 뉴욕, NAS : 나스닥, AMS : 아멕스
            'SYMB' : symb, # 종목코드   
            'GUBN' : '0', # 일/주/월구분   
            'BYMD' : ''  , # 조회기준일자
            'MODP' : '0', # 수정주가반영여부
        }
        res = requests.get(sendUrl, headers=headers, params=params)    
        json_res = res.json()
        return json_res
    #----------------------------------------------------------
    def overseas_dailyprice_list(self, symb:str, count:int)->list:
        json_res = self.overseas_dailyprice(symb)
        output2:list[dict] = json_res.get("output2")
        for d in output2:
            d['dt'] = d.get('xymd')
            d['price'] = float(d.get('clos'))
            d['vol'] = float(d.get('tvol'))
        return output2[:count]
    #----------------------------------------------------------
    def overseas_dailyprice_coef_p(self, symb:str, count=15)->float:
        output_list = self.overseas_dailyprice_list(symb,count)
        return ks.price_coef(output_list)
    #----------------------------------------------------------
    def overseas_dailyprice_avg(self, symb:str, count=16)->float:
        
        output_list = self.overseas_dailyprice_list(symb, count)
        p_list = [d.get('price') for d in output_list if d.get('dt') != ku.dt_et_now().strftime('%Y%m%d') ] #아직 완료시점이 아닌 오늘데이터는, 평균계산에서 제외한다.
        avg = np.array(p_list).mean()        
        return avg
    
    #----------------------------------------------------------
    def overseas_minute(self, symb:str, count)->dict: # 해외주식분봉조회[v1_해외주식-030]
        self.__check_and_update_token()
        sendUrl = self.url + '/uapi/overseas-price/v1/quotations/inquire-time-itemchartprice'
        headers = { 
            "content-type":"application/json; charset=utf-8",
            'appKey': self.appKey,
            'appSecret': self.appSecret,
            'authorization': 'Bearer ' + self.accessToken,
            'tr_id':'HHDFS76950200',
            }
        params = {
            'AUTH':"", # 사용자권한정보
            'EXCD':"AMS", # 거래소코드, NYS : 뉴욕, NAS : 나스닥, AMS : 아멕스
            'SYMB' : symb, # 종목코드   
            'NMIN' : '1', # 분갭   분단위(1: 1분봉, 2: 2분봉, ...)
            'PINC' : '1', # 전일포함여부  0:당일 1:전일포함
            'NEXT' : ''  , # 다음여부
            'NREC' : count, # 요청갯수  레코드요청갯수 (최대 120)
            'FILL' : '', # 미체결채움구분
            'KEYB' : '', # NEXT KEY BUFF

        }
        res = requests.get(sendUrl, headers=headers, params=params)    
        json_res = res.json()
        
        return json_res
    #----------------------------------------------------------
    def overseas_minute_list(self, symb:str, count)->list:
        json_res = self.overseas_minute(symb, count)
        # output2:list[dict] = json_res.get("output2")
        output2:list = json_res.get("output2")
        for d in output2:
            d['dt'] = d.get('xymd')+d.get('xhms')
            d['price'] = float(d.get('last'))
            d['vol'] = float(d.get('evol'))
        return output2
    #----------------------------------------------------------
    def overseas_minute_coef_p(self, symb:str, count)->float :
        output_list = self.overseas_minute_list(symb, count)
        return ks.price_coef(output_list)
    #----------------------------------------------------------
    def overseas_minute_coef_p3(self, symb:str, count)->tuple: # (28coef_p, first16coef_p, last16coef_p)
        output_list = self.overseas_minute_list(symb, count)
        return ks.price_coef3(output_list)

    

    #----------------------------------------------------------
    def overseas_inquire_ccnl(self, dt_from:str, dt_to:str, pdno="%") : # 해외주식 주문체결내역[v1_해외주식-007], odno로 검색안됨(11.23)
        # ord_dt	주문일자, ord_tmd	주문시각, pdno	상품번호, ft_ccld_qty	FT체결수량, ft_ccld_unpr3	FT체결단가3, ft_ccld_amt3	FT체결금액3, 
        # dmst_ord_dt	국내주문일자, thco_ord_tmd	당사주문시각
        self.__check_and_update_token()
        sendUrl = self.url + '/uapi/overseas-stock/v1/trading/inquire-ccnl'
        headers = { 
            "content-type":"application/json; charset=utf-8",
            'appKey': self.appKey,
            'appSecret': self.appSecret,
            'authorization': 'Bearer ' + self.accessToken,
            'tr_id':'TTTS3035R',
            }
        params = {
            'CANO':self.acntNo, # 종합계좌번호
            'ACNT_PRDT_CD':self.acntPrdtCd, # 계좌상품코드
            'PDNO':pdno, # 상품번호  전종목일 경우 "%" 입력
            'ORD_STRT_DT':dt_from, # 주문시작일자
            'ORD_END_DT':dt_to, # 주문종료일자
            'SLL_BUY_DVSN':'02', # 매도매수구분 02 : 매수
            'CCLD_NCCS_DVSN':'01', # 체결미체결구분 00 : 전체  01 : 체결  02 : 미체결
            'OVRS_EXCG_CD' : '%', # 해외거래소코드   AMEX : 아멕스
            'SORT_SQN' : 'DS', # 정렬순서   DS : 정순  AS : 역순
            'ORD_DT':'', # 주문일자
            'ORD_GNO_BRNO':'', # 주문채번지점번호
            'ODNO':'', # 주문번호

            'CTX_AREA_NK200' : ''  , # 연속조회검색조건200
            'CTX_AREA_FK200' : '', # 연속조회키200
        }
        res = requests.get(sendUrl, headers=headers, params=params)    
        json_res = res.json()
        return json_res
    #----------------------------------------------------------
    def overseas_inquire_ccnl_list(self, dt_from:str, dt_to:str, pdno="%")->list :
        json_res = self.overseas_inquire_ccnl(dt_from, dt_to, pdno)
        output:list = json_res.get("output")
        for d in output:
            d['dt'] = d.get('ord_dt')
            d['count'] = float(d.get('ft_ccld_qty'))
            d['price'] = float(d.get('ft_ccld_unpr3'))
        return output
    
    #----------------------------------------------------------
    def overseas_valance(self): # 해외주식 잔고[v1_해외주식-006]
        # frcr_pchs_amt1 외화매입금액1, tot_evlu_pfls_amt 총평가손익금액
        self.__check_and_update_token()
        sendUrl = self.url +'/uapi/overseas-stock/v1/trading/inquire-balance'
        headers = { 
            "content-type":"application/json",
            'appKey': self.appKey,
            'appSecret': self.appSecret,
            'authorization': 'Bearer ' + self.accessToken,
            'tr_id':'TTTS3012R', # 거래ID
            'tr_cont':'',
            'custtype':'P',
            # 'hashkey': hashKey
            #'mac_address':macAddress

            }
        params = {
            'CANO':self.acntNo, # 종합계좌번호
            'ACNT_PRDT_CD':self.acntPrdtCd, # 계좌상품코드
            'OVRS_EXCG_CD' : 'NASD', # 해외거래소코드 , NASD : 미국전체
            'TR_CRCY_CD' : 'USD', # 거래통화코드, USD : 미국달러
            'CTX_AREA_FK200':"", # 연속조회검색조건100 공란 : 최초 조회시 이전 조회 Output CTX_AREA_FK100 값 : 다음페이지 조회시(2번째부터)
            'CTX_AREA_NK200':"" # 연속조회키100
        }
        res = requests.get(sendUrl, headers=headers, params=params)    
        json_res = res.json()
        return json_res
    
    
    #----------------------------------------------------------
    def overseas_mesu_order(self, pdno:str, price:str, qty=1) -> dict: # 해외주식 주문[v1_해외주식-001]
        # rt_cd	성공 실패 여부, KRX_FWDG_ORD_ORGNO	한국거래소전송주문조직번호, ODNO	주문번호
        self.__check_and_update_token()
        sendUrl = self.url + '/uapi/overseas-stock/v1/trading/order'
        headers = { 
            "content-type":"application/json; charset=utf-8",
            'appKey': self.appKey,
            'appSecret': self.appSecret,
            'authorization': 'Bearer ' + self.accessToken,
            'tr_id':'TTTT1002U',  #     TTTT1002U : 미국 매수 주문, TTTT1006U : 미국 매도 주문
            }
        body = {
            'CANO': self.acntNo, # 종합계좌번호
            'ACNT_PRDT_CD' : self.acntPrdtCd, # 계좌상품코드
            'OVRS_EXCG_CD' : 'AMEX', # NASD : 나스닥, NYSE : 뉴욕, AMEX : 아멕스
            'PDNO' : pdno, #종목코드
            'ORD_QTY' : f'{qty}', #주문수량
            'OVRS_ORD_UNPR' : f'{price}', # 1주당 가격, * 시장가의 경우 1주당 가격을 공란으로 비우지 않음 "0"으로 입력
            'ORD_SVR_DVSN_CD' : '0', # 주문서버구분코드
            'ORD_DVSN' : '00', # 주문구분, 00 : 지정가, 시장가없음
        }
        
        res = requests.post(sendUrl, headers=headers, data=json.dumps(body))
        json_res = res.json()
        return json_res
    
    #----------------------------------------------------------
    def overseas_chartprice(self, ymd_from=None, ymd_to=None)->dict: # 해외주식 종목/지수/환율기간별시세(일/주/월/년)[v1_해외주식-012]
        if not ymd_from : ymd_from = ku.dt_et_now().strftime("%Y%m%d")
        if not ymd_to : ymd_to = ku.dt_et_now().strftime("%Y%m%d")
        self.__check_and_update_token()
        sendUrl = self.url + '/uapi/domestic-stock/v1/quotations/chk-holiday'
        headers = { 
            "content-type":"application/json; charset=utf-8",
            'appKey': self.appKey,
            'appSecret': self.appSecret,
            'authorization': 'Bearer ' + self.accessToken,
            'tr_id':'FHKST03030100', 
            }
        params = {
            'FID_COND_MRKT_DIV_CODE': 'N' , # FID 조건 시장 분류 코드   N: 해외지수, X 환율, I: 국채, S:금선물
            'FID_INPUT_ISCD':'SPX',	# FID 입력 종목코드  PSPX  S&P 500 INDEX    S&P500        SANP501
            'FID_INPUT_DATE_1':ymd_from,	#	FID 입력 날짜1
            'FID_INPUT_DATE_2':ymd_to,	#	FID 입력 날짜2
            'FID_PERIOD_DIV_CODE':'D' # D:일, W:주, M:월, Y:년
        }
        res = requests.get(sendUrl, headers=headers, params=params) 
        json_res = res.json()
        logger.info(f"{ymd_from}~{ymd_to}")
        logger.info(f"{json_res}")   
        return json_res
    #----------------------------------------------------------
    def is_overseas_holiday(self)->bool : # 오늘의 S&P500주가지수가 조회되지 않는다면 휴장일로 간주
        # json_res = self.overseas_chartprice()
        # output2:list = json_res.get("output2")
        # return len(output2) == 0
        result = self.overseas_dailyprice_list("SCHD", count=1)
        logger.info(f"result :: {result}")
        logger.info("xymd : " + result[0].get("xymd"))
        logger.info("today : " + ku.dt_et_now().strftime('%Y%m%d'))
        # print( result[0].get("xymd") == ku.dt_et_now().strftime('%Y%m%d') )
        return result[0].get("xymd") != ku.dt_et_now().strftime('%Y%m%d')
    
    #----------------------------------------------------------
    def overseas_psamount(self)->dict: # 해외주식 매수가능금액조회[v1_해외주식-014]
        self.__check_and_update_token()
        sendUrl = self.url + '/uapi/overseas-stock/v1/trading/inquire-psamount'
        headers = { 
            "content-type":"application/json; charset=utf-8",
            'appKey': self.appKey,
            'appSecret': self.appSecret,
            'authorization': 'Bearer ' + self.accessToken,
            'tr_id':'TTTS3007R',  #     
            }
        params = {
            'CANO': self.acntNo, # 종합계좌번호
            'ACNT_PRDT_CD' : self.acntPrdtCd, # 계좌상품코드
            'OVRS_EXCG_CD' : 'AMEX', # 
            'OVRS_ORD_UNPR' : "23.8", #
            'ITEM_CD' : 'SCHD', #
            
        }
        
        res = requests.get(sendUrl, headers=headers, params=params)    
        json_res = res.json()
        # output.ord_psbl_frcr_amt. 주문가능외화금액.
        # *output.ovrs_ord_psbl_amt. 해외주문가능금액. 한국투자 앱 해외주식 주문화면내 "외화" 인경우 주문가능금액
        # output.frcr_ord_psbl_amt1. 외화주문가능금액1. 한국투자 앱 해외주식 주문화면내 "통합" 인경우 주문가능금액
        
        return json_res
    #----------------------------------------------------------
    def overseas_psamount2(self)->float: # 해외주식 매수가능금액
        # return float(self.overseas_psamount().get("output").get("ovrs_ord_psbl_amt"))
        return float(self.overseas_psamount().get("output").get("frcr_ord_psbl_amt1")) #통합(외화+실시간환전가능액)
    
    #===========================================================================================================================
    def inquire_price(self, symb:str)->dict : # 주식현재가 시세[v1_국내주식-008]
        # stck_prpr	주식 현재가,   prdy_ctrt	전일 대비율, 
        self.__check_and_update_token()
        sendUrl = self.url + '/uapi/domestic-stock/v1/quotations/inquire-price'
        headers = { 
            "content-type":"application/json",
            'appKey': self.appKey,
            'appSecret': self.appSecret,
            'authorization': 'Bearer ' + self.accessToken,
            'tr_id':'FHKST01010100',         
            }
        params = {
            'FID_COND_MRKT_DIV_CODE':"J", # FID 조건 시장 분류 코드, J : 주식
            'FID_INPUT_ISCD':symb, # FID 입력 종목코드        
        }
        res = requests.get(sendUrl, headers=headers, params=params)    
        json_res = res.json()
        return json_res
    #----------------------------------------------------------
    def inquire_price_values(self, symb:str)->dict :
        json_res = self.inquire_price(symb)        
        output:dict = json_res.get('output')
        price = float(output.get("stck_prpr"))
        rate = float(output.get('prdy_ctrt'))
        return {"price":price, "rate":rate}
    #----------------------------------------------------------
    def inquire_etf_price(self, code:str)->dict : # ETF/ETN 현재가[v1_국내주식-068]
        # output.stck_prpr 주식 현재가, output.prdy_ctrt 전일 대비율
        self.__check_and_update_token()
        sendUrl = self.url + '/uapi/etfetn/v1/quotations/inquire-price'
        headers = { 
            "content-type":"application/json",
            'appKey': self.appKey,
            'appSecret': self.appSecret,
            'authorization': 'Bearer ' + self.accessToken,
            'tr_id':'FHPST02400000',         
            }
        params = {
            'fid_input_iscd':code, # FID 입력 종목코드
            'fid_cond_mrkt_div_code':"J", # FID 조건 시장 분류 코드, J : 주식
        }
        res = requests.get(sendUrl, headers=headers, params=params)            
        return res.json()

    
    #----------------------------------------------------------
    def inquire_daily(self, symb:str)->dict: # 국내주식기간별시세(일/주/월/년)[v1_국내주식-016]
        # stck_bsop_date 주식 영업 일자, stck_clpr	주식 종가, acml_vol	누적 거래량
        self.__check_and_update_token()
        sendUrl = self.url + '/uapi/domestic-stock/v1/quotations/inquire-daily-itemchartprice'
        headers = { 
            "content-type":"application/json; charset=utf-8",
            'appKey': self.appKey,
            'appSecret': self.appSecret,
            'authorization': 'Bearer ' + self.accessToken,
            'tr_id':'FHKST03010100',         
            }
        params = {
            'FID_COND_MRKT_DIV_CODE':"J", # 시장 분류 코드  J : 주식, ETF, ETN
            'FID_INPUT_ISCD' : symb, # 종목코드   
            'FID_INPUT_DATE_1': (datetime.datetime.now()-datetime.timedelta(days=32)).strftime("%Y%m%d"), # 입력 날짜 (시작) - 약한달전날짜로
            'FID_INPUT_DATE_2': datetime.datetime.now().strftime("%Y%m%d") , # 입력 날짜 (종료) - 오늘날짜로
            'FID_PERIOD_DIV_CODE' : 'D', # 기간분류코드   D:일봉, W:주봉, M:월봉, Y:년봉
            'FID_ORG_ADJ_PRC' : '0', # 수정주가 원주가 가격 여부  0:수정주가 1:원주가
        }
        res = requests.get(sendUrl, headers=headers, params=params)
        return res.json()        
    #----------------------------------------------------------
    def inquire_daily_list(self, symb:str, count)->list:
        json_res = self.inquire_daily(symb)
        # output2:list[dict] = json_res.get("output2")[:count]
        output2:list = json_res.get("output2")[:count]
        for d in output2:
            d['dt'] = d.get('stck_bsop_date')
            d['price'] = float(d.get('stck_clpr'))
            d['vol'] = float(d.get('acml_vol'))
        return output2
    
    #----------------------------------------------------------
    def inquire_daily_coef_p(self, symb:str, count=15)->float:
        output_list = self.inquire_daily_list(symb, count)
        return ks.price_coef(output_list)
    #----------------------------------------------------------
    def inquire_daily_avg(self, symb:str, count=16)->float:        
        output_list = self.inquire_daily_list(symb, count)
        p_list = [d.get('price') for d in output_list if d.get('dt') != ku.dt_kst_now().strftime('%Y%m%d')] #아직 완료시점이 아닌 오늘데이터는, 평균계산에서 제외한다.
        avg = np.array(p_list).mean()        
        return avg


    #----------------------------------------------------------
    def inquire_minute(self, symb)->dict: # 주식당일분봉조회[v1_국내주식-022]
        # stck_bsop_date 주식 영업 일자, stck_cntg_hour 주식 체결 시간, stck_prpr 주식 현재가	, cntg_vol 체결 거래량
        self.__check_and_update_token()
        sendUrl = self.url + '/uapi/domestic-stock/v1/quotations/inquire-time-itemchartprice'
        headers = { 
            "content-type":"application/json; charset=utf-8",
            'appKey': self.appKey,
            'appSecret': self.appSecret,
            'authorization': 'Bearer ' + self.accessToken,
            'tr_id':'FHKST03010200',
            'custtype': 'P', # 고객 타입	  B : 법인 / P : 개인
            }
        params = {
            'FID_ETC_CLS_CODE':"", # FID 기타 구분 코드
            'FID_COND_MRKT_DIV_CODE':"J", # FID 조건 시장 분류 코드 (J : 주식, ETF, ETN U: 업종)
            'FID_INPUT_ISCD' : symb, # 종목코드   
            'FID_INPUT_HOUR_1' : '', # FID 입력 시간1
            'FID_PW_DATA_INCU_YN' : 'N', # FID 과거 데이터 포함 여부,  N : 당일데이터만 조회, Y : 이후데이터도 조회
        }
        res = requests.get(sendUrl, headers=headers, params=params)    
        return res.json()        
    #----------------------------------------------------------    
    # def inquire_minute_list(self, symb:str, count=23)->list[dict]:
    def inquire_minute_list(self, symb:str, count)->list:
        json_res = self.inquire_minute(symb)
        # output2:list[dict] = json_res.get("output2")[:count]
        output2:list = json_res.get("output2")[:count]
        d:dict
        for d in output2:
            d['dt'] = d.get('stck_bsop_date')+d.get('stck_cntg_hour')
            d['price'] = float(d.get('stck_prpr'))
            d['vol'] = float(d.get('cntg_vol'))
        return output2
    #----------------------------------------------------------
    def inquire_minute_coef_p(self, symb:str, count=28)->float:
        output_list = self.inquire_minute_list(symb, count)
        coef_p = ks.price_coef(output_list)
        return coef_p
    def inquire_minute_coef_p3(self, symb:str, count)->tuple:
        output_list = self.inquire_minute_list(symb, count)
        return ks.price_coef3(output_list)


    #----------------------------------------------------------
    def inquire_ccld(self, dt_from, dt_to, pdno='')->dict: # 주식일별주문체결조회[v1_국내주식-005]
        # ord_dt	주문일자, pdno	상품번호(종목번호(6자리)), tot_ccld_qty	총체결수량, avg_prvs 평균가, ord_tmd 주문시각
        self.__check_and_update_token()
        sendUrl = self.url + '/uapi/domestic-stock/v1/trading/inquire-daily-ccld'
        headers = { 
            "content-type":"application/json",
            'appKey': self.appKey,
            'appSecret': self.appSecret,
            'authorization': 'Bearer ' + self.accessToken,
            'tr_id':'TTTC8001R',   # TTTC8001R : 주식 일별 주문 체결 조회(3개월이내), CTSC9115R : 주식 일별 주문 체결 조회(3개월이전)
            }
        params = {
            'CANO':self.acntNo, # 종합계좌번호
            # 'ACNT_PRDT_CD':self.acntPrdtCd, # 계좌상품코드
            'ACNT_PRDT_CD':self.acntPrdtCd_p, # 계좌상품코드(개인연금)
            'INQR_STRT_DT':dt_from,	#조회시작일자
            'INQR_END_DT':dt_to,	#	조회종료일자
            'SLL_BUY_DVSN_CD':'02',	#	매도매수구분코드, 00:전체, 01:매도, 02:매수
            'INQR_DVSN':'01',	#	조회구분, 00 : 역순,  01 : 정순
            'PDNO':pdno,	#	상품번호 , 종목번호(6자리), 공란:전체 조회
            'CCLD_DVSN':'01',	#	체결구분, 00:전체, 01:체결, 02:미체결
            'ORD_GNO_BRNO':'',	#	주문채번지점번호
            'ODNO':'',	#	주문번호, - 조회기간이 2일 이상인 경우, 공란 입력
            'INQR_DVSN_3':'00',	#	조회구분3, 00:전체,01:현금,02:융자,03:대출,04:대주
            'INQR_DVSN_1':'',	#	조회구분1, 공란:전체,1:ELW,2:프리보드
            'CTX_AREA_FK100':'',	#	연속조회검색조건10
            'CTX_AREA_NK100':'',	#	연속조회키100	
        }
        res = requests.get(sendUrl, headers=headers, params=params)    
        return res.json()        
    #----------------------------------------------------------
    def inquire_ccld_list(self, dt_from, dt_to, pdno='')->list:
        json_res = self.inquire_ccld(dt_from, dt_to, pdno)
        output:list = json_res.get("output1")
        for d in output:
            d['dt'] = d.get('ord_dt')
            d['count'] = float(d.get('tot_ccld_qty'))
            d['price'] = float(d.get('avg_prvs'))
        return output


    #----------------------------------------------------------
    def inquire_balance(self)->dict: # 주식잔고조회[v1_국내주식-006]
        # prvs_rcdl_excc_amt	가수도정산금액(D+2 예수금)
        self.__check_and_update_token()
        sendUrl = self.url + '/uapi/domestic-stock/v1/trading/inquire-balance'
        headers = { 
            "content-type":"application/json",
            'appKey': self.appKey,
            'appSecret': self.appSecret,
            'authorization': 'Bearer ' + self.accessToken,
            'tr_id':'TTTC8434R',   # TTTC8001R : 주식 일별 주문 체결 조회(3개월이내), CTSC9115R : 주식 일별 주문 체결 조회(3개월이전)
            }
        params = {
            'CANO':self.acntNo, # 종합계좌번호
            # 'ACNT_PRDT_CD':self.acntPrdtCd, # 계좌상품코드
            'ACNT_PRDT_CD':self.acntPrdtCd_p, # 계좌상품코드(개인연금)
            'AFHR_FLPR_YN':'N',	#	시간외단일가여부	N : 기본값, Y : 시간외단일가
            'OFL_YN':'',	#	오프라인여부	공란(Default)
            'INQR_DVSN':'02',	#	조회구분	String	Y	2	01 : 대출일별  02 : 종목별
            'UNPR_DVSN':'01',	#	단가구분	String	Y	2	01 : 기본값
            'FUND_STTL_ICLD_YN':'N',	#	펀드결제분포함여부	String	Y	1	N : 포함하지 않음 Y : 포함
            'FNCG_AMT_AUTO_RDPT_YN':'N',	#	융자금액자동상환여부	String	Y	1	N : 기본값
            'PRCS_DVSN':'00',	#	처리구분	String	Y	2	00 : 전일매매포함 01 : 전일매매미포함
            'CTX_AREA_FK100':'',	#	연속조회검색조건10
            'CTX_AREA_NK100':'',	#	연속조회키100	
        }
        res = requests.get(sendUrl, headers=headers, params=params)    
        json_res = res.json()
        return json_res
    
    #----------------------------------------------------------
    def inquire_balance_d2_excc_amt(self) -> float : #D2예수금
        json_res = self.inquire_balance()
        output2:list = json_res.get("output2")
        prvs_rcdl_excc_amt = float(output2[0].get("prvs_rcdl_excc_amt"))
        return prvs_rcdl_excc_amt

    #----------------------------------------------------------
    def order_cash(self, pdno:str, qty=1) -> dict : # 주식주문(현금)[v1_국내주식-001]. 시장가로 주문함
        self.__check_and_update_token()
        sendUrl = self.url + '/uapi/domestic-stock/v1/trading/order-cash'
        headers = { 
            "content-type":"application/json; charset=utf-8",
            'appKey': self.appKey,
            'appSecret': self.appSecret,
            'authorization': 'Bearer ' + self.accessToken,
            'tr_id':'TTTC0802U',  #     TTTC0802U : 주식 현금 매수 주문
            }
        body = {
            'CANO': self.acntNo, # 종합계좌번호
            # 'ACNT_PRDT_CD' : self.acntPrdtCd, # 계좌상품코드
            'ACNT_PRDT_CD' : self.acntPrdtCd_p, # 계좌상품코드
            'PDNO' : pdno, # 종목코드(6자리) 
            'ORD_DVSN' : '01', # 주문구분, 01 : 시장가
            'ORD_QTY' : f'{qty}', # 주문수량
            'ORD_UNPR' : '0', # 주문단가, 지정가 이외의 장전 시간외, 장후 시간외, 시장가 등 모든 주문구분의 경우 1주당 가격을 공란으로 비우지 않음 "0"으로 입력 권고
        }
        res = requests.post(sendUrl, headers=headers, data=json.dumps(body))
        json_res = res.json()
        return json_res
       
    #----------------------------------------------------------
    def korean_holiday(self, ymd=ku.dt_kst_now().strftime("%Y%m%d"))->dict: # 국내휴장일조회[국내주식-040]
        self.__check_and_update_token()
        sendUrl = self.url + '/uapi/domestic-stock/v1/quotations/chk-holiday'
        headers = { 
            "content-type":"application/json; charset=utf-8",
            'appKey': self.appKey,
            'appSecret': self.appSecret,
            'authorization': 'Bearer ' + self.accessToken,
            'tr_id':'CTCA0903R', 
            }
        params = {
            'BASS_DT': ymd , # 기준일자
            'CTX_AREA_NK':'',	#	
            'CTX_AREA_FK':'',	#	
        }
        res = requests.get(sendUrl, headers=headers, params=params)    
        json_res = res.json()
        return json_res
    #----------------------------------------------------------
    def is_korean_holiday(self)->bool:
        json_res = self.korean_holiday()
        output:list = json_res.get('output')
        # opnd_yn 개장여부(N:휴장)
        return len([ d for d in output if d.get('bass_dt') == ku.dt_kst_now().strftime("%Y%m%d") and d.get('opnd_yn') == 'N' ]) == 1
    #----------------------------------------------------------
    def psbl_order(self)->dict: # 매수가능조회[v1_국내주식-007]
        self.__check_and_update_token()
        sendUrl = self.url + '/uapi/domestic-stock/v1/trading/inquire-psbl-order'
        headers = { 
            "content-type":"application/json; charset=utf-8",
            'appKey': self.appKey,
            'appSecret': self.appSecret,
            'authorization': 'Bearer ' + self.accessToken,
            'tr_id':'TTTC8908R', 
            }
        params = {
            'CANO': self.acntNo, # 종합계좌번호
            # 'ACNT_PRDT_CD' : self.acntPrdtCd, # 계좌상품코드
            'ACNT_PRDT_CD' : self.acntPrdtCd_p, # 계좌상품코드
            'PDNO' : "", # 종목코드(6자리)  * PDNO, ORD_UNPR 공란 입력 시, 매수수량 없이 매수금액만 조회됨
            'ORD_UNPR' : "", # 주문단가
            'ORD_DVSN' : "01", # 주문구분 
            'CMA_EVLU_AMT_ICLD_YN' : "N", # CMA평가금액포함여부
            'OVRS_ICLD_YN' : "N", # 해외포함여부
        }
        res = requests.get(sendUrl, headers=headers, params=params)    
        json_res = res.json()
        # output.ord_psbl_cash. 주문가능현금. 예수금으로 계산된 주문가능금액
        # *output.nrcvb_buy_amt. 미수없는매수금액. 미수를 사용하지 않으실 경우 nrcvb_buy_amt(미수없는매수금액)을 확인
        # output.max_buy_amt. 최대매수금액. 미수를 사용하시는 경우 max_buy_amt(최대매수금액)를 확인
        return json_res
    #----------------------------------------------------------
    def psbl_order2(self)->float: # 매수가능(국내)
        return float(self.psbl_order().get("output").get("nrcvb_buy_amt"))
    #=====================================================================================
    def is_holiday(self,nation="US")->bool:
        return self.is_overseas_holiday() if nation=="US" else self.is_korean_holiday()
    #----------------------------------------------------------
    def ps_amt(self, nation="US")-> float:
        return self.overseas_psamount2() if nation=="US" else self.psbl_order2()
    #----------------------------------------------------------

if __name__ == '__main__':
    kc = KisCommon.instance()
    
    print(kc.psbl_order2())



