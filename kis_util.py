
import os, configparser
import datetime
from pytz import timezone
import logging,logging.handlers 
from pathlib import Path
import time

def getLogger(name="kis",fn="kis.log"):
    log_fn = f'/home/opc/{fn}'
    if os.name == 'nt': 
        log_fn='c:/work/_log/kis.log'
        Path("c:/work/_log").mkdir(parents=True, exist_ok=True)
    
    __logger = logging.getLogger(name)

    if not __logger.handlers:
        sh = logging.StreamHandler()
        sh.setFormatter( logging.Formatter(fmt='[%(asctime)s,%(module)s,%(funcName)s,%(levelname)s] %(message)s',datefmt='%Y-%m-%d %H:%M:%S') )
        fh = logging.handlers.RotatingFileHandler(log_fn ,maxBytes=10*1000*1000,backupCount=5)
        fh.setFormatter( logging.Formatter(fmt='[%(asctime)s.%(msecs)03d,%(module)s,%(funcName)s,%(levelname)s] %(message)s',datefmt='%Y-%m-%d %H:%M:%S') )
        __logger.addHandler(sh)
        __logger.addHandler(fh)
        __logger.setLevel(level=logging.INFO)
        
    return __logger

logger = getLogger("util")

__properties_file_path = os.path.join(os.path.dirname(__file__),'kis.properties')
__p = configparser.ConfigParser()

def read_properties():
    __p.read(__properties_file_path,encoding="utf-8")
    return __p

def read_property(s, k): # (section, key)
    __p.read(__properties_file_path,encoding="utf-8")
    print('read_property',s,k)
    try:
        value = __p[s][k]
    except:
        value = ''
    return value

def read_section(s): # (section)
     __p.read(__properties_file_path,encoding="utf-8")
     sess = __p[s]
     return sess

def write_property(s, k, v) : # (section, key, value)
    __p.read(__properties_file_path,encoding="utf-8")
    __p[s][k] = str(v)
    with open(__properties_file_path, "w", encoding="utf-8") as fp: __p.write(fp)

def dt_est_now(): # 미동부표준시(겨울시간:서머타임미적용)
    return datetime.datetime.now(tz=timezone('EST'))

def dt_et_now(): # 미동부시(서버타임적용)
    return datetime.datetime.now(tz=timezone('US/Eastern'))

def dt_kst_now(): # 한국표준시
    return datetime.datetime.now(tz=timezone('Asia/Seoul'))

def sleep_until(hm:str, dt_now = dt_et_now):
    time.sleep(1.2)
    logger.info(f"sleep({dt_now.__name__}) until {hm}. now : {dt_now()}")
    start = dt_now()
    while True:
        if dt_now().strftime('%H%M') == hm : break
        if (dt_now() - start).days >= 1 : 
            logger.info(f"sleep_to 함수 실행이 24시간을 넘겼으므로 break함.")
            break
        time.sleep(50)

def sleep_until_est(hm:str): # 00:00 hour:minute
    logger.info(f"sleep(est) until {hm}. now : {dt_et_now()}")
    start = dt_et_now()
    while True:
        if dt_et_now().strftime('%H%M') == hm : break
        if (dt_et_now() - start).days >= 1 : 
            logger.info(f"sleep_to 함수 실행이 24시간을 넘겼으므로 break함.")
            break
        time.sleep(50)

def sleep_until_kst(hm:str) : # 00:00 hour:minute
    logger.info(f"sleep(kst) until {hm}. now : {dt_kst_now()}")
    start = dt_kst_now()
    while True:
        if dt_kst_now().strftime('%H%M') == hm : break
        if (dt_kst_now() - start).days >= 1 : 
            logger.info(f"sleep_to 함수 실행이 24시간을 넘겼으므로 break함.")
            break
        time.sleep(50)


if __name__ == '__main__':
    # sleep_until("12:59", dt_kst_now)
    # n = read_property('476030','name')
    # print(n)
    print(dt_et_now())