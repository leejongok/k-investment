import requests
from urllib import parse
import configparser, os

def readtoken():
    properties_file_path = 'c:/work/telegram.properties'
    if not os.path.isfile(properties_file_path):  properties_file_path =  os.path.join(os.path.dirname(__file__),'telegram.properties')
    p = configparser.ConfigParser()
    p.read(properties_file_path)
    tk = p['default']['token']
    return tk

def send(t:str)->tuple:
    url = f"https://api.telegram.org/bot{readtoken()}/sendMessage"
    payload = {
        "text": t,
        "parse_mode": "HTML",
        "disable_web_page_preview": False,
        "disable_notification": False,
        "reply_to_message_id": None,
        "chat_id": "5741819148"
    }
    headers = {
        "accept": "application/json",
        "User-Agent": "Telegram Bot SDK - (https://github.com/irazasyed/telegram-bot-sdk)",
        "content-type": "application/json"
    }
    response = requests.post(url, json=payload, headers=headers)
    return (response.status_code, response.text)

if __name__ == '__main__':
    import os
    print( send(f"{os.path.basename(__file__)}. <u>전송</u>\nTest\n01.") )
