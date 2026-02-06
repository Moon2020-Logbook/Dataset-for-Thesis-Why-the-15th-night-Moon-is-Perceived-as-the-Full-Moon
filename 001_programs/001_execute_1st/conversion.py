import csv
import json
import os
from datetime import date, timedelta

def julian_to_ordinal(y, m, d):
    """ユリウス暦の日付を Python の序数（グレゴリオ暦基準の日数）に変換する"""
    if m <= 2:
        y -= 1
        m += 12
    # ユリウス暦のユリウス日 (JDN) を求める計算式
    jdn = (1461 * (y + 4800)) // 4 + (153 * (m - 3) + 2) // 5 - 32083 + d
    # Python の ordinal (1 = 0001-01-01 Gregorian) に変換
    return jdn - 1721425

def get_final_date(base_year, m, d, new_moon_time):
    """
    1. ユリウス暦/グレゴリオ暦の判定と変換
    2. 進朔の逆処理 (1日戻す判定)
    を行う
    """
    # 13月などの月あふれを年に加算
    target_year = base_year + (m - 1) // 12
    target_month = (m - 1) % 12 + 1
    
    # 1. 基本となる日付の確定
    if target_year < 1582:
        # 1581年まではユリウス暦として扱い、完全グレゴリオ暦に変換
        ordinal = julian_to_ordinal(target_year, target_month, d)
        dt = date.fromordinal(ordinal)
    else:
        # 1582年以降はCSVの日付をそのままグレゴリオ暦として採用
        try:
            dt = date(target_year, target_month, d)
        except ValueError:
            return None, 0

    # 2. 進朔 (shinsaku) の逆処理
    # 時刻が 6300 ~ 8399 の場合は1日戻す
    shinsaku_flag = 0
    if 6300 <= new_moon_time <= 8399:
        dt = dt - timedelta(days=1)
        shinsaku_flag = 1
        
    return dt.isoformat(), shinsaku_flag

def main():
    input_path = 'senmyo_raw.csv'
    output_path = 'senmyo.json'

    if not os.path.exists(input_path):
        print(f"エラー: ファイルが見つかりません: {input_path}")
        return

    results = []
    current_year = None

    with open(input_path, 'r', encoding='utf-8-sig') as f:
        reader = csv.reader(f)
        for row in reader:
            if not row or all(not x.strip() for x in row):
                continue

            # 年の更新
            if row[0].strip().isdigit():
                current_year = int(row[0].strip())
                continue

            # データ行の処理
            if row[0] == '' and len(row) >= 5 and row[1].strip().isdigit():
                try:
                    old_month = int(row[1].strip())
                    new_moon_time = int(row[2].strip())
                    new_month = int(row[3].strip())
                    new_day = int(row[4].strip())
                    is_leap = 1 if row[5].strip() == '1' else 0
                    offset_val = row[6].strip()
                    offset = int(offset_val) if offset_val else 0

                    # 日付確定と進朔判定
                    g_date, shinsaku = get_final_date(current_year, new_month, new_day, new_moon_time)

                    if g_date:
                        results.append({
                            "gregorian_date": g_date,
                            "new_moon_time": new_moon_time,
                            "old_month": old_month,
                            "is_leap": is_leap,
                            "offset": offset,
                            "shinsaku": shinsaku
                        })
                except (ValueError, IndexError):
                    continue

    # JSON保存
    with open(output_path, 'w', encoding='utf-8') as f_json:
        json.dump(results, f_json, indent=2, ensure_ascii=False)

    print(f"処理完了: {len(results)} 件")
    print(f"1582年以降の変換スキップおよび進朔の逆補正を適用しました。")
    print(f"出力先: {output_path}")

if __name__ == "__main__":
    main()