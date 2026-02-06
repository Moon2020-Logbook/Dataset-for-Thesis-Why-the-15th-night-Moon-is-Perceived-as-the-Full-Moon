import pandas as pd
import numpy as np
from datetime import datetime
from skyfield.api import load, wgs84
from skyfield import almanac
import os
import re

# --- 設定 ---
SKYLINE_PATH = 'skyline_s.csv'
ECLIPSE_DATA_PATH = 'eclipse_results.txt'
OUTPUT_FILENAME = 'eclipse_analysis_results.csv'
PLOT_FILENAME = 'eclipse_s.csv' # プロット用ファイル名

# スカイラインデータの読み込み
if os.path.exists(SKYLINE_PATH):
    skyline_df = pd.read_csv(SKYLINE_PATH).sort_values('bin')
else:
    skyline_df = pd.DataFrame({'bin': [0, 180, 360], 'Max_Elevation_Angle_deg': [0, 0, 0]})

def get_skyline_altitude(az_deg):
    az_deg = az_deg % 360
    return np.interp(az_deg, skyline_df['bin'], skyline_df['Max_Elevation_Angle_deg'])

def setup_skyfield():
    ts = load.timescale()
    eph = load('de441.bsp')
    earth = eph['earth']
    kyoto = wgs84.latlon(35.020119, 135.744544)
    observer = earth + kyoto
    moon = eph['moon']
    return ts, eph, observer, moon, kyoto

def format_ut1_iso(t):
    y, m, d, h, mn, s = t.ut1_calendar()
    return "{:04d}-{:02d}-{:02d}T{:02d}:{:02d}:{:06.3f}".format(y, m, d, h, mn, s)

def parse_eclipse_file(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 修正済み正規表現
    # source 2などのタグや閉じカッコが含まれるケースに対応
    pattern = re.compile(r'(\d{4}-\d{2}-\d{2})\s*(?:\))?\s*(\d{2}:\d{2}:\d{2})')
    matches = pattern.findall(content)
    
    timestamps = []
    for date_part, time_part in matches:
        timestamps.append(f"{date_part} {time_part}")
    return timestamps

def process_eclipse_event(dt_str, ts, eph, observer, moon, kyoto):
    try:
        dt_eclipse = datetime.strptime(dt_str, '%Y-%m-%d %H:%M:%S')
    except ValueError:
        return None

    t_eclipse = ts.ut1(dt_eclipse.year, dt_eclipse.month, dt_eclipse.day, 
                       dt_eclipse.hour, dt_eclipse.minute, dt_eclipse.second)
    
    astrometric_eclipse = observer.at(t_eclipse).observe(moon)
    alt_e, az_e, _ = astrometric_eclipse.apparent().altaz(temperature_C=15.0, pressure_mbar=1013.0)
    
    moon_az_eclipse = az_e.degrees
    moon_alt_eclipse = alt_e.degrees
    skyline_limit_eclipse = get_skyline_altitude(moon_az_eclipse)
    is_eclipse_above = 1 if moon_alt_eclipse > skyline_limit_eclipse else 0
    
    result = {
        'eclipse_time_ut1': format_ut1_iso(t_eclipse),
        'eclipse_az': moon_az_eclipse,
        'eclipse_alt': moon_alt_eclipse,
        'eclipse_skyline_limit': skyline_limit_eclipse,
        'is_eclipse_visible_above_mountains': is_eclipse_above,
        # プロット用項目
        'gregorian_date': dt_eclipse.strftime('%Y-%m-%d'),
        'sunset_time': None,
        'az': None,
        'alt': None,
        'skyline_limit_alt': None,
        'is_above_skyline': 0,
        'is_pink': 0
    }
    
    if is_eclipse_above:
        t0 = ts.ut1(dt_eclipse.year, dt_eclipse.month, dt_eclipse.day, 0)
        t1 = ts.ut1(dt_eclipse.year, dt_eclipse.month, dt_eclipse.day, 23, 59, 59)
        f = almanac.sunrise_sunset(eph, kyoto)
        t_events, y_events = almanac.find_discrete(t0, t1, f)
        sunset_times = [t for t, y in zip(t_events, y_events) if y == 0]
        
        if sunset_times:
            t_sunset = sunset_times[0]
            astrometric_s = observer.at(t_sunset).observe(moon)
            alt_s, az_s, _ = astrometric_s.apparent().altaz(temperature_C=15.0, pressure_mbar=1013.0)
            
            skyline_limit_sunset = get_skyline_altitude(az_s.degrees)
            
            # 15分後の判定
            jd_15min = t_sunset.ut1 + (15.0 / 1440.0)
            t_15min = ts.ut1_jd(jd_15min)
            astrometric_15 = observer.at(t_15min).observe(moon)
            alt_15, _ , _ = astrometric_15.apparent().altaz(temperature_C=15.0, pressure_mbar=1013.0)
            is_above_15 = 1 if alt_15.degrees > get_skyline_altitude(astrometric_15.apparent().altaz()[1].degrees) else 0

            is_pink = 1 if (0.0 <= alt_s.degrees <= 3.5) and (is_above_15 == 1) else 0
            
            # プロット用データの更新
            y, m, d, h, mn, s = t_sunset.ut1_calendar()
            result['sunset_time'] = "{:02d}:{:02d}:{:02d}".format(h, mn, int(s))
            result['az'] = az_s.degrees
            result['alt'] = alt_s.degrees
            result['skyline_limit_alt'] = skyline_limit_sunset
            result['is_above_skyline'] = 1 if alt_s.degrees > skyline_limit_sunset else 0
            result['is_pink'] = is_pink
            
    return result

def main():
    if not os.path.exists(ECLIPSE_DATA_PATH):
        return

    ts, eph, observer, moon, kyoto = setup_skyfield()
    timestamps = parse_eclipse_file(ECLIPSE_DATA_PATH)
    
    results = []
    for dt_str in timestamps:
        res = process_eclipse_event(dt_str, ts, eph, observer, moon, kyoto)
        if res:
            results.append(res)

    if results:
        df_all = pd.DataFrame(results)
        
        # 1. 解析用フルデータ
        df_all.to_csv(OUTPUT_FILENAME, index=False)
        
        # 2. プロット用データ (山稜より上に日食が見えた日の日没データのみ)
        plot_cols = ['gregorian_date', 'sunset_time', 'az', 'alt', 'skyline_limit_alt', 'is_above_skyline', 'is_pink']
        df_plot = df_all[df_all['is_eclipse_visible_above_mountains'] == 1][plot_cols]
        df_plot.to_csv(PLOT_FILENAME, index=False)
        
        print(f"Saved plotting data to {PLOT_FILENAME}")

if __name__ == '__main__':
    main()