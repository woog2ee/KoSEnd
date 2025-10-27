from konlpy.tag import Okt, Komoran
from soynlp.hangle import compose, decompose
# Komoran POS Types: https://docs.komoran.kr/firststep/postypes.html

class SentenceInfo():
    def __init__(self, okt, komoran):
        self.okt = okt
        self.komoran = komoran
        
        
    def get_info(self, sent, tail=True, printt=False):
        self.sent = sent        
        self.pos_lst = None
        
        self.endpoint, self.before_endpoint = self.get_endpoint(sent, tail)
        self.ugeun, self.eomi = self.divide_endpoint(self.endpoint)
        
        if printt == True:
            print(f'pos_lst: {self.pos_lst}')
            print(f'endpoint: {self.endpoint}')
            print(f'ugeun, eomi: {self.ugeun, self.eomi}')
            
            
    def get_tail(self, sent):
        sent = sent.split(' ')
        sent = ' '.join(sent[-5:])
        return sent
    
    
    def get_endpoint(self, sent, tail=True, printt=False):
        if tail:
            sent = self.get_tail(sent)
            
        pos_lst = self.komoran.pos(sent)
        self.pos_lst = pos_lst
         
        pos_lst.reverse()

        endpoint = []
        life = 0
        for i in range(len(pos_lst)):
            pair = pos_lst[i]
            token, pos = pair[0], pair[1]

            # ('점', 'NNB'), ('에서', 'JKB'), ('다', 'JX')
            if i == 0 and pos == 'JX':
                life += 1
            # ('문의', 'NNG'), ('하면 된다', 'NNP')
            if i == 0 and pos == 'NNP':
                endpoint = [pair]
                before_endpoint = pos_lst[i+1][0]
                break

            # 'S': 기호
            if pos[0] == 'S' and life == 0:
                before_endpoint = token
                break
            # 'J': 관계언
            if pos[0] == 'J' and life == 0:
                before_endpoint = token
                break
            # 'N': 체언
            if pos[0] == 'N' and life == 0:
                before_endpoint = token
                break
            # (구글폼)을 올렸다
            if pos == 'ETM' and life == 0:
                before_endpoint = token
                break

            endpoint.append(pair)

            if pos[0] == 'J' and pair in endpoint and i > 0:
                life -= 1

        endpoint.reverse()
        return endpoint, before_endpoint
    
    
    def divide_endpoint(self, endpoint):
        eomi_flag = False
        ugeun, eomi = [], []
        for pair in endpoint:
            token, pos = pair[0], pair[1]

            if 'E' not in pos and not eomi_flag:
                ugeun.append(token)
            if 'E' in pos:
                eomi_flag = True
            if eomi_flag:
                eomi.append(token)

        ugeun = ''.join(ugeun)
        eomi = ''.join(eomi)

        # [('함께', 'MAG'), ('다', 'MAG')]
        if len(eomi) == 0:
            eomi = ugeun[-1]
            ugeun = ugeun[:-1]

            # [('하면 된다', 'NNP')]
            if decompose(ugeun[-1])[2] == 'ㄴ':
                last_char = compose(decompose(ugeun[-1])[0], decompose(ugeun[-1])[1], ' ')
                ugeun = ugeun[:-1]
                ugeun += last_char
        return ugeun, eomi