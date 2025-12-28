

# pip install pycryptodome pycryptodomex
import atexit
import requests, json, asyncio, websockets
from Crypto.Cipher import AES
from Crypto.Util.Padding import unpad
from base64 import b64decode
import traceback
import time

import kis_util as ku
from kis_common import KisCommon
import my_telegram
from mongodb import MongoDb

logger = ku.getLogger("rec", fn="kis_rec.log")

class Rec :
    post_msg_when_conclude = True # 체결완료된 경우, 로그와 문자보내기
    def __init__(self, pdata:str):
        parr = pdata.split("^")
        
        if len(parr) == 24:
            self.account = parr[1] # 계좌번호
            self.order_number = parr[2] # 주문번호
            self.medo_mesu_gubun = parr[4] # 매도매수구분
            self.code = parr[7] # 주식 단축 종목코드
            self.quantity = int(parr[8]) # 체결 수량
            self.uprice = int(parr[9]) / 10000 # 체결단가
            self.conclude_hms = parr[10] # 체결시간
            self.conclude_gubun = parr[12] # 체결여부
            self.name = parr[17] # 체결종목명
        
        elif len(parr) == 26 : # 국내주식 2025.3.4
            self.account = parr[1] # 계좌번호
            self.order_number = parr[2] # 주문번호
            self.medo_mesu_gubun = parr[4] # 매도매수구분
            self.code = parr[8] # 주식 단축 종목코드
            self.quantity = int(parr[9]) # 체결 수량
            self.uprice = int(parr[10]) # 체결단가
            self.conclude_hms = parr[11] # 체결시간
            self.conclude_gubun = parr[13] # 체결여부
            self.name = parr[24] # 체결종목명
        else :
            raise Exception(f"갯수확인 필요. 24개(해외) 또는 26개(국내)가 아님({len(parr)}개). {parr}")
        if Rec.post_msg_when_conclude == True and self.conclude_gubun == "2" :
            self.send_msg()

    def send_msg(self):
        msg = f"체결완료 {self.quantity}건 [{self.account}, {self.name}, {self.uprice:,}]"
        logger.info(msg)
        MongoDb.dblog(msg)
        try : my_telegram.send(msg)
        except : traceback.print_exc()


def request_approval_key():
    
    headers = { "content-type":"application/json; utf-8" }
    
    body = {"grant_type":"client_credentials",
            "appkey":KisCommon.instance().appKey, 
            "secretkey":KisCommon.instance().appSecret}

    sendUrl = KisCommon.instance().url + '/oauth2/Approval'
    res = requests.post(sendUrl, headers=headers, data=json.dumps(body))
    json_data = res.json()
    logger.info(f"request_approval_key result : {json_data}")
    
    return json_data['approval_key']

async def receive():    
    
    url = 'ws://ops.koreainvestment.com:21000' # 실전투자계좌    
    approval_key = request_approval_key()
    # 해외주식 실시간체결통보[실시간-009]
    senddata =  f'''{{"header":{{"approval_key": "{approval_key}","custtype":"P","tr_type":"1","content-type":"utf-8"}},"body":{{"input":{{"tr_id":"H0GSCNI0","tr_key":"babydok"}}}}}}'''
    # 국내주식 실시간체결통보[실시간-005]
    senddata2 = f'''{{"header":{{"approval_key": "{approval_key}","custtype":"P","tr_type":"1","content-type":"utf-8"}},"body":{{"input":{{"tr_id":"H0STCNI0","tr_key":"babydok"}}}}}}'''
    async with websockets.connect(url, ping_interval=None) as ws_app:
        await ws_app.send(senddata)
        await asyncio.sleep(0.5)
        await ws_app.send(senddata2)
        await asyncio.sleep(0.5)
        while True:
            data = await ws_app.recv()
            
            if data[0] == '0':
                pass
            elif data[0] == '1':
                logger.info(data)
                try :
                    recvstr = data.split('|')
                    data2 = recvstr[3]
                    cipher = AES.new(aes_key.encode('utf-8'), AES.MODE_CBC, aes_iv.encode('utf-8'))
                    ptext = bytes.decode(unpad(cipher.decrypt(b64decode(data2)), AES.block_size))
                    logger.info(ptext)
                    rec1 = Rec(ptext)
                    logger.info(f"result : {rec1.__dict__}")
                except Exception as ee:
                    logger.error(ee, exc_info=True)


            else :
                
                jsonObject = json.loads(data)
                
                trid = jsonObject["header"]["tr_id"]
                if trid == "PINGPONG":
                    await ws_app.pong(data)
                else:
                    try :
                        aes_key:str = jsonObject["body"]["output"]["key"]
                        aes_iv:str = jsonObject["body"]["output"]["iv"]
                    except Exception as e1:
                        logger.error(e1, exc_info=True)


def say_goodbye():
    logger.info("bye.")
    MongoDb.dblog("KIS REC 종료됨")

if __name__ == '__main__':
    
    logger.info("start")
    atexit.register(say_goodbye)
    try :my_telegram.send(f"KIS REC를 실행합니다.")
    except : traceback.print_exc()
    err_queue = [] # 연속 에러 
    for i in range(1,10000) :
        logger.info(f"KIS REC를 {i}번째 실행합니다.")
        
        try :
            loop = asyncio.get_event_loop()     # 이벤트 루프를 얻음
            loop.run_until_complete(receive())    # hello가 끝날 때까지 기다림
            loop.close()                        # 이벤트 루프를 닫음
        except Exception as e :
            logger.error("KIS REC 에서 오류 발생하여 loop 종료", exc_info=True)
            err_queue = err_queue[-3:]
            err_queue.append(time.time())
            if len(err_queue) == 4 and err_queue[-1] - err_queue[0] < 120 : 
                logger.error("120초내에 4번의 에러가 발생했으므로 15분간 대기 후 재연결시도합니다.")
                MongoDb.dblog("120초내에 4번의 에러가 발생했으므로 15분간 대기 후 재연결시도합니다.")
                try :my_telegram.send("120초내에 4번의 에러가 발생했으므로 15분간 대기 후 재연결시도합니다.")
                except : traceback.print_exc()
                time.sleep(15*60) # 120초내에 6번의 에러가 발생했다면 15분간 슬립.
            else :
                logger.error("에러발생으로 21초 대기 후 재연결시도합니다.") 
                time.sleep(21) # 21초후 재연결시도
    
    


