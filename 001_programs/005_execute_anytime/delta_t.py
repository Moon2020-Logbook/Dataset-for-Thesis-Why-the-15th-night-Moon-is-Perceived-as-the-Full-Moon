import numpy as np
import matplotlib.pyplot as plt
from skyfield.api import load

# 1. タイムスケールの準備
# load.timescale() は ΔT の計算に必要な歴史的データ（deltat.txt等）を読み込みます。
ts = load.timescale()

# 2. 期間の定義（すべて TT ベース、先取りグレゴリオ暦）
# ts.tt() は引数の日付を先取りグレゴリオ暦として解釈し、TT の時間オブジェクトを生成します。
t_start = ts.tt(862, 2, 1)
t_end = ts.tt(2026, 1, 31)

# 3. グラフ用のサンプリング（ユリウス日 JD ベースで生成）
# UTC への変換を避けるため、内部数値である tt（ユリウス日）を直接操作します。
jd_range = np.linspace(t_start.tt, t_end.tt, 2000)
t_series = ts.tt_jd(jd_range)

# 4. ΔT (TT - UT1) の取得
# Skyfield は歴史的な日付に対して Morrison and Stephenson (2004) 等のモデルを使用して
# ΔT を計算します。
delta_t = t_series.delta_t

# 5. 可視化のための軸データの作成
# カレンダー表示として TT の成分（年、月、日）を抽出します。
y, m, d, h, mn, s = t_series.tt_calendar()
# グラフのX軸用に十進法の年に変換
decimal_years = y + (m - 1) / 12.0 + (d - 1) / 365.25
plt.rcParams['font.family'] = 'Times New Roman'
plt.rcParams['mathtext.fontset'] = 'stix'
# 6. プロット
plt.figure(figsize=(12, 7))
plt.plot(decimal_years, delta_t, color='darkblue', label='ΔT = TT - UT1')

#plt.title(r'$\Delta T$ Value from 0862 to 2026 (Strictly TT-based)')
plt.xlabel('Gregorian Year')
plt.ylabel('ΔT (seconds)')
plt.grid(True, linestyle='--', alpha=0.7)
plt.legend()

# 表示または保存
plt.savefig('delta_t.pdf')
#plt.show()

# 参考値の出力
print(f"862年02月01日の ΔT: {delta_t[0]:.2f} 秒")
print(f"2026年01月31日の ΔT: {delta_t[-1]:.2f} 秒")