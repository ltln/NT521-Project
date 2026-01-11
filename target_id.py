import subprocess
import re
import os
import sys
import time
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

def print_progress(done, total):
    bar_len = 40
    filled = int(bar_len * done / total)
    bar = "█" * filled + "-" * (bar_len - filled)
    print(f"\r[{bar}] {done}/{total} ({(done/total)*100:.2f}%)", end="", flush=True)

# --- 1. HÀM DỊCH NGƯỢC ---
def run_objdump(binary_path):
    try:
        result = subprocess.run(
            ['objdump', '-d', '-M', 'intel', binary_path], 
            capture_output=True, text=True, check=True, timeout=5
        )
        return result.stdout
    except Exception:
        return None

# --- 2. HÀM TÁCH OPCODE ---
def parse_functions(dump_output):
    functions = {} 
    current_func = None
    opcodes = []
    func_regex = re.compile(r'^[0-9a-f]+ <([^>]+)>:$')
    opcode_regex = re.compile(r'^\s*[0-9a-f]+:\s+[0-9a-f ]+\s+([a-z]+)')

    for line in dump_output.splitlines():
        line = line.strip()
        func_match = func_regex.match(line)
        if func_match:
            if current_func and opcodes:
                functions[current_func] = " ".join(opcodes)
            current_func = func_match.group(1)
            opcodes = []
            continue
        if current_func:
            op_match = opcode_regex.match(line)
            if op_match:
                opcodes.append(op_match.group(1))
    if current_func and opcodes:
        functions[current_func] = " ".join(opcodes)
    return functions

# --- 3. LOAD DATASET (CÓ LƯU TÊN FILE) ---
def load_dataset_with_names(dataset_dir):
    print(f"[*] Scanning dataset: {dataset_dir}...")
    corpus = []
    names = [] # Lưu tên file/hàm tương ứng để tra cứu
    
    if not os.path.exists(dataset_dir):
        print(f"[!] Error: Directory '{dataset_dir}' does not exist.")
        return [], []

    binary_files = []
    for root, dirs, files in os.walk(dataset_dir):
        for file in files:
            if "." not in file: 
                binary_files.append(os.path.join(root, file))

    print(f"[*] Found {len(binary_files)} files. Extracting...")
    start = time.time()
    processed = 0
    
    for filepath in binary_files:
        out = run_objdump(filepath)
        if out:
            funcs = parse_functions(out)
            # Chỉ lấy hàm 'bad' hoặc hàm chính để làm mẫu đại diện
            for fname, fopcodes in funcs.items():
                # Mẹo: Chỉ học các hàm có chữ 'bad' trong Juliet để kho dữ liệu chất lượng
                if "bad" in fname or "main" in fname:
                    corpus.append(fopcodes)
                    # Lưu tên file + tên hàm để lát nữa in ra
                    short_filename = os.path.basename(filepath)
                    names.append(f"{short_filename}::{fname}")
            
            processed += 1
            print_progress(processed, len(binary_files))

    print(f"[*] Load complete in {time.time() - start:.2f}s. Total samples: {len(corpus)}")
    return corpus, names

# --- MAIN ---
if __name__ == "__main__":
    # CẤU HÌNH
    dataset_folder = "./dataset_juliet"
    target_binary = "./c3"
    vuln_name = "bad" 

    # 1. Load Dataset
    ds_corpus, ds_names = load_dataset_with_names(dataset_folder)
    
    # 2. Load Target
    print(f"[*] Scanning Target: {target_binary}")
    tg_out = run_objdump(target_binary)
    if not tg_out: sys.exit(1)
    tg_funcs = parse_functions(tg_out)
    
    if vuln_name not in tg_funcs:
        print(f"[!] No function name '{vuln_name}' found in target file.")
        sys.exit(1)
        
    target_vec_str = tg_funcs[vuln_name]
    
    # 3. Tính toán (Target vs Dataset)
    print(f"[*] Scanning Target against {len(ds_corpus)} samples in Dataset...")
    stop_opcodes = ['mov', 'push', 'pop', 'ret', 'leave', 'nop', 'endbr64', 'lea']
    
    # Gộp lại để tính TF-IDF
    all_corpus = ds_corpus + [target_vec_str]
    vectorizer = TfidfVectorizer(token_pattern=r"(?u)\b\w+\b", ngram_range=(1, 2), stop_words=stop_opcodes)
    tfidf_matrix = vectorizer.fit_transform(all_corpus)
    
    # Tách ra: Ma trận Dataset và Vector Target (dòng cuối cùng)
    matrix_dataset = tfidf_matrix[:-1]
    vector_target = tfidf_matrix[-1]
    
    # 4. Tìm kiếm (Quét)
    scores = cosine_similarity(vector_target, matrix_dataset).flatten()
    # Lấy Top 5 mẫu trong dataset giống nhất
    top_indices = scores.argsort()[-5:][::-1] 
    
    print("\n" + "="*70)
    print(f" SCANNING RESULT")
    print(f" Target Function: {vuln_name}")
    print("="*70)
    print(f"{'DATASET FUNCTION':<53} | {'SCORE':<10}")
    print("-" * 70)
    
    for idx in top_indices:
        score = scores[idx]
        if score > 0.4: # Chỉ hiện nếu giống trên 40%
            print(f"{ds_names[idx][:47]:<50} ... | {score:.4f}")
            
    print("-" * 70)
