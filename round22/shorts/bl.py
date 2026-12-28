from r22lib import *
class Balls(Log):
    def __init__(l,n):
        super().__init__(f'balls_{n}'); d=l.d; N=l.N=d['balls']; l.b=ned(np.array(d['b'],float).reshape(l.n,N,3)); l.lv=np.frombuffer(d['live'].encode(),np.uint8).reshape(l.n,N)-48
        l.a=np.array([np.argmax(l.lv[:,i]>0) for i in range(N)])
