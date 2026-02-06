import os
import glob
import numpy as np
import matplotlib.pyplot as plt
import pandas as pd
import xml.etree.ElementTree as ET
from scipy.interpolate import RegularGridInterpolator
plt.rcParams['font.family'] = 'Times New Roman'
plt.rcParams['mathtext.fontset'] = 'stix'
a = 6378137.0  # 長半径
f_inv = 298.257222101  # 逆扁平率
f = 1 / f_inv
b = a * (1 - f)  # 短半径

# 2. 等体積球半径 R の算出
R = (a**2 * b)**(1/3)

# 3. 屈折係数（国土地理院準拠）
k = 0.133

# 4. 1度あたりの距離と曲率補正の計算
DEG_TO_M = (2 * np.pi * R) / 360.0

def parse_gml_dem(xml_path):
    """GML(DEM)ファイルを解析して標高データと範囲を返す"""
    try:
        tree = ET.parse(xml_path)
        root = tree.getroot()
        ns = {
            'gml': 'http://www.opengis.net/gml/3.2',
            'fgd': 'http://fgd.gsi.go.jp/spec/2008/FGD_GMLSchema'
        }
        dem = root.find('.//fgd:DEM', ns)
        if dem is None: return None

        envelope = dem.find('.//gml:Envelope', ns)
        lower = envelope.find('gml:lowerCorner', ns).text.split()
        upper = envelope.find('gml:upperCorner', ns).text.split()
        min_lat, min_lon = float(lower[0]), float(lower[1])
        max_lat, max_lon = float(upper[0]), float(upper[1])

        grid_env = dem.find('.//gml:GridEnvelope', ns)
        low = [int(x) for x in grid_env.find('gml:low', ns).text.split()]
        high = [int(x) for x in grid_env.find('gml:high', ns).text.split()]
        w = high[0] - low[0] + 1
        h = high[1] - low[1] + 1

        tuple_list = dem.find('.//gml:tupleList', ns).text.strip().split('\n')
        elevs = []
        for line in tuple_list:
            if ',' in line:
                try:
                    val = float(line.split(',')[1])
                    if val < -100: val = np.nan
                    elevs.append(val)
                except:
                    elevs.append(np.nan)
            else:
                elevs.append(np.nan)
        
        arr = np.array(elevs)
        if len(arr) == w*h:
            arr = arr.reshape((h, w))
            return {
                'min_lat': min_lat, 'max_lat': max_lat,
                'min_lon': min_lon, 'max_lon': max_lon,
                'data': arr
            }
        else:
            return None
    except Exception as e:
        print(f"Error reading {xml_path}: {e}")
        return None

def main():
    # 1. ファイル読み込み設定
    base_dir = r"C:\Users\[USERNAME]\Pictures\moon\Final_Report_Analysis\004_geography" # 適切なディレクトリに設定
    search_pattern = os.path.join(base_dir, "FG-GML-*-dem10b-*.xml")
    files = glob.glob(search_pattern)
    
    if not files:
        print("XML file not found.")
        return

    tiles = []
    for f in files:
        t = parse_gml_dem(f)
        if t: tiles.append(t)
    
    if not tiles:
        print("No valid data loaded.")
        return

    # 2. 全体グリッドの結合
    g_min_lat = min(t['min_lat'] for t in tiles)
    g_max_lat = max(t['max_lat'] for t in tiles)
    g_min_lon = min(t['min_lon'] for t in tiles)
    g_max_lon = max(t['max_lon'] for t in tiles)

    ref = tiles[0]
    res_lat = (ref['max_lat'] - ref['min_lat']) / ref['data'].shape[0]
    res_lon = (ref['max_lon'] - ref['min_lon']) / ref['data'].shape[1]

    H = int(np.round((g_max_lat - g_min_lat) / res_lat))
    W = int(np.round((g_max_lon - g_min_lon) / res_lon))
    
    print(f"Merged Grid Size: {H}x{W}")
    dem_full = np.full((H, W), np.nan)

    for t in tiles:
        y = int(np.round((g_max_lat - t['max_lat']) / res_lat))
        x = int(np.round((t['min_lon'] - g_min_lon) / res_lon))
        h, w = t['data'].shape
        y_end = min(y + h, H)
        x_end = min(x + w, W)
        hp, wp = y_end - y, x_end - x
        if hp > 0 and wp > 0:
            dem_full[y:y_end, x:x_end] = t['data'][:hp, :wp]

    # 補間関数の作成 (レイ・キャスティング用)
    lats = np.linspace(g_max_lat, g_min_lat, H)
    lons = np.linspace(g_min_lon, g_max_lon, W)
    # NaNを埋めないと補間が効かないため、便宜上0mで埋める
    interp_func = RegularGridInterpolator((lats, lons), np.nan_to_num(dem_full, 0), 
                                         bounds_error=False, fill_value=0)

    # 3. 観測点の設定
    obs_lat, obs_lon = 35.020119, 135.744544
    obs_z = interp_func([obs_lat, obs_lon])[0]
    obs_view = obs_z + 1.5 
    print(f"Observer Ground: {obs_z:.2f}m, View Height: {obs_view:.2f}m")

    # 4. レイ・キャスティング法によるスカイライン計算
    azimuths = np.arange(0, 360.1, 0.1) # 0.1度刻み
    distances = np.arange(10, 30000, 10) # 10m刻みで30km先まで探索
    
    skyline_angles = []

    print("Calculating skyline via Ray Casting...")
    for az in azimuths:
        # 方位角方向の座標を計算
        rad_az = np.radians(az)
        # 経緯度変換
        d_lat = (distances * np.cos(rad_az)) / DEG_TO_M
        d_lon = (distances * np.sin(rad_az)) / (DEG_TO_M * np.cos(np.radians(obs_lat)))
        
        target_lats = obs_lat + d_lat
        target_lons = obs_lon + d_lon
        
        # 標高をサンプリング
        points = np.stack([target_lats, target_lons], axis=1)
        sampled_z = interp_func(points)
        
        # 地球の曲率補正 (R=等体積球半径)(大気屈折率K=0.133)
        curvature_corr = (distances**2) * (1 - k) / (2 * R) 
        corrected_z = sampled_z - curvature_corr
        
        # 仰角を計算
        angles = np.degrees(np.arctan2(corrected_z - obs_view, distances))
        skyline_angles.append(np.max(angles))

    # 5. 出力
    skyline = pd.Series(index=azimuths, data=skyline_angles)
    skyline.to_csv("skyline_s.csv", index_label="bin", header=["Max_Elevation_Angle_deg"])
    print("Saved skyline_s.csv")

    # グラフ描画
    plt.figure(figsize=(15, 4))
    plt.plot(skyline.index, skyline.values, linewidth=1.2, color='blue')
    plt.xlabel("Azimuth (degrees)")
    plt.ylabel("Elevation Angle (degrees)")
    plt.xlim(0, 360)
    plt.ylim(bottom=0)
    plt.grid(True, linestyle='--', alpha=0.5)
    
    plt.xticks(np.arange(0, 361, 30))
    for a, t in [(0, 'N'), (90, 'E'), (180, 'S'), (270, 'W'), (360, 'N')]:
        plt.text(a, plt.ylim()[0], t, ha='center', va='bottom', fontweight='bold', color='red')

    plt.tight_layout()
    plt.savefig("skyline_s.pdf", dpi=600)
    #plt.show()

if __name__ == "__main__":
    main()