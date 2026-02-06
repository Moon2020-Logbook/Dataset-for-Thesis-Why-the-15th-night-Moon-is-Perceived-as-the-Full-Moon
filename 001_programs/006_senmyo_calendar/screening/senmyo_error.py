import json
import matplotlib.pyplot as plt
import numpy as np
from datetime import datetime, timedelta
from bisect import bisect_left
from scipy import stats
import matplotlib.dates as mdates

def parse_iso(iso_str):
    """ISO形式の文字列をdatetimeオブジェクトに変換"""
    # Zを除去
    iso_str = iso_str.replace('Z', '')
    if 'T' in iso_str:
        # 秒の小数部がある場合の対応
        if '.' in iso_str:
            main_part, frac_part = iso_str.split('.')
            # マイクロ秒(6桁)に合わせる
            frac_part = (frac_part + '000000')[:6]
            return datetime.strptime(main_part + '.' + frac_part, "%Y-%m-%dT%H:%M:%S.%f")
        else:
            return datetime.strptime(iso_str, "%Y-%m-%dT%H:%M:%S")
    else:
        return datetime.strptime(iso_str, "%Y-%m-%d")

def main():
    # ファイルの読み込み
    with open('senmyo.json', 'r', encoding='utf-8') as f:
        senmyo_data = json.load(f)
    # ファイル名をTTデータを含むものに変更
    with open('de441.json', 'r', encoding='utf-8') as f:
        astro_data = json.load(f)

    # 天文データを検索用にリスト化してソート
    # TT - ΔT を計算してUTC相当の時刻を取得
    astro_times = []
    for a in astro_data:
        if 'new_moon' in a:
            tt_iso = a['new_moon']['tt_iso']
            delta_t = a['new_moon']['delta_t_sec']
            
            dt_tt = parse_iso(tt_iso)
            # Senmyo - (TT - ΔT) の比較対象となる (TT - ΔT) を計算
            dt_astro_utc = dt_tt - timedelta(seconds=delta_t)
            astro_times.append(dt_astro_utc)
    
    astro_times.sort()

    aligned_dates = []
    residuals_hours = []

    print("アライメントと誤差計算を開始します...")

    for s in senmyo_data:
        # 1. 宣明暦の計算時刻をUTCに変換
        # 宣明暦のJST = gregorian_date (00:00:00) + (new_moon_time / 8400)日
        s_date_base = parse_iso(s['gregorian_date'])
        time_fraction = s['new_moon_time'] / 8400.0
        s_jst = s_date_base + timedelta(days=time_fraction)
        s_utc = s_jst - timedelta(hours=9) # JST to UTC

        # 2. 最も近い天文データを探索
        idx = bisect_left(astro_times, s_utc)
        best_diff_sec = float('inf')
        
        # 前後のインデックスをチェック
        for i in [idx - 1, idx, idx + 1]:
            if 0 <= i < len(astro_times):
                diff_sec = (s_utc - astro_times[i]).total_seconds()
                if abs(diff_sec) < abs(best_diff_sec):
                    best_diff_sec = diff_sec

        # 2日以上のズレがある場合は不一致として除外 (約10,000件ならほぼ一致するはず)
        if abs(best_diff_sec) < 2 * 24 * 3600:
            aligned_dates.append(s_utc)
            residuals_hours.append(best_diff_sec / 3600.0) # 時間単位に変換

    # 1. 回帰直線の計算
    start_date_jst = datetime(862, 2, 7, 0, 0, 0)
    start_date_utc = start_date_jst - timedelta(hours=9)
    x_start = mdates.date2num(start_date_utc)

    # 1. 回帰直線の計算
    x_numeric_raw = mdates.date2num(aligned_dates)
    # 基準日を引いて相対的な日数にする
    x_relative = x_numeric_raw - x_start
    y_values = np.array(residuals_hours)
    
    # 相対的な X を用いて1次線形回帰を実行
    slope, intercept, r_value, p_value, std_err = stats.linregress(x_relative, y_values)
    
    # 回帰直線のY値を計算 (プロット用には x_relative を使用)
    line_y = slope * x_relative + intercept
    # -----------------------    

    # 統計情報の表示
    print(f"比較対象件数: {len(aligned_dates)} 件")
    print(f"平均誤差: {np.mean(residuals_hours):.3f} 時間")
    print(f"切片 (862/02/07時点の推定誤差): {intercept:.4f} 時間")
    print(f"傾き (誤差の変化率/日): {slope:.4e} 時間/日")

    # グラフの描画
    plt.figure(figsize=(10, 5))
    plt.scatter(aligned_dates, residuals_hours, s=10, alpha=0.5, color='royalblue', marker='.', linewidth=0, label='Error')
    plt.axhline(-88/60, color='red', linestyle='--', linewidth=1, label='Time Difference')
    
    # 2. 回帰直線の描画 (相関係数 r をラベルに記載)
    #equation_str = f'Y = {slope:.4e}X + ({intercept:.4f})'
    #label_text = f'Linear Regression: {equation_str} (r={r_value:.3f})'
    plt.plot(aligned_dates, line_y, color='darkorange', linewidth=1, 
             label='Linear Regression')
    
    #plt.title('Error Analysis of Senmyo Calendar New Moon Predictions (0862-1684)', fontsize=14)
    plt.xlabel('Gregorian Year', fontsize=12)
    plt.ylabel('Error (Hours)', fontsize=12)
    plt.grid(True, which='both', linestyle=':', alpha=0.6)
    plt.legend()
    
    # グラフの保存
    plt.tight_layout()
    #plt.savefig('senmyo_error.pdf', dpi=600)
    #print("グラフを 'senmyo_error.pdf' として保存しました。")

    print("\n--- Caption Info ---")
    print(f"Regression Equation: Y = {slope:.6e}X + ({intercept:.6f})")
    print(f"Correlation coefficient (r): {r_value:.6f}")
    print(f"P-value: {p_value:.6e}")
    print(f"Standard Error: {std_err:.6e}")

if __name__ == "__main__":
    main()