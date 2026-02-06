import os
import glob
import numpy as np
import matplotlib.pyplot as plt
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
    """GSI GML(DEM)ファイルを解析し、座標範囲と標高データを返す"""
    try:
        tree = ET.parse(xml_path)
        root = tree.getroot()
        ns = {'gml': 'http://www.opengis.net/gml/3.2', 'fgd': 'http://fgd.gsi.go.jp/spec/2008/FGD_GMLSchema'}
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
        w, h = high[0] - low[0] + 1, high[1] - low[1] + 1

        tuple_list = dem.find('.//gml:tupleList', ns).text.strip().split('\n')
        elevations = []
        for line in tuple_list:
            if ',' in line:
                try:
                    val = float(line.split(',')[1])
                    elevations.append(val if val > -100 else np.nan)
                except: elevations.append(np.nan)
            else: elevations.append(np.nan)
        
        arr = np.array(elevations)
        return {'min_lat': min_lat, 'max_lat': max_lat, 'min_lon': min_lon, 'max_lon': max_lon,
                'width': w, 'height': h, 'data': arr.reshape((h, w))} if len(arr) == w*h else None
    except: return None

def add_north_arrow(ax, location=(0.92, 0.90), size=0.05):
    x, y = location
    verts = [
        (x, y + size),          # Top (N)
        (x + size/3.5, y),        # Bottom Right
        (x, y + size/6),        # Bottom Center (Indent)
        (x - size/3.5, y)         # Bottom Left
    ]
    
    poly = plt.Polygon(verts, facecolor='white', edgecolor='black', 
                       transform=ax.transAxes, zorder=10)
    ax.add_patch(poly)
    
    ax.text(x, y + size, 'N', transform=ax.transAxes, 
            ha='center', va='bottom', fontsize=14, fontweight='bold', zorder=10)
    
def add_scale_bar(ax, lat, lon_range, length_km=1.0):
    km_per_deg_lon = (DEG_TO_M / 1000.0) * np.cos(np.radians(lat))
    scale_lon_width = length_km / km_per_deg_lon
    x_end = 0.95
    x_start = x_end - (scale_lon_width / lon_range)
    y_pos = 0.05
    ax.plot([x_start, x_end], [y_pos, y_pos], color='black', transform=ax.transAxes, linewidth=2)
    ax.text((x_start + x_end)/2, y_pos + 0.02, f"{length_km} km", transform=ax.transAxes, ha='center', va='bottom', fontsize=10, fontweight='bold')

def decimal_to_dms(deg):
    """十進法度を度分秒(DMS)文字列に変換する"""
    d = int(deg)
    m_float = (abs(deg) - abs(d)) * 60
    m = int(m_float)
    s = (m_float - m) * 60
    return f"{d}°{m:02d}'{s:05.2f}\""

def main():
    base_dir = r"C:\Users\[USERNAME]\Pictures\moon\Final_Report_Analysis\004_geography" #[USERNAME]を変更
    xml_files = glob.glob(os.path.join(base_dir, "FG-GML-*-dem10b-*.xml"))
    if not xml_files: return

    obs_points = [
        {"name": "P1", "lat": 35.020119, "lon": 135.744544}, # 紫宸殿跡
        {"name": "P2", "lat": 35.026636, "lon": 135.798231}  # 向月台
    ]
    tiles = []
    g_min_lat, g_max_lat, g_min_lon, g_max_lon = float('inf'), float('-inf'), float('inf'), float('-inf')

    for f in xml_files:
        t = parse_gml_dem(f)
        if t:
            tiles.append(t)
            g_min_lat, g_max_lat = min(g_min_lat, t['min_lat']), max(g_max_lat, t['max_lat'])
            g_min_lon, g_max_lon = min(g_min_lon, t['min_lon']), max(g_max_lon, t['max_lon'])

    ref = tiles[0]
    res_lat = (ref['max_lat'] - ref['min_lat']) / ref['height']
    res_lon = (ref['max_lon'] - ref['min_lon']) / ref['width']
    H, W = int(np.round((g_max_lat - g_min_lat) / res_lat)), int(np.round((g_max_lon - g_min_lon) / res_lon))
    merged_dem = np.full((H, W), np.nan)

    for t in tiles:
        y = int(np.round((g_max_lat - t['max_lat']) / res_lat))
        x = int(np.round((t['min_lon'] - g_min_lon) / res_lon))
        h, w = t['data'].shape
        y_e, x_e = min(y + h, H), min(x + w, W)
        hp, wp = y_e - y, x_e - x
        if hp > 0 and wp > 0: merged_dem[y:y_e, x:x_e] = t['data'][:hp, :wp]

    # --- レイキャスト版と同じ補間ロジックを適用 ---
    lats = np.linspace(g_max_lat, g_min_lat, H)
    lons = np.linspace(g_min_lon, g_max_lon, W)
    # NaNを0で埋めて補間関数を作成
    interp_func = RegularGridInterpolator((lats, lons), np.nan_to_num(merged_dem, 0), 
                                         bounds_error=False, fill_value=0)
    

    fig, ax = plt.subplots(figsize=(10, 6))
    center_lat = (g_min_lat + g_max_lat) / 2
    aspect = 1.0 / np.cos(np.radians(center_lat))
    img = ax.imshow(merged_dem, cmap='terrain', origin='upper', 
                    extent=[g_min_lon, g_max_lon, g_min_lat, g_max_lat], aspect=aspect)
    
    plt.colorbar(img, label='Elevation (m)')
    
    # --- 修正点2: 観測点をループでプロット ---
    for pt in obs_points:
        elev = interp_func([pt['lat'], pt['lon']])[0]
        ax.plot(pt['lon'], pt['lat'], marker='x', color='red', markersize=8, markeredgewidth=2)
        ax.text(pt['lon'], pt['lat'], f"  {pt['name']}", 
                color='black', fontsize=10, fontweight='bold', ha='left', va='bottom')
        print(elev, " m")

    add_north_arrow(ax)
    add_scale_bar(ax, center_lat, (g_max_lon - g_min_lon), length_km=1.0)

    plt.xlabel("Longitude")
    plt.ylabel("Latitude")
    plt.grid(True, linestyle='--', alpha=0.5)
    plt.savefig("map.pdf", dpi=600)

    # --- コンソールへの座標範囲出力 (追記部分) ---
    print("-" * 30)
    print("Map Coordinate Range (DMS):")
    print(f"Latitude:  {decimal_to_dms(g_min_lat)} to {decimal_to_dms(g_max_lat)}")
    print(f"Longitude: {decimal_to_dms(g_min_lon)} to {decimal_to_dms(g_max_lon)}")
    print("-" * 30)

if __name__ == "__main__":
    main()