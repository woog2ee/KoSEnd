import re
from soynlp.hangle import compose, decompose

class Expander():
    def __init__(self):
        self.sent = None
        self.sentence_info = None
        
        self.words = None
        
        self.plain_ends = None
        self.plain_sents = None
        
        self.question_ends = None
        self.question_sents = None
        
        self.command_ends = None
        self.command_sents = None
        
        
        
    def get_expanded(self, sent, sentence_info, etype='P'):
        self.sent = sent
        self.sentence_info = sentence_info
        
        if 'P' in etype:
            self.plain_ends = self.expand_plain_end()
            self.plain_sents = self.expand_sent(self.plain_ends)
            # plain_ends = [['하다','하는다','한다'], ['하구나','하는구나'], ...]
            # plain_sents = [['그가 숙제를 하다','그가 숙제를 하는다','그가 숙제를 한다'], ['그가 숙제를 하구나','그가 숙제를 하는구나'], ...]
        
        if 'Q' in etype:
            self.question_ends = self.expand_question_end()
            self.question_sents = self.expand_sent(self.question_ends)
        
        if 'C' in etype:
            self.command_ends = self.expand_command_end()
            self.command_sents = self.expand_sent(self.command_ends)
        
        return self.plain_sents, self.question_sents, self.command_sents
        
        
    def find_span(self, sent, pattern):
        #return re.search(pattern, text).span()
        
        #found = re.search(f'({pattern})', sent[::-1])
        #return (-found.end(), -found.start())
        
        matches = re.finditer(pattern, sent)
        span_ends = []
        for match in matches:
            span_ends.append(match.end())
        return max(span_ends)
        
        
    def expand_sent(self, ends):
        si = self.sentence_info
        
        #span = self.find_span(si.sent, si.before_endpoint)
        end = self.find_span(si.sent, si.before_endpoint)
        #words = si.sent[:span[1]]
        words = si.sent[:end]
        self.words = words
        #if si.sent[span[1]] == ' ':
        if si.sent[end] == ' ':
            blank = True
            self.words = words + ' ' 
        else:
            blank = False
            self.words = words


        sents = []
        for i in range(len(ends)):
            cur_sents = []
            for j in range(len(ends[i])):
                if blank:
                    sent = words + ' ' + ends[i][j]
                else:
                    sent = words + ends[i][j]
                cur_sents.append(sent)
                
            cur_sents = list(set(cur_sents))
            sents.append(cur_sents)
        return sents
#         else:
#             return None
        
    
        
    def add(self, a, b):
        # a = '@하'
        # b = 'ㄴ다#'
        
        a_front, a_back = a[:-1], a[-1]
        b_front, b_back = b[0], b[1:]
        # a_front, a_back = ('@', '하')
        # b_front, b_back = ('ㄴ', '다#')
        
        decomposed_a_back, decomposed_b_front = list(decompose(a_back)), list(decompose(b_front))
        decomposed_all = decomposed_a_back + decomposed_b_front
        
        # decomposed_all = ['ㅎ', 'ㅏ', ' ', 'ㄴ', ' ', ' ']
        if decomposed_all.count(' ') == 3:
            decomposed_a_back[2] = b_front
            # decompoed_a_back = ['ㅎ', 'ㅏ', 'ㄴ']
            
            changed_a_back = compose(decomposed_a_back[0], decomposed_a_back[1], decomposed_a_back[2])
            # changed_a_back = '한'
            
            added = a_front + changed_a_back + b_back
            return added.strip()
        
        # decomposed_all = ['ㄴ', 'ㅗ', 'ㅍ', 'ㄴ', ' ', ' ']
        elif decomposed_all[2] != ' ' and decomposed_all[4] == ' ' and decomposed_all[5] == ' ':
            added = a + b_back
            return added
            
        else:
            added = a + b
            return added
        
    
    
    def add_all(self, ugeun, eomi_all):
        result = []
        for eomi in eomi_all:
            try:
                added = self.add(ugeun, eomi)
                result.append(added)
            except:
                print(f'error ugeun+eomi: {ugeun, eomi}')
        return result
        
        
        
    def expand_plain_end(self):
        si = self.sentence_info
        plain_ends = []
        
        # -다/-는다-/-ㄴ다
        result = self.add_all(si.ugeun, ['다', '는다', 'ㄴ다'])
        plain_ends.append(result)

        # -구나/-는구나
        result = self.add_all(si.ugeun, ['구나', '는구나'])
        plain_ends.append(result)
        
        # -군/-는군
        result = self.add_all(si.ugeun, ['군', '는군'])
        plain_ends.append(result)
        
        # -네
        result = self.add_all(si.ugeun, ['네'])
        plain_ends.append(result)
        
        # -으마/-마
        result = self.add_all(si.ugeun, ['으마', '마'])
        plain_ends.append(result)
        
        # -을걸/-ㄹ걸
        result = self.add_all(si.ugeun, ['을걸', 'ㄹ걸'])
        plain_ends.append(result)
        
        # -을게/ㄹ게, -을래/-래
        result = self.add_all(si.ugeun, ['을게', 'ㄹ게', '을래', '래'])
        plain_ends.append(result)

        # -을라/-ㄹ라
        result = self.add_all(si.ugeun, ['을라', 'ㄹ라'])
        plain_ends.append(result)
        
        # -는단다/-ㄴ단다/-단다/-란다
        result = self.add_all(si.ugeun, ['는단다', 'ㄴ단다', '단다', '란다'])
        plain_ends.append(result)
        return plain_ends
    
    
    
    def expand_question_end(self):
        si = self.sentence_info
        question_ends = []
        
        # -으냐/-냐/-느냐, -으니/-니
        result = self.add_all(si.ugeun, ['으냐', '냐', '느냐', '으니', '니'])
        question_ends.append(result)
        
        # -을까/-ㄹ까
        result = self.add_all(si.ugeun, ['을까', 'ㄹ까'])
        question_ends.append(result)
        
        # -련
        result = self.add_all(si.ugeun, ['련'])
        question_ends.append(result)
        
        # -으랴/-랴, -을쏘냐/-ㄹ쏘냐
        result = self.add_all(si.ugeun, ['으랴', '랴', '을쏘냐', 'ㄹ쏘냐'])
        question_ends.append(result)
        
        # -대, -담
        result = self.add_all(si.ugeun, ['대', '담'])
        question_ends.append(result)
        return question_ends
    
    
    
    def expand_command_end(self):
        si = self.sentence_info
        command_ends = []
        
        # -아라/-어라/-여라
        result = self.add_all(si.ugeun, ['아라', '어라', '여라'])
        command_ends.append(result)
        
        # -으려무나/려무나, -으렴/렴
        result = self.add_all(si.ugeun, ['으려무나', '려무나', '으렴', '렴'])
        command_ends.append(result)
        
        # -소서
        result = self.add_all(si.ugeun, ['소서'])
        command_ends.append(result)
        
        # -어
        result = self.add_all(si.ugeun, ['어'])
        command_ends.append(result)
        
        # -아
        result = self.add_all(si.ugeun, ['아'])
        command_ends.append(result)
        
        # -지
        result = self.add_all(si.ugeun, ['지'])
        command_ends.append(result)
        return command_ends