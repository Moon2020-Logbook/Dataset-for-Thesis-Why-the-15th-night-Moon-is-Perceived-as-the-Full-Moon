from skyfield.api import load
from skyfield import eclipselib
import datetime

def calculate_and_save_eclipses(input_file, output_file):
    # 1. セットアップとデータのロード
    ts = load.timescale()
    # 紀元前13200年から西暦17191年までカバーするエフェメリス
    eph = load('de441.bsp') 
    eph.segments = [
    s for s in eph.segments
    if s.spk_segment.start_jd == -3100015.5
]
# 2. ファイルの読み込みと書き込み準備
    with open(input_file, 'r', encoding='utf-8') as f_in, \
         open(output_file, 'w', encoding='utf-8') as f_out:
        
        lines = f_in.readlines()
        
        # ヘッダーの作成
        print(end='') # 進行状況確認用に画面にも表示
        
        # 3. 各行を処理
        for line in lines[1:]:
            parts = line.strip().split('\t')
            if len(parts) < 2:
                continue
                
            date_str = parts[0]
            eclipse_type = parts[1]
            
            try:
                y, m, d = map(int, date_str.split('-'))
                
                # 指定日の前後1日（計2日間）を検索範囲とする
                t_start = ts.ut1(y, m, d - 1)
                t_end = ts.ut1(y, m, d + 1)

                # 食最大時刻の計算
                t_max_list, y_vals, details = eclipselib.lunar_eclipses(t_start, t_end, eph)

                if t_max_list:
                    t_max = t_max_list[0]
                    ut1_time = t_max.ut1_strftime('%Y-%m-%d %H:%M:%S')
                    result_line = f"{ut1_time}\n"
                else:
                    result_line = f"{date_str:<12}\t{eclipse_type:<5}\tNo eclipse found\n"
                
                # ファイル保存と画面表示
                f_out.write(result_line)
                print(result_line, end='')

            except Exception as e:
                error_msg = f"{date_str:<12}\tError processing: {e}\n"
                f_out.write(error_msg)
                continue

    print(f"\n完了！ 結果は {output_file} に保存されました。")

if __name__ == "__main__":
    # [cite_start]入力ファイル: eclipse_extracted.txt [cite: 1]
    # 出力ファイル: eclipse_results.txt
    calculate_and_save_eclipses('eclipse_extracted.txt', 'eclipse_results.txt')