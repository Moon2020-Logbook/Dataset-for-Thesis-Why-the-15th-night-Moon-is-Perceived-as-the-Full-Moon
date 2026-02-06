import json
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from datetime import datetime, timedelta
from skyfield.api import load, wgs84
from skyfield import almanac
import os

# --- 設定: スカイラインデータの読み込み ---
SKYLINE_PATH = 'skyline_s.csv'

if os.path.exists(SKYLINE_PATH):
    skyline_df = pd.read_csv(SKYLINE_PATH).sort_values('bin')
else:
    print(f"Warning: {SKYLINE_PATH} not found. Using 0 degrees as default skyline.")
    skyline_df = pd.DataFrame({'bin': [0, 180], 'Max_Elevation_Angle_deg': [0, 0]})

def get_skyline_altitude(az_deg):
    """方位(az)に対するスカイラインの仰角を線形補間で取得する"""
    return np.interp(az_deg, skyline_df['bin'], skyline_df['Max_Elevation_Angle_deg'])

def setup_skyfield():
    """Skyfieldの初期設定とデータのロード"""
    print("Loading Skyfield data...")
    ts = load.timescale()
    eph = load('de441.bsp') 
    earth = eph['earth']
    kyoto = wgs84.latlon(35.020119, 135.744544)
    observer = earth + kyoto
    moon = eph['moon']
    return ts, eph, observer, moon, kyoto

def format_ut1_iso(t):
    """SkyfieldのTimeオブジェクトからUT1ベースのISO形式文字列を作成する"""
    y, m, d, h, mn, s = t.ut1_calendar()
    return "{:04d}-{:02d}-{:02d}T{:02d}:{:02d}:{:06.3f}".format(y, m, d, h, mn, s)

def process_moon_phase(target_name, base_shift, data, ts, eph, observer, moon, kyoto):
    """特定の月齢について計算・判定・保存を行う (UT1ベース)"""
    results = []
    print(f"\n--- Processing {target_name} (Shift: {base_shift}) [UT1 Mode] - Senmyo Month 08 Only ---")
    
    total_entries = len(data)
    for i, entry in enumerate(data):
        if i % 100 == 0:  # 抽出後のデータ数は少ないため、進捗表示の間隔を調整
            print(f"  Progress: {i}/{total_entries}")

        base_date = datetime.strptime(entry['gregorian_date'], '%Y-%m-%d')
        shift = base_shift + entry['shinsaku'] + entry['offset']
        target_date = base_date + timedelta(days=shift)

        t0 = ts.ut1(target_date.year, target_date.month, target_date.day, 0)
        t1 = ts.ut1(target_date.year, target_date.month, target_date.day, 23, 59, 59)
        
        f = almanac.sunrise_sunset(eph, kyoto)
        t_events, y_events = almanac.find_discrete(t0, t1, f)
        
        sunset_times = [t for t, y in zip(t_events, y_events) if y == 0]
        
        if sunset_times:
            t_sunset = sunset_times[0]
            astrometric = observer.at(t_sunset).observe(moon)
            alt, az, _ = astrometric.apparent().altaz(temperature_C=15.0, pressure_mbar=1013.0)
            
            moon_az = az.degrees
            moon_alt = alt.degrees
            
            skyline_limit = get_skyline_altitude(moon_az)
            is_above = 1 if moon_alt > skyline_limit else 0
            
            # 15分後の判定
            jd_15min = t_sunset.ut1 + (15.0 / 1440.0)
            t_15min = ts.ut1_jd(jd_15min)
            
            astrometric_15 = observer.at(t_15min).observe(moon)
            alt_15, az_15, _ = astrometric_15.apparent().altaz(temperature_C=15.0, pressure_mbar=1013.0)
            
            is_above_15 = 1 if alt_15.degrees > get_skyline_altitude(az_15.degrees) else 0
            is_pink = 1 if (0.0 <= moon_alt <= 3.5) and (is_above_15 == 1) else 0
            
            ut1_iso_string = format_ut1_iso(t_sunset)

            results.append({
                'gregorian_date': target_date.strftime('%Y-%m-%d'),
                'sunset_time': ut1_iso_string,
                'az': moon_az,
                'alt': moon_alt,
                'skyline_limit_alt': skyline_limit,
                'is_above_skyline': is_above,
                'is_pink': is_pink,
                'senmyo_month': entry['old_month']
            })

    csv_filename = f'{target_name}_month_08_s.csv'
    df_res = pd.DataFrame(results)
    df_res.to_csv(csv_filename, index=False)
    print(f"  Saved data to {csv_filename} ({len(df_res)} records)")

def main():
    json_file = 'senmyo.json'
    if not os.path.exists(json_file):
        print(f"Error: {json_file} not found.")
        return

    with open(json_file, 'r') as f:
        all_data = json.load(f)

    # 宣明暦08月（閏を除く）のみに絞り込む
    data = [entry for entry in all_data if entry['old_month'] == 8 and entry['is_leap'] == 0]
    print(f"Filtered data: {len(data)} records found for Senmyo Month 08.")

    ts, eph, observer, moon, kyoto = setup_skyfield()

    # 各月齢の処理
    phases = [
        ('14_ya', 13),
        ('15_ya', 14),
        ('16_ya', 15),
        ('17_ya', 16)
    ]

    for name, shift in phases:
        process_moon_phase(name, shift, data, ts, eph, observer, moon, kyoto)

if __name__ == '__main__':
    main()