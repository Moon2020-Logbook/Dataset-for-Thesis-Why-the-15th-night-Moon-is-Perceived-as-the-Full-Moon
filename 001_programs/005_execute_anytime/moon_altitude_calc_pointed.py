from skyfield.api import load, wgs84
from datetime import datetime, timezone, timedelta

def calculate_moon_position():
    # データのロード
    ts = load.timescale()
    eph = load('de440.bsp')  # 標準的なエフェメリス
    earth = eph['earth']
    moon = eph['moon']

    lat=35.606
    lon=139.684

    location = wgs84.latlon(lat, lon)
    observer = earth + location

    # 指定日時の設定
    jst_zone = timezone(timedelta(hours=9))
    target_time_jst = datetime(2026, 1, 2, 15, 50, 54, tzinfo=jst_zone)
    t = ts.from_datetime(target_time_jst)

    # 月の観測
    astrometric = observer.at(t).observe(moon)
    
    # 大気の影響あり (1013 hPa, 15度)
    # Skyfieldのaltaz()メソッドは、温度と気圧を指定すると大気屈折を計算します
    alt, az, _ = astrometric.apparent().altaz(temperature_C=15.0, pressure_mbar=1013.0)

    # 結果の表示
    print(f"日時 (JST): {target_time_jst}")
    print(f"地点: 北緯{lat:.3f}, 東経{lon:.3f}")
    print("-" * 40)
    print(f" 大気屈折あり (1013hPa, 15℃)")
    print(f"  高度 (Altitude): {alt.degrees:.1f}°")
    print(f"  方位 (Azimuth):  {az.degrees:.1f}°")
    print("-" * 40)

if __name__ == "__main__":
    calculate_moon_position()