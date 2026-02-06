import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patheffects as path_effects
import numpy as np
import os
plt.rcParams['font.family'] = 'Times New Roman'
plt.rcParams['mathtext.fontset'] = 'stix'
# --- 設定: スカイラインデータの読み込み ---
SKYLINE_PATH = 'skyline_k.csv'

if os.path.exists(SKYLINE_PATH):
    skyline_df = pd.read_csv(SKYLINE_PATH).sort_values('bin')
    skyline_df = skyline_df[(skyline_df['bin'] >= 0) & (skyline_df['bin'] <= 180)]
else:
    print(f"Warning: {SKYLINE_PATH} not found. Using 0 degrees as default skyline.")
    skyline_df = pd.DataFrame({'bin': [0, 180], 'Max_Elevation_Angle_deg': [0, 0]})

def project_ortho(az_deg, alt_deg):
    """
    正射影変換: 東(az=90, alt=0)を中央にする。
    x = cos(alt) * sin(az - 90)
    y = sin(alt)
    """
    az_rad = np.radians(az_deg)
    alt_rad = np.radians(alt_deg)
    
    # 東を基準(0)とした方位角の差
    x = np.cos(alt_rad) * np.sin(az_rad - np.radians(90))
    y = np.sin(alt_rad)
    return x, y

def create_plot(ax, df, df_2026, night_label):
    """
    プロット作成: 指定された ax に対して、東を正面に据えた正射影で描画する。
    """
    # 歴史データの投影計算
    df_proj_x, df_proj_y = project_ortho(df['az'], df['alt'])
    
    # 属性ごとのフィルタ
    pink_idx = df['is_pink'] == 1
    above_idx = (df['is_above_skyline'] == 1) & (df['is_pink'] == 0)
    below_idx = (df['is_above_skyline'] == 0) & (df['is_pink'] == 0)
    
    # 散布図のプロット
    ax.scatter(df_proj_x[below_idx], df_proj_y[below_idx], s=5, alpha=0.3, color='navy', marker='.', linewidths=0, label='Below Skyline')
    ax.scatter(df_proj_x[above_idx], df_proj_y[above_idx], s=5, alpha=0.7, color='orange', marker='.', linewidths=0, label='Above Skyline')
    ax.scatter(df_proj_x[pink_idx], df_proj_y[pink_idx], s=5, alpha=0.8, color='hotpink', marker='.', linewidths=0, label='With Venus Belt')
    
    # スカイラインの投影とプロット
    sky_x, sky_y = project_ortho(skyline_df['bin'], skyline_df['Max_Elevation_Angle_deg'])
    ax.plot(sky_x, sky_y, color='green', linewidth=0.5, label='Skyline', zorder=5)
    
    # --- 2026年のデータを重ね書き (赤★) ---
    if df_2026 is not None and not df_2026.empty:
        m2026_x, m2026_y = project_ortho(df_2026['az'], df_2026['alt'])
        ax.scatter(m2026_x, m2026_y, marker='*', color='red', s=50, edgecolors='white', linewidths=0.5, label='2026/01 Moon', zorder=10)
        
        # 2026年の地点に日付テキストを添える
        for i, row in df_2026.iterrows():
            ax.text(m2026_x[i] + 0.02, m2026_y[i] + 0.02, str(row['gregorian_date']), 
                     color='red', fontsize=14, zorder=11, fontweight='bold',
                     path_effects=[path_effects.withStroke(linewidth=0.5, foreground='white')])

    # --- 補助線の描画 ---
    # 1. 高度線 (水平な曲線)
    for alt_g in [0, 20, 40, 60, 80]:
        az_range = np.linspace(0, 180, 100)
        gx, gy = project_ortho(az_range, np.full_like(az_range, alt_g))
        if alt_g == 0:
            ax.plot(gx, gy, color='black', linewidth=1.0, alpha=0.6) # 地平線
        else:
            ax.plot(gx, gy, color='gray', linestyle=':', linewidth=0.5, alpha=0.5)
        
        # 高度ラベルを左の円周付近に配置
        ax.text(-1.02*np.cos(np.radians(alt_g)), 1.02*np.sin(np.radians(alt_g)), f'{alt_g}°', 
                 color='black', fontsize=9, ha='right', va='center')

    # 2. 方位線 (縦方向の曲線)
    az_label_map = {0: 'N', 45: 'NE', 90: 'E', 135: 'SE', 180: 'S'}
    
    for az_g in [0, 22.5, 45, 67.5, 90, 112.5, 135, 157.5, 180]:
        alt_range = np.linspace(0, 90, 50)
        gx, gy = project_ortho(np.full_like(alt_range, az_g), alt_range)
        ax.plot(gx, gy, color='gray', linestyle=':', linewidth=0.5, alpha=0.5)
        
        label_text = az_label_map.get(az_g, "") 
        if label_text:
            label_x, label_y = project_ortho(az_g, -4) # 少し下に配置
            ax.text(label_x, label_y, label_text, 
                     color='black', fontsize=10, ha='center', fontweight='bold')

    # 外周（半球の縁）
    theta = np.linspace(0, 2*np.pi, 150)
    ax.plot(np.cos(theta), np.sin(theta), color='gray', linestyle='--', linewidth=0.8, alpha=0.5)
    
    # 軸の設定
    ax.set_aspect('equal', adjustable='box')
    ax.axis('off') 
    
    # 方角・天頂のラベル
    ax.text(0, 1.01, 'Zenith', ha='center', va='bottom', fontweight='bold', fontsize=9)
    # サブプロットの識別用ラベル（タイトルの代わりとして左上に配置）
    ax.text(-0.95, 0.95, night_label.replace("_ya", "th Night"), fontsize=11, fontweight='bold')

    # タイトルは廃止（コメントアウト）
    # ax.set_title(f'Moon Position at Sunset: {night_label.replace("_", "-")}', fontsize=12)
    
    # 凡例の設定（右下に集約）
    #lgnd = ax.legend(loc='lower right', scatterpoints=1, frameon=True, fontsize=8)
    #for handle in lgnd.legend_handles:
    #    if hasattr(handle, 'set_sizes'):
    #        handle.set_sizes([30])

def main():
    nights = ['14_ya', '15_ya', '16_ya', '17_ya']
    
    # 1枚の図（2x2）を準備
    fig, axes = plt.subplots(2, 2, figsize=(10, 11))
    axes_flat = axes.flatten()

    for i, night in enumerate(nights):
        ax = axes_flat[i]
        hist_csv = f'{night}_k.csv'
        data_2026_csv = f'{night}_2026_k.csv'
        
        if os.path.exists(hist_csv):
            print(f"Processing {night}...")
            df_hist = pd.read_csv(hist_csv)
            
            df_2026 = None
            if os.path.exists(data_2026_csv):
                df_2026 = pd.read_csv(data_2026_csv)
            else:
                print(f"  Warning: {data_2026_csv} not found.")

            create_plot(ax, df_hist, df_2026, night)
        else:
            print(f"Warning: {hist_csv} not found. Skipping {night}...")
            ax.axis('off')

# 1. 最初のサブプロットからハンドルとラベルを取得
    handles, labels = axes_flat[0].get_legend_handles_labels()
    
    # 2. 共通の凡例を作成し、戻り値を変数 'lgnd' に格納
    lgnd = fig.legend(handles, labels, loc='lower center', ncol=3, 
                      fontsize=10, scatterpoints=1, frameon=True)

    # 3. 凡例オブジェクト内のマーカーサイズだけを調整
    for handle in lgnd.legend_handles:
        if hasattr(handle, 'set_sizes'):
            handle.set_sizes([50]) # 凡例の中だけを大きくする

    # レイアウトの調整（凡例が重ならないように下部に余白を作る）
    plt.tight_layout(rect=[0, 0.05, 1, 1])
    output_combined_name = '14_17_k.pdf'
    plt.savefig(output_combined_name, dpi=600)
    plt.close()
    print(f"Saved combined plot to {output_combined_name}")

if __name__ == '__main__':
    main()