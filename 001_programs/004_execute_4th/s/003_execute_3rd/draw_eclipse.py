import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import os
plt.rcParams['font.family'] = 'Times New Roman'
plt.rcParams['mathtext.fontset'] = 'stix'
# --- 設定 ---
SKYLINE_PATH = 'skyline_s.csv'
INPUT_CSV = 'eclipse_s.csv'
OUTPUT_NAME = 'eclipse_s.pdf'

# スカイライン読み込み
if os.path.exists(SKYLINE_PATH):
    skyline_df = pd.read_csv(SKYLINE_PATH).sort_values('bin')
    # 表示範囲を東側に絞る（0°〜180°）
    skyline_df = skyline_df[(skyline_df['bin'] >= 0) & (skyline_df['bin'] <= 180)]
else:
    skyline_df = pd.DataFrame({'bin': [0, 180], 'Max_Elevation_Angle_deg': [0, 0]})

def project_ortho(az_deg, alt_deg):
    """東(az=90, alt=0)を中心とした正射影変換"""
    az_rad = np.radians(az_deg)
    alt_rad = np.radians(alt_deg)
    x = np.cos(alt_rad) * np.sin(az_rad - np.radians(90))
    y = np.sin(alt_rad)
    return x, y

def main():
    if not os.path.exists(INPUT_CSV):
        print(f"Error: {INPUT_CSV} not found.")
        return

    # 1. データの読み込み
    df = pd.read_csv(INPUT_CSV)
    
    # 2. 図の準備 (1つだけのプロットなので .flatten() は不要)
    fig, ax = plt.subplots(figsize=(10, 10))

    # 3. データの投影
    # カラム名は前回の「Standalone CSV」仕様に基づいています
    df_proj_x, df_proj_y = project_ortho(df['az'], df['alt'])
    
    # 属性フィルタ
    pink_idx = df['is_pink'] == 1
    above_idx = (df['is_above_skyline'] == 1) & (df['is_pink'] == 0)
    below_idx = (df['is_above_skyline'] == 0) & (df['is_pink'] == 0)

    # 4. 散布図のプロット
    ax.scatter(df_proj_x[below_idx], df_proj_y[below_idx], s=10, alpha=0.3, color='navy', marker='.', label='Below Skyline')
    ax.scatter(df_proj_x[above_idx], df_proj_y[above_idx], s=10, alpha=0.7, color='orange', marker='.', label='Above Skyline')
    ax.scatter(df_proj_x[pink_idx], df_proj_y[pink_idx], s=10, alpha=0.8, color='hotpink', marker='.', label='With Venus Belt')

    # スカイラインのプロット
    sky_x, sky_y = project_ortho(skyline_df['bin'], skyline_df['Max_Elevation_Angle_deg'])
    ax.plot(sky_x, sky_y, color='green', linewidth=0.8, label='Skyline', zorder=5)

    # --- 補助線の描画 (0, 20, 40, 60, 80度) ---
    for alt_g in [0, 20, 40, 60, 80]:
        az_range = np.linspace(0, 180, 100)
        gx, gy = project_ortho(az_range, np.full_like(az_range, alt_g))
        ax.plot(gx, gy, color='gray', linestyle=':', linewidth=1, alpha=0.5)
        ax.text(-1.02*np.cos(np.radians(alt_g)), 1.02*np.sin(np.radians(alt_g)), f'{alt_g}°', 
                 color='black', fontsize=12, ha='right', va='center')

    # 方位線 (N, NE, E, SE, S)
    for az_g, label in zip([0, 45, 90, 135, 180], ['N', 'NE', 'E', 'SE', 'S']):
        alt_range = np.linspace(0, 90, 50)
        gx, gy = project_ortho(np.full_like(alt_range, az_g), alt_range)
        ax.plot(gx, gy, color='gray', linestyle=':', linewidth=1, alpha=0.5)
        lx, ly = project_ortho(az_g, -2)
        ax.text(lx, ly, label, ha='center', fontweight='bold')

    # 外周
    theta = np.linspace(0, 2*np.pi, 150)
    ax.plot(np.cos(theta), np.sin(theta), color='gray', linestyle='--', linewidth=1.6, alpha=0.5)

    # 5. 仕上げ
    ax.set_aspect('equal')
    ax.axis('off')
    #ax.set_title(f"Moon Position at Sunset (Visible Eclipses Only)\nTotal Eclipses Analyzed: {len(df)}", fontsize=14)
    
    # 凡例
    lgnd = ax.legend(loc='lower center', ncol=4, bbox_to_anchor=(0.5, -0.05), frameon=True)
    for handle in lgnd.legend_handles:
        if hasattr(handle, 'set_sizes'): handle.set_sizes([50])

    plt.tight_layout()
    plt.savefig(OUTPUT_NAME, dpi=600)
    print(f"Saved combined plot to {OUTPUT_NAME}")

if __name__ == '__main__':
    main()