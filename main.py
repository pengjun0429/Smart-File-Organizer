import time
import sys
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from plyer import notification

# 引入我們剛才寫好的核心分類模組
import organizer

class DownloadFolderHandler(FileSystemEventHandler):
    def __init__(self, config):
        self.config = config

    def process_file(self, file_path):
        path_obj = Path(file_path)
        
        # 忽略資料夾變動，我們只處理檔案
        if path_obj.is_dir():
            return
            
        # 忽略瀏覽器下載時的臨時暫存檔（例如 Chrome 的 .crdownload 或 Edge 的 .tmp）
        if path_obj.suffix.lower() in ['.crdownload', '.tmp', '.download']:
            return
            
        print(f"\n[偵測到新檔案] 正在處理: {path_obj.name}")
        
        # 1. 計算目標路徑
        target_dir = organizer.get_target_folder(path_obj, self.config)
        
        # 2. 執行安全移動
        moved_filename = organizer.safe_move(path_obj, target_dir)
        
        # 3. 發送作業系統桌面通知
        if moved_filename:
            try:
                notification.notify(
                    title="檔案自動歸位成功！",
                    message=f"已將 {path_obj.name}\n分類至 {target_dir.name}",
                    app_name="SmartFileOrganizer",
                    timeout=5  # 通知顯示 5 秒後自動消失
                )
            except Exception as e:
                organizer.write_log(f"[通知失敗] 無法發送桌面通知: {str(e)}")

    # 當檔案被直接建立時觸發（例如從小畫家另存新檔）
    def on_created(self, event):
        self.process_file(event.src_path)

    # 當檔案移動完成時觸發（例如瀏覽器下載完成，從暫存檔正式轉成一般檔案）
    def on_moved(self, event):
        self.process_file(event.dest_path)

def start_watching():
    print("==========================================")
    print("  萬用本地檔案自動分類與備份神器 啟動中...  ")
    print("==========================================")
    
    try:
        # 讀取設定檔
        config = organizer.load_config()
        watch_dir = config["watch_directory"]
        
        print(f"[系統] 正在監聽目標路徑: {watch_dir}")
        organizer.write_log(f"系統啟動，開始監聽: {watch_dir}")
        
        # 初始化 watchdog 監聽器
        event_handler = DownloadFolderHandler(config)
        observer = Observer()
        observer.schedule(event_handler, path=watch_dir, recursive=False)
        observer.start()
        
        print("[系統] 背景監聽服務已就緒。按下 Ctrl + C 可結束程式。\n")
        
        # 保持主線程運行
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n[系統] 正在關閉背景監聽服務...")
            observer.stop()
        observer.join()
        print("[系統] 服務已安全結束。")
        
    except FileNotFoundError:
        print("[錯誤] 找不到 config.json 設定檔，請確保檔案存在。")
    except Exception as e:
        print(f"[崩潰] 程式發生未預期錯誤: {str(e)}")

if __name__ == "__main__":
    start_watching()