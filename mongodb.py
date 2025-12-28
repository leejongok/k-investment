import threading, sys
import pymongo, datetime, traceback


def readmongodburl():
    import configparser,os
    properties_file_path = 'c:/work/mongo.properties'
    if not os.path.isfile(properties_file_path):  properties_file_path =  os.path.join(os.path.dirname(__file__),'mongo.properties')
    p = configparser.ConfigParser()
    p.read(properties_file_path)
    url = p['default']['url']
    return url

class MongoDb:
    __db_instance = None
    #------------------------------------------------------------------------
    @staticmethod
    def defaultClient():
        if MongoDb.__db_instance == None:
            
            url = readmongodburl()
            myclient = pymongo.MongoClient(url)
            MongoDb.__db_instance =  myclient["trade"]
        return MongoDb.__db_instance
    #-----------------------------------------------------------------------
    @staticmethod
    def dblog(logmsg:str):
        t1 = threading.Thread(  target=MongoDb.dblog0, args=( logmsg, )  )
        t1.start()

    @staticmethod
    def dblog0(logmsg:str):
        try:     
            mydb = MongoDb.defaultClient()
            now_dt = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')       
            mycol = mydb["logs"]

            mydict = {
                "num" : int(datetime.datetime.now().timestamp()*1000000),
                "dt" : now_dt,
                "logmsg" : f'''[KIS]{logmsg}'''
            }
            x = mycol.insert_one(mydict)
            #print(x)
        except Exception:
            traceback.print_exc()