import json
from datetime import datetime, timedelta

def parse_tt_to_jst(tt_iso, delta_t_sec):
    """TT ISO文字列とDelta T(秒)から日本時間のdatetimeオブジェクトに変換 (UTC = TT - Delta T)"""
    # Z除去
    tt_iso = tt_iso.replace('Z', '')
    
    if '.' in tt_iso:
        # 秒の小数部がある場合の対応 (マイクロ秒6桁に合わせる)
        main_part, frac_part = tt_iso.split('.')
        frac_part = (frac_part + '000000')[:6]
        dt_tt = datetime.strptime(main_part + '.' + frac_part, "%Y-%m-%dT%H:%M:%S.%f")
    else:
        dt_tt = datetime.strptime(tt_iso, "%Y-%m-%dT%H:%M:%S")

    # TT - Delta T = UTC
    dt_utc = dt_tt - timedelta(seconds=delta_t_sec)

    # UTC + 9h = JST
    return dt_utc + timedelta(hours=9)

def main():
    # ファイルの読み込み
    with open('senmyo.json', 'r', encoding='utf-8') as f:
        senmyo_list = json.load(f)
    # 変更: TTデータを含むファイルを読み込む
    with open('de441.json', 'r', encoding='utf-8') as f:
        astro_list = json.load(f)

    full_moon_data = []

    # インデックスを合わせてループ処理
    for s, a in zip(senmyo_list, astro_list):
        # 1. 各日時の取得（日本時間）
        # 変更: TT - Delta T ロジックで計算
        astro_nm_jst = parse_tt_to_jst(a['new_moon']['tt_iso'], a['new_moon']['delta_t_sec'])
        astro_fm_jst = parse_tt_to_jst(a['full_moon']['tt_iso'], a['full_moon']['delta_t_sec'])
        
        # 宣明暦の新暦日 (既にJST基準のgregorian_dateとして保存されている)
        senmyo_nm_date = datetime.strptime(s['gregorian_date'], "%Y-%m-%d").date()

        # --- DE441 (天文学的旧暦日) の計算 ---
        # 日付のみの差分を計算
        diff_astro = (astro_fm_jst.date() - astro_nm_jst.date()).days
        astro_lunar_day = diff_astro + 1

        # --- 実暦日 (補正あり) の計算 ---
        # 満月JST日付と宣明暦新月日の差分
        diff_real_raw = (astro_fm_jst.date() - senmyo_nm_date).days
        raw_lunar_day = diff_real_raw + 1
        
        # 補正: Raw - (offset + shinsaku)
        # offsetはCSV由来の正負、shinsakuは0or1
        real_lunar_day = raw_lunar_day - (s['offset'] + s['shinsaku'])

        # 結果の格納
        full_moon_data.append({
            "full_moon_jst": astro_fm_jst.strftime("%Y-%m-%dT%H:%M:%S"),
            "astro_new_moon_jst_date": astro_nm_jst.strftime("%Y-%m-%d"),
            "senmyo_new_moon_date": s['gregorian_date'],
            "astro_lunar_day": astro_lunar_day,
            "real_lunar_day": real_lunar_day,
            "details": {
                "offset": s['offset'],
                "shinsaku": s['shinsaku'],
                "old_month": s['old_month'],
                "is_leap": s['is_leap']
            }
        })

    # JSON保存
    output_path = 'full_moon.json'
    with open(output_path, 'w', encoding='utf-8') as f_out:
        json.dump(full_moon_data, f_out, indent=2, ensure_ascii=False)

    print(f"計算完了: {len(full_moon_data)} 件の満月データを保存しました。")
    print(f"出力先: {output_path}")

    # サンプル表示 (1027年前後があれば確認)
    for entry in full_moon_data:
        if "1027-04" in entry['full_moon_jst']:
            print("\n--- 1027年4月 検証データ ---")
            print(json.dumps(entry, indent=2))

if __name__ == "__main__":
    main()