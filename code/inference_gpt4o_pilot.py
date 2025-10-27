from openai import OpenAI
import ast
import time
import argparse
import traceback
import pandas as pd
from tqdm import tqdm


def get_ast(item):
    return ast.literal_eval(item)

def get_all_sents_labels_bogi(df, idx):
    plain_sents = df.loc[idx]['plain_sents']
    command_sents = df.loc[idx]['command_sents']
    all_sents = plain_sents + command_sents
    
    plain_labels = df.loc[idx]['plain_labels']
    command_labels = df.loc[idx]['command_labels']
    all_labels = plain_labels + command_labels
    
    assert len(all_sents) == len(all_labels) == 15
    return all_sents, all_labels

def lst2bogi(lst):
    bogi = ''
    alphabet = ['A','B','C','D','E','F','G']
    for i in range(len(lst)):
        bogi += alphabet[i] + ': '
        bogi += lst[i] + ' '
    return bogi.strip()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('df_dir', type=str, default='./')
    parser.add_argument('save_dir', type=str, default='./')
    parser.add_argument('patient_cnt', type=int, default=3)
    parser.add_argument('difficulty', type=str, choices=['easy','intermediate','hard'])
    args = parser.parse_args()
    
    
    if args.difficulty == 'easy':
        df = pd.read_csv(args.df_dir+f'KUDa_{args.difficulty}_PC.csv', encoding='utf-8-sig')
    elif args.difficulty in ['intermediate', 'hard']:
        df = pd.read_csv(args.df_dir+f'KUDa_{args.difficulty}_PC_.csv', encoding='utf-8-sig')
    df['plain_sents'] = df['plain_sents'].apply(get_ast)
    df['plain_labels'] = df['plain_labels'].apply(get_ast)
    df['command_sents'] = df['command_sents'].apply(get_ast)
    df['command_labels'] = df['command_labels'].apply(get_ast)
    
    
    final_answer_lst, final_pt_lst, final_ct_lst = [], [], []
    for i in range(20):
        all_sents, all_labels = get_all_sents_labels(df, i)
        all_sents = [lst2bogi(sents) for sents in all_sents]
        all_labels = [lst2bogi(labels) for labels in all_labels]
        
        answer_lst, pt_lst, ct_lst = [], [], []
        for sents, labels in tqdm(zip(all_sents, all_labels), total=len(all_sents)):
            
            system1 = '당신은 한국어에 유능한 사람입니다.'
            system2 = '당신의 업무는 종결 어미의 쓰임이 자연스러운 문장과 그에 부합하는 쓰임을 고르는 것입니다.'

            user1 = '주어진 한국어 문장들 중 종결 어미의 쓰임이 자연스러운 문장을 골라 알파벳으로 답하세요.'
            user2 = '자연스러운 문장은 하나도 없을 수도 있고, 여러 개일 수도 있습니다.'
            user3 = f'보기: {sents}'
            user4 = '정답: '

            user4 = '주어진 문장 쓰임 중 앞서 고른 문장에 제일 부합하는 것을 골라 알파벳으로 답하세요.'
            user5 = '부합하는 쓰임은 하나일 수도 있고, 여러 개일 수도 있습니다.'
            user6 = f'보기: {labels}'
            user7 = '정답: '
            
            patient = 0
            while True:
                if patient == args.patient_cnt:
                    answer = f'error: {sents}'
                    prompt_tokens = 0
                    completion_tokens = 0
                    break
                    
                try:
                    response = client.chat.completions.create(
                        model='gpt-4o',
                        messages=[
                            {'role': 'system', 'content': system1},
                            {'role': 'system', 'content': system2},
                            {'role': 'user', 'content': user1},
                            {'role': 'user', 'content': user2},
                            {'role': 'user', 'content': user3},
                            {'role': 'user', 'content': user4},
                            {'role': 'user', 'content': user5},
                            {'role': 'user', 'content': user6},
                            {'role': 'user', 'content': user7},
                        ],
                        max_tokens=100,
                        temperature=0)

                    answer = response.choices[0].message.content
                    prompt_tokens = response.usage.prompt_tokens
                    completion_tokens = response.usage.completion_tokens
                    break
                except:
                    patient += 1
            
            answer_lst.append(answer)
            pt_lst.append(prompt_tokens)
            ct_lst.append(completion_tokens)
        final_answer_lst.append(answer_lst)
        final_pt_lst.append(pt_lst)
        final_ct_lst.append(ct_lst)
    
    
    df_pilot = pd.DataFrame({'answer': final_answer_lst,
                             'prompt token': final_pt_lst, 'completion token': final_ct_lst})
    df_pilot.to_csv(args.save_dir+f'pilot_{args.difficulty}.csv', encoding='utf-8-sig', index=False)