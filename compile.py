import os
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor, as_completed


# ========================
# CONFIG
# ========================
JULIET_PATH = "./juliet-test-suite-c"
OUTPUT_DIR = "./dataset_juliet"
MAX_WORKERS = os.cpu_count() * 2



# ========================
# QUÉT FILE (C + CPP)
# ========================
def collect_all_sources(root):
    files = []
    for dirpath, dirnames, filenames in os.walk(root):
        for f in filenames:
            # Lấy file .c và .cpp, và phải là file testcase (bắt đầu bằng CWE)
            if ("CWE" in f) and (f.endswith(".c") or f.endswith(".cpp")):
                files.append(os.path.join(dirpath, f))
    return files



# ========================
# COMPILE 1 FILE
# ========================
def compile_file(src_file):
    try:
        filename = os.path.basename(src_file)
        name_no_ext = os.path.splitext(filename)[0]

        # Giữ nguyên cấu trúc thư mục Juliet
        rel_path = os.path.relpath(os.path.dirname(src_file), os.path.join(JULIET_PATH, "testcases"))
        out_folder = os.path.join(OUTPUT_DIR, rel_path)
        os.makedirs(out_folder, exist_ok=True)
        out_path = os.path.join(out_folder, name_no_ext)

        # Chọn compiler
        if src_file.endswith(".cpp"):
            compiler = "g++"
        else:
            compiler = "gcc"

        # Compile command
        cmd = [
            compiler, "-DINCLUDEMAIN",
            "-I", f"{JULIET_PATH}/testcasesupport",
            src_file,
            f"{JULIET_PATH}/testcasesupport/io.c",
            "-o", out_path,
            "-w"  # suppress warnings
        ]

        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True

    except Exception:
        return False



# ========================
# PROGRESS BAR
# ========================
def print_progress(done, total):
    bar_len = 40
    filled = int(bar_len * done / total)
    bar = "█" * filled + "-" * (bar_len - filled)
    print(f"\r[{bar}] {done}/{total} ({(done/total)*100:.2f}%)", end="", flush=True)



# ========================
# MAIN PROGRAM
# ========================
def main():
    print(f"[*] Scanning testcases in: {JULIET_PATH}")
    print(f"[*] Using {MAX_WORKERS} threads\n")

    # Quét full depth C + CPP
    all_sources = collect_all_sources(os.path.join(JULIET_PATH, "testcases"))
    total = len(all_sources)

    print(f"[*] Found {total} source files (.c + .cpp)\n")
    print("[*] Starting compilation...\n")

    start_time = time.time()
    done = 0
    success = 0

    # Compile song song
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {executor.submit(compile_file, src): src for src in all_sources}

        for future in as_completed(futures):
            if future.result():
                success += 1
            done += 1
            print_progress(done, total)

    duration = time.time() - start_time

    print("\n" + "="*60)
    print("COMPILATION FINISHED!")
    print(f"Total files    : {total}")
    print(f"Success        : {success}")
    print(f"Failed         : {total - success}")
    print(f"Time taken     : {duration:.2f} seconds ({duration/60:.2f} minutes)")
    print(f"Output dataset : {OUTPUT_DIR}")
    print("="*60)



if __name__ == "__main__":
    main()
