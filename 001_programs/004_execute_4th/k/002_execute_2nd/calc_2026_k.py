import json
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from datetime import datetime, timedelta
from skyfield.api import load, wgs84
from skyfield import almanac
import os

# --- 設定: スカイラインデータの読み込み ---
SKYLINE_PATH = 'skyline_k.csv'

if os.path.exists(SKYLINE_PATH):
    skyline_df = pd.read_csv(SKYLINE_PATH).sort_values('bin')
else:
    print(f"Warning: {SKYLINE_PATH} not found. Using 0 degrees as default skyline.")
    skyline_df = pd.DataFrame({'bin': [0, 180, 360], 'Max_Elevation_Angle_deg': [0, 0, 0]})

def get_skyline_altitude(az_deg):
    """方位(az)に対するスカイラインの仰角を線形補間で取得する"""
    return np.interp(az_deg, skyline_df['bin'], skyline_df['Max_Elevation_Angle_deg'])

def setup_skyfield():
    """Skyfieldの初期設定とデータのロード"""
    print("Loading Skyfield data...")
    ts = load.timescale()
    # 2026年のため、高精度なDE440を使用
    eph = load('de440.bsp') 
    earth = eph['earth']
    kyoto = wgs84.latlon(35.026636, 135.798231)
    observer = earth + kyoto
    moon = eph['moon']
    return ts, eph, observer, moon, kyoto

def format_ut1_iso(t):
    """SkyfieldのTimeオブジェクトからUT1ベースのISO形式文字列を作成する"""
    y, m, d, h, mn, s = t.ut1_calendar()
    return "{:04d}-{:02d}-{:02d}T{:02d}:{:02d}:{:06.3f}".format(y, m, d, h, mn, s)

def process_moon_phase_2026(target_name, target_date_str, ts, eph, observer, moon, kyoto):
    """2026年の特定の日付についてUT1ベースで計算・判定を行う"""
    results = []
    print(f"--- Processing {target_name}: {target_date_str} [UT1 Mode] ---")
    
    dt = datetime.strptime(target_date_str, '%Y-%m-%d')

    # UT1ベースでの探索範囲定義
    t0 = ts.ut1(dt.year, dt.month, dt.day, 0)
    t1 = ts.ut1(dt.year, dt.month, dt.day, 23, 59, 59)
    
    f = almanac.sunrise_sunset(eph, kyoto)
    t_events, y_events = almanac.find_discrete(t0, t1, f)
    
    sunset_times = [t for t, y in zip(t_events, y_events) if y == 0]
    
    if sunset_times:
        t_sunset = sunset_times[0]
        # 日没時点の月の位置
        astrometric = observer.at(t_sunset).observe(moon)
        alt, az, _ = astrometric.apparent().altaz(temperature_C=15.0, pressure_mbar=1013.0)
        
        moon_az = az.degrees
        moon_alt = alt.degrees
        
        # スカイライン判定
        skyline_limit = get_skyline_altitude(moon_az)
        is_above = 1 if moon_alt > skyline_limit else 0

        # --- 15分後の判定 (UT1ベースのJD加算) ---
        jd_15min = t_sunset.ut1 + (15.0 / 1440.0)
        t_15min = ts.ut1_jd(jd_15min)
        
        astrometric_15 = observer.at(t_15min).observe(moon)
        alt_15, az_15, _ = astrometric_15.apparent().altaz(temperature_C=15.0, pressure_mbar=1013.0)
        
        is_above_15 = 1 if alt_15.degrees > get_skyline_altitude(az_15.degrees) else 0

        # ヴィーナスベルト条件（日没時高度0~3.5度かつ、15分後に山の上）
        is_pink = 1 if (0.0 <= moon_alt <= 3.5) and (is_above_15 == 1) else 0
        
        # UT1での時刻文字列生成
        ut1_iso_string = format_ut1_iso(t_sunset)

        results.append({
            'gregorian_date': target_date_str,
            'sunset_time': ut1_iso_string,
            'az': moon_az,
            'alt': moon_alt,
            'skyline_limit_alt': skyline_limit,
            'is_above_skyline': is_above,
            'is_pink': is_pink
        })

    if results:
        df_res = pd.DataFrame(results)
        csv_filename = f'{target_name}_2026_k.csv'
        df_res.to_csv(csv_filename, index=False)
        print(f"  Successfully saved to {csv_filename}") # 保存確認ログ
    else:
        print(f"  Warning: No sunset data for {target_date_str}")

    return results

def main():
    ts, eph, observer, moon, kyoto = setup_skyfield()

    # 2026年のターゲット日付
    target_days = [
        ('14_ya', '2026-01-02'),
        ('15_ya', '2026-01-03'),
        ('16_ya', '2026-01-04'),
        ('17_ya', '2026-01-05')
    ]

    
    for name, date_str in target_days:
        # 関数内で保存まで完結させる
        process_moon_phase_2026(name, date_str, ts, eph, observer, moon, kyoto)

if __name__ == '__main__':
    main()