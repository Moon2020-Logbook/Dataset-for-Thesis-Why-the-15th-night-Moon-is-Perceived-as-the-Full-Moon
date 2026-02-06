import json
import csv
from datetime import datetime

def check_anomaly(lunar_day, hour):
    """
    異常値の判定ロジック:
    - 14日 21:00以前 (00:00 - 20:59)
    - 17日 15:00以降 (15:00 - 23:59)
    - 14日未満、または17日超過
    """
    if lunar_day < 14:
        return True, f"Day {lunar_day} (Too Early)"
    if lunar_day == 14 and hour < 21:
        return True, "14th before 21:00"
    if lunar_day == 17 and hour >= 15:
        return True, "17th after 15:00"
    if lunar_day > 17:
        return True, f"Day {lunar_day} (Too Late)"
    return False, ""

def main():
    input_file = 'full_moon.json'
    output_file = 'full_moon_date_anomalies.csv'

    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except FileNotFoundError:
        print(f"エラー: {input_file} が見つかりません。")
        return

    anomalies = []

    for idx, entry in enumerate(data):
        fm_jst = datetime.strptime(entry['full_moon_jst'], "%Y-%m-%dT%H:%M:%S")
        hour = fm_jst.hour
        
        # 天文的旧暦日のチェック
        is_astro_anomaly, astro_msg = check_anomaly(entry['astro_lunar_day'], hour)
        
        # 実暦日のチェック
        is_real_anomaly, real_msg = check_anomaly(entry['real_lunar_day'], hour)

        if is_astro_anomaly or is_real_anomaly:
            anomalies.append({
                "Index": idx,
                "Full_Moon_JST": entry['full_moon_jst'],
                "Old_Month": entry['details']['old_month'],
                "Astro_Day": entry['astro_lunar_day'],
                "Astro_Anomaly": astro_msg if is_astro_anomaly else "Normal",
                "Real_Day": entry['real_lunar_day'],
                "Real_Anomaly": real_msg if is_real_anomaly else "Normal",
                "Offset": entry['details']['offset'],
                "Shinsaku": entry['details']['shinsaku']
            })

    # CSV出力
    if anomalies:
        keys = anomalies[0].keys()
        with open(output_file, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.DictWriter(f, fieldnames=keys)
            writer.writeheader()
            writer.writerows(anomalies)
        
        print(f"解析完了: {len(anomalies)} 件の異常値を検出しました。")
        print(f"詳細レポート: {output_file}")
        
        # 統計表示
        astro_count = sum(1 for a in anomalies if a['Astro_Anomaly'] != "Normal")
        real_count = sum(1 for a in anomalies if a['Real_Anomaly'] != "Normal")
        print(f"- 天文的異常 (DE441): {astro_count} 件")
        print(f"- 実暦的異常 (宣明暦): {real_count} 件")
    else:
        print("条件に該当する異常値は見つかりませんでした。")

if __name__ == "__main__":
    main()