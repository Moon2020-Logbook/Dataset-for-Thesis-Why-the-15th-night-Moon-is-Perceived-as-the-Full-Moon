import json
import os
import csv
from datetime import datetime, timedelta

# 設定
JSON_FILE = 'senmyo.json'
DATA_DIR = 'log'
OUTPUT_LOG = 'screening_results.txt' # 出力先ファイル名

def parse_senmyo_txt(filepath):
    """
    YYYY.txtファイルを読み込み、第一部（暦）のデータを辞書形式で返す
    """
    data = {}
    if not os.path.exists(filepath):
        return data
    
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            
        in_calendar_section = False
        for line in lines:
            line = line.strip()
            if "【第一部：暦】" in line:
                in_calendar_section = True
                continue
            if "【第二部" in line or not line:
                if in_calendar_section and not line: # 空行は無視
                    continue
                if "【第二部" in line:
                    in_calendar_section = False
                    break
            
            if in_calendar_section and line and not line.startswith("グレゴリオ暦"):
                parts = line.split(',')
                if len(parts) >= 4:
                    date_str = parts[0]      # 西暦日付
                    month_name = parts[1]    # 月名
                    # parts[2] は 朔日大余（今回は使用しない）
                    new_moon_time = int(parts[3]) # 定朔小余
                    
                    data[date_str] = {
                        "month_name": month_name,
                        "new_moon_time": new_moon_time
                    }
    except Exception as e:
        print(f"[ERROR] ファイル読み込み失敗 {filepath}: {e}")
        
    return data

class SenmyoChecker:
    def __init__(self):
        self.txt_cache = {}
        with open(OUTPUT_LOG, 'w', encoding='utf-8') as f:
            f.write(f"--- 実行日時: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ---\n")
    def log_message(self, message):
        """コンソールとファイルの両方に出力する"""
        print(message)
        with open(OUTPUT_LOG, 'a', encoding='utf-8') as f:
            f.write(message + '\n')

    def get_txt_entry(self, date_str):
        """
        指定された日付のデータをTXTキャッシュから探す。
        """
        year = date_str.split('-')[0]
        
        if year not in self.txt_cache:
            self.txt_cache[year] = parse_senmyo_txt(os.path.join(DATA_DIR, f"{year}.txt"))
            
        if date_str in self.txt_cache[year]:
            return self.txt_cache[year][date_str]
        
        next_year = str(int(year) + 1).zfill(4)
        if next_year not in self.txt_cache:
            self.txt_cache[next_year] = parse_senmyo_txt(os.path.join(DATA_DIR, f"{next_year}.txt"))
            
        return self.txt_cache[next_year].get(date_str)

    def run(self):
        if not os.path.exists(JSON_FILE):
            self.log_message(f"Error: {JSON_FILE} が見つかりません。")
            return

        with open(JSON_FILE, 'r', encoding='utf-8') as f:
            json_data = json.load(f)

        self.log_message(f"--- チェック開始: {len(json_data)} 件のデータを検証 ---")

        for entry in json_data:
            orig_date_str = entry['gregorian_date']
            shinsaku = entry.get('shinsaku', 0)
            
            try:
                dt = datetime.strptime(orig_date_str, "%Y-%m-%d")
                target_dt = dt + timedelta(days=shinsaku)
                target_date_str = target_dt.strftime("%Y-%m-%d")
            except Exception as e:
                self.log_message(f"[CRITICAL] 日付形式エラー (JSON): {orig_date_str}")
                continue

            txt_entry = self.get_txt_entry(target_date_str)

            if not txt_entry:
                self.log_message(f"[CRITICAL] データ欠落: TXT内日付 {target_date_str} 不在")
                continue

            # 2. 定朔時刻の比較
            json_time = entry['new_moon_time']
            txt_time = txt_entry['new_moon_time']
            if json_time != txt_time:
                self.log_message(f"[CRITICAL] 時刻不一致 [{target_date_str}]: JSON={json_time}, TXT={txt_time}")

            # 3. 閏月・月名の比較
            old_month = entry['old_month']
            is_leap = entry['is_leap']
            
            if is_leap == 1:
                expected_month_name = f"L{old_month:02d}"
            else:
                expected_month_name = f"{old_month:03d}"
            
            txt_month_name = txt_entry['month_name']
            if expected_month_name != txt_month_name:
                self.log_message(f"[CHECK] 月名不一致 [{target_date_str}]: JSON={expected_month_name}, TXT={txt_month_name}")

        self.log_message("--- チェック完了 ---")

if __name__ == "__main__":
    checker = SenmyoChecker()
    checker.run()