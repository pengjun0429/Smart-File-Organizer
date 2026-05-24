import os
import json
import shutil
import time  # 記得在檔案最上方確認有沒有 import time 喔！
from datetime import datetime
from pathlib import Path


def load_config(config_path="config.json"):
    """讀取 JSON 設定檔"""
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)

def get_target_folder(filename, config):
    """根據副檔名與設定檔規則，計算出檔案應該被移動到的目標路徑"""
    file_path = Path(filename)
    extension = file_path.suffix.lower()  # 取得副檔名
    
    # 取得使用者指定的總目標資料夾大本營
    base_target_dir = Path(config["target_directory"])
    
    # 遍歷 config 中的所有規則
    for folder_name, rule in config["rules"].items():
        if extension in rule["extensions"]:
            sub_path_format = rule["sub_path_format"]
            # 解析動態時間格式（例如 1_文件檔案/%Y-%m -> 1_文件檔案/2026-05）
            sub_path = datetime.now().strftime(sub_path_format)
            return base_target_dir / sub_path
            
    # 如果找不到對應的副檔名，歸類到 7_其他未分類/年-月
    current_month = datetime.now().strftime("%Y-%m")
    return base_target_dir / "7_其他未分類" / current_month

def safe_move(source_file, target_dir):
    """安全移動檔案，若檔名衝突則自動加上時間戳記改名，並內建防檔案佔用重試機制"""
    source_path = Path(source_file)
    
    # 確保目標資料夾存在，不存在就自動建立
    target_dir.mkdir(parents=True, exist_ok=True)
    
    target_path = target_dir / source_path.name
    
    # 核心安全機制：如果目標位置已經有同名檔案，則進行自動改名
    if target_path.exists():
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        new_name = f"{source_path.stem}_{timestamp}{source_path.suffix}"
        target_path = target_dir / new_name
        
    # === 防檔案佔用重試機制 ===
    max_retries = 5     # 最多重試 5 次
    retry_delay = 1     # 每次失敗卡住時，等待 1 秒鐘
    
    for attempt in range(max_retries):
        try:
            # 嘗試執行檔案搬移
            shutil.move(str(source_path), str(target_path))
            log_msg = f"[成功] 已將 {source_path.name} 移動至 {target_path}"
            print(log_msg)
            write_log(log_msg)
            return target_path.name
        except PermissionError:
            # 如果是 PermissionError，通常代表瀏覽器還在寫入、檔案被佔用
            if attempt < max_retries - 1:
                print(f"[提示] 檔案 {source_path.name} 正在被使用中，將在 {retry_delay} 秒後重試... (第 {attempt + 1} 次)")
                time.sleep(retry_delay)
            else:
                error_msg = f"[失敗] 檔案 {source_path.name} 長時間被佔用，放棄本次搬移。"
                print(error_msg)
                write_log(error_msg)
                return None
        except Exception as e:
            # 其他未知的錯誤
            error_msg = f"[錯誤] 無法移動檔案 {source_path.name}，原因: {str(e)}"
            print(error_msg)
            write_log(error_msg)
            return None

def write_log(message, log_path="activity.log"):
    """將運行痕跡記錄到本地日誌檔案中"""
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(f"[{current_time}] {message}\n")

# 提供一個獨立測試本模組的功能
if __name__ == "__main__":
    print("正在測試分類引擎功能...")
    # 這裡可以放測試邏輯