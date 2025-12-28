import numpy as np
import itertools

def linear_regression_coef(y:list):
    x = np.arange(len(y))
    meanx = np.mean(x)
    meany = np.mean(y)
    coef = np.dot(x-meanx,y-meany) / sum( (x-meanx)**2 ) # cov(x,y) / var(x)
    return coef

def cc(y:list): # Correlation Coefficient
    x = np.arange(len(y))
    meanx = np.mean(x)
    meany = np.mean(y)
    coef = np.dot(x-meanx,y-meany) / ( np.sqrt( sum( (x-meanx)**2 ) ) * np.sqrt(sum(  (y-meany)**2  )) ) # cov(x,y) / std(x)*std(y)
    return coef


def price_coef(l:list) : # 회귀분석후 계수 리턴.
    l.sort(key=lambda x: x.get('dt'), reverse=False)

    ll = [ d.get('price') for d in l ] 
    lrc = linear_regression_coef(ll)
    ll_avg = np.array(ll).mean()
    lrcp = lrc/ll_avg * 100
    return lrcp


def price_coef3(l:list) -> tuple : # 3개의 회귀분석
    ll1 = l[:int(len(l)/5*3)] # 0 ~ 3/5*len
    ll2 = l[int(len(l)/5*2):] # 2/5*len ~ len
    coef_p0 = price_coef(l)
    coef_p1 = price_coef(ll1)
    coef_p2 = price_coef(ll2)
    return (coef_p0,coef_p1,coef_p2)

def combinate_prob_one(arr, com_count) :
        arr_complement = [1-x for x in arr] # 모두 뽑지 않는다.
        comlist = itertools.combinations( range(len(arr))  , com_count)
        sum = 0
        for list1 in comlist :
            
            arr1 = arr_complement.copy()
            for x in list1:
                arr1[x] = 1-arr1[x] # list1에 있는 것만 뽑고, 나머지는 뽑지 않는다.
            sum += np.prod(arr1)
        return sum 


def hit_count_stat(arr:list) -> dict : # arr=확률array,  1개이상 매수확율, 2개이상 매수확률, 3개이상 매수확률
    prob_arr = []
    for i in range(len(arr)):
        com_count = i+1
        p1 = combinate_prob_one(arr, com_count)
        prob_arr.append(p1)
    print( prob_arr )
    return {'hit1': round(sum(prob_arr),4),'hit2': round(sum(prob_arr[1:]),4),'hit3':round(sum(prob_arr[2:]),4) }

if __name__ == '__main__':

    arr = [{'dt':'11','price':30},{'dt':'12','price':5000},{'dt':'13','price':19000}]
    print(price_coef(arr))