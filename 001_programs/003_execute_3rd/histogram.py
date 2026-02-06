import json
import matplotlib.pyplot as plt
import numpy as np
from datetime import datetime
import pandas as pd

def parse_iso(iso_str):
    """ISO形式の文字列をdatetimeオブジェクトに変換 (マイクロ秒・Z対応)"""
    iso_str = iso_str.replace('Z', '')
    if 'T' in iso_str:
        if '.' in iso_str:
            main_part, frac_part = iso_str.split('.')
            # マイクロ秒を6桁に調整
            frac_part = (frac_part + '000000')[:6]
            return datetime.strptime(main_part + '.' + frac_part, "%Y-%m-%dT%H:%M:%S.%f")
        else:
            return datetime.strptime(iso_str, "%Y-%m-%dT%H:%M:%S")
    else:
        return datetime.strptime(iso_str, "%Y-%m-%d")

def get_bin_index_expanded(lunar_age, hour):
    """
    14日から17日まで、各日8ビン（3時間刻み）の計32ビンに分類。
    """
    if 14 <= lunar_age <= 17:
        day_offset = (lunar_age - 14) * 8
        hour_offset = int(hour // 3)
        return day_offset + hour_offset
    return -1

def generate_labels_expanded():
    """軸ラベル（14日 00-03時...等）の生成"""
    labels = []
    for day in [14, 15, 16, 17]:
        for h in range(0, 24, 3):
            labels.append(f"{day}th {h:02d}-{h+3:02d}")
    return labels

def main():
    # 1. データの読み込み
    try:
        with open('full_moon.json', 'r', encoding='utf-8') as f:
            data = json.load(f)
    except FileNotFoundError:
        print("Error: 'full_moon.json' not found.")
        return

    # カウント用配列の初期化 (32ビン分)
    astro_dist = [0] * 32
    
    # 宣明暦 (Senmyo) を4つの区分に分けてカウント
    sen_none = [0] * 32    # Offsetなし & Shinsakuなし
    sen_shinsaku = [0] * 32 # Shinsakuあり
    sen_art = [0] * 32      # Artifact(Offset!=0)あり

    for entry in data:
        # 満月の日時（日本時間）を取得
        fm_jst = parse_iso(entry['full_moon_jst'])
        hour = fm_jst.hour
        
        # A. 天文的旧暦日 (DE441) のビン振り分け
        a_idx = get_bin_index_expanded(entry['astro_lunar_day'], hour)
        if a_idx != -1:
            astro_dist[a_idx] += 1
        
        # B. 宣明暦旧暦日 (Real) のビン振り分けと区分判定
        r_idx = get_bin_index_expanded(entry['real_lunar_day'], hour)
        if r_idx != -1:
            details = entry.get('details', {})
            offset = details.get('offset', 0)
            shinsaku_val = details.get('shinsaku', 0)
            
            # 条件判定
            is_Artifact = (offset != 0)
            is_shinsaku = (shinsaku_val == 1)
            
            if is_Artifact:  # Artifact判定を最優先
                sen_art[r_idx] += 1
            elif is_shinsaku:  # Artifactではなく、shinsakuのみの場合
                sen_shinsaku[r_idx] += 1
            else:
                sen_none[r_idx] += 1

    labels = generate_labels_expanded()

    # 2. CSV出力
    df = pd.DataFrame({
        'Bin_Label': labels,
        'Count_DE441_Astronomical': astro_dist,
        'Count_Sen_Without_Offset': sen_none,
        'Count_Sen_With_Shinsaku': sen_shinsaku,
        'Count_Sen_With_Artifact': sen_art
    })
    csv_filename = 'full_moon_distribution.csv'
    df.to_csv(csv_filename, index=False, encoding='utf-8-sig')
    print(f"CSV saved as '{csv_filename}'")
    plt.rcParams['font.family'] = 'Times New Roman'
    plt.rcParams['mathtext.fontset'] = 'stix'
    # 3. グラフ描画
    x = np.arange(len(labels))
    width = 0.4

    plt.figure(figsize=(12, 6))
    
    # 各バーをオブジェクトとして保持し、後で凡例の順序を指定する
    # DE441 (左側の棒: グレー)
    bar_de = plt.bar(x - width/2, astro_dist, width, label='DE441+ΔT', color='dimgray', alpha=0.8)

    # Senmyo (右側の棒: 3区分を積み上げ)
    # 1: With Artifact (一番下)
    bar_art = plt.bar(x + width/2, sen_art, width, label='With Artifact', color='red', alpha=0.9)
    
    # 2: With Shinsaku (中)
    bottom2 = np.array(sen_art)
    bar_shin = plt.bar(x + width/2, sen_shinsaku, width, bottom=bottom2, 
            label='With Shinsaku', color='sandybrown', alpha=0.9)
    
    # 3: Without Offset (一番上)
    bottom3 = bottom2 + np.array(sen_shinsaku)
    bar_none = plt.bar(x + width/2, sen_none, width, bottom=bottom3, 
            label='Without Offset', color='bisque', alpha=0.9)

    # グラフ装飾
    plt.xlabel('Lunar Day and JST Hour Range (3-hour intervals)', fontsize=12)
    plt.ylabel('Frequency (Count)', fontsize=12)
    plt.xticks(x, labels, rotation=45, ha='right', fontsize=10)
    
    # --- 凡例の順序をカスタマイズ ---
    # 指定された順序でハンドルとラベルをリスト化
    handles = [bar_de, bar_none, bar_shin, bar_art]
    labels_legend = [h.get_label() for h in handles]
    plt.legend(handles, labels_legend, fontsize=11)
    # ------------------------------

    plt.grid(axis='y', linestyle='--', alpha=0.6)

    # 日付ごとの境界線
    for i in range(1, 4):
        plt.axvline(i * 8 - 0.5, color='black', linestyle='-', linewidth=1, alpha=0.5)

    plt.tight_layout()
    plt.savefig('full_moon_distribution.pdf', dpi=600)
    print("Graph saved as 'full_moon_distribution.pdf'")

if __name__ == "__main__":
    main()