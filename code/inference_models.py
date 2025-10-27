import os
import time
import argparse
import traceback
import pandas as pd
import torch
import ast
from transformers import AutoTokenizer
from vllm import LLM, SamplingParams
from tqdm import tqdm


def get_llama_message(system_prompt, user_prompt):  # for llama
    messages = [{'role': 'system', 'content': system_prompt},
                {'role': 'user', 'content': user_prompt}]
    return messages
def get_gemma_message(system_prompt, user_prompt):  # for gemma, mistral, phi
    messages = [{'role': 'user', 'content': system_prompt + ' ' + user_prompt}]
    return messages


if __name__ == '__main__':
    tqdm.pandas()
    os.environ["TOKENIZERS_PARALLELISM"] = "false"
    os.environ['CUDA_LAUNCH_BLOCKING'] = '1'

    parser = argparse.ArgumentParser()
    parser.add_argument('--data_path', type=str, default='/home/seunguk/KUDas/materials/KUTa1_prompts+/')
    parser.add_argument('--cache_dir', type=str, default="/nas_homes/seunguk/hf_llm/models")
    parser.add_argument('--model_name', type=str, default='llama3.1-8B')
    parser.add_argument('--temperature', type=float, default=0)
    parser.add_argument('--max_tokens', type=int, default=1024)
    parser.add_argument('--max_model_len', type=int, default=1024)
    parser.add_argument('--max_num_batched_tokens', type=int, default=1024)
    parser.add_argument('--gpu_memory_utilization', type=float, default=0.95)  # 0.95
    parser.add_argument('--tensor_parallel_size', type=int, default=2)  ###
    parser.add_argument('--save_path', type=str, default="/home/seunguk/KUDas/results_KUTa1/results+/")

    parser.add_argument('--isTest', type=str, default='False', choices=['True','False'])

    parser.add_argument('--annoCnt', type=int, default=1000, choices=[600,800,1000])
    parser.add_argument('--stype', type=str, default='plain', choices=['plain','command'])
    parser.add_argument('--diff', type=str, default='easy', choices=['easy','intermediate','hard'])
    parser.add_argument('--cyclic', type=str, default='0', choices=['0','1','2'])
    args = parser.parse_args()

    print(' * arguments')
    print(args.isTest)
    print(args.stype, args.diff, args.cyclic, '\n')

    # load prompts
    prompts = pd.read_csv(args.data_path+f'prompts+_{args.stype}_{args.diff}.csv', encoding='utf-8-sig')
    if args.isTest == 'True':
        prompts = prompts[:5]
    print(' * prompts loaded\n')


    # load LLM and its tokenizer
    sampling_params = SamplingParams(temperature=args.temperature,
                                     max_tokens=args.max_tokens)

    if args.model_name == 'llama3.1-8B':
        model_name = 'meta-llama/Meta-Llama-3.1-8B-Instruct'
    elif args.model_name == 'llama3-8B':
        model_name = 'meta-llama/Meta-Llama-3-8B-Instruct'
    elif args.model_name == 'llama3ko-8B':
        model_name = 'beomi/Llama-3-Open-Ko-8B-Instruct-preview'
    elif args.model_name == 'gemma2-2B':
        model_name = 'google/gemma-2-2b-it'
    elif args.model_name == 'gemma2-9B':
        model_name = 'google/gemma-2-9b-it'
    elif args.model_name == 'KULLM3-10.7B':
        model_name = 'nlpai-lab/KULLM3'
    elif args.model_name == 'koalpaca-12.8B':
        model_name = 'beomi/KoAlpaca-Polyglot-12.8B'
    elif args.model_name == 'koalpaca-5.8B':
        model_name = 'beomi/KoAlpaca-Polyglot-5.8B'
    elif args.model_name == 'exaone3-7.8B': 
        #model_name = 'LGAI-EXAONE/EXAONE-3.0-7.8B-Instruct'
        model_name = 'maywell/EXAONE-3.0-7.8B-Instruct-Llamafied'
    elif args.model_name == 'qwen2-7B':
        model_name = 'Qwen/Qwen2-7B-Instruct'
    elif args.model_name == 'qwen2-1.5B':
        model_name = 'Qwen/Qwen2-1.5B-Instruct'
    elif args.model_name == 'openchat3.6-8B':
        model_name = 'openchat/openchat-3.6-8b-20240522'
    elif args.model_name == 'synatra-7B':
        model_name = 'maywell/Synatra-7B-v0.3-dpo'

    llm = LLM(model=model_name,
              download_dir=args.cache_dir,
              dtype='bfloat16',
              max_model_len=args.max_model_len,
              max_num_batched_tokens=args.max_num_batched_tokens,
              gpu_memory_utilization=args.gpu_memory_utilization,
              tensor_parallel_size=args.tensor_parallel_size)
    tokenizer = AutoTokenizer.from_pretrained(model_name, cache_dir=args.cache_dir)
    print(' * LLM and its tokenizer loaded\n')


    # get prompts
    system_prompts = prompts['kuta1_system_prompt'].tolist()
    cyclic = args.cyclic if args.cyclic in ['1','2'] else ''
    user_prompts = prompts[f'kuta1_user_prompt{cyclic}'].tolist()

    prompt_lst = []
    for i in range(len(prompts)):

        if 'llama' in args.model_name or 'alpaca' in args.model_name or\
            'exaone' in args.model_name or 'qwen' in args.model_name or\
            'KULLM' in args.model_name:
            message = get_llama_message(system_prompts[i], user_prompts[i])
     
        elif 'gemma' in args.model_name or 'openchat' in args.model_name or\
              'synatra' in args.model_name:
            message = get_gemma_message(system_prompts[i], user_prompts[i])
       
        message = tokenizer.apply_chat_template(message, tokenize=False,
                                                add_generation_prompt=True)
        prompt_lst.append(message)
    print(' * prompt_lst was constructed\n')

    print(f' * prompt example')
    print(f' {prompt_lst[0]}\n\n')


    # inference with vllm
    outputs = llm.generate(prompt_lst, sampling_params)
    contents = [output.outputs[0].text for output in outputs]
    print(' * inference ended\n')


    # save results
    savename = f'{args.model_name}_{args.stype}_{args.diff}_{args.cyclic}'
    if args.isTest == 'True':
        savename += '_test'
    prompts[f'kuta1_result{cyclic}'] = contents
    prompts.to_csv(args.save_path+savename+'.csv', encoding='utf-8-sig', index=False)
    print(' * KUTa1 was successfully ended\n')