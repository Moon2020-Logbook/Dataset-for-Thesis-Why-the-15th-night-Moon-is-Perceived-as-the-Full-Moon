import csv
import sys
import os 
from decimal import Decimal
from datetime import datetime, timedelta
from typing import List

# 既存モジュールのインポート
try:
    from mean_syzygy_module import get_mean_syzygy, SyzygyEntry
    from solar_correction_module import SolarCorrection
    from lunar_correction_module import LunarCorrection
    from eto_module import calc_eto, EtoResult
    # 節気取得モジュールを追加
    from sekki_for_leap_judge_module import get_24_sekki, SekkiEntry
except ImportError as e:
    print(f"エラー: 必要なモジュールが見つかりません。\n詳細: {e}")
    sys.exit(1)

class SenmyoCsvExporter:
    TOHO = 8400
    SHINSAKU_LIMIT = 6300  # 進朔の閾値

    @classmethod
    def export_year(cls, year: int, filename: str):
        # 1. データの取得
        keisaku_list: List[SyzygyEntry] = get_mean_syzygy(year)
        sekki_list: List[SekkiEntry] = get_24_sekki(year) # 節気データの取得
        
        calendar_rows = []
        detail_rows = []
        sekki_rows = []

        CHUKI_INDEX_TO_MONTH = {
            0: 11,  2: 12,  4: 1,   6: 2,   8: 3,   10: 4,
            12: 5, 14: 6, 16: 7, 18: 8, 20: 9, 22: 10
        }
        # 判定用に節気データを辞書化 (日付文字列 -> 名前)
        # ※同日に節気が来る場合を考慮し、日付文字列をキーにするが、
        #  判定時は「期間内にある中気」を探すため、リスト操作を行う。
        
        # --- Phase 1: 全データの定朔・進朔計算を行い、確定日付リストを作成 ---
        calculated_data = []
        
        for keisaku in keisaku_list:
            sun_corr = SolarCorrection.calculate(
                keisaku.prev_sekki_name, 
                keisaku.diff_eto.daiyo, 
                keisaku.diff_eto.shoyo, 
                detail=False
            )
            moon_corr = LunarCorrection.calculate(year, keisaku.junyo, detail=False)
            total_corr = sun_corr + moon_corr

            keisaku_points = Decimal(keisaku.eto_info.daiyo) * cls.TOHO + keisaku.eto_info.shoyo + 504000
            teisaku_points = keisaku_points + total_corr
            teisaku_res = calc_eto(teisaku_points)

            diff_day = teisaku_res.daiyo - keisaku.eto_info.daiyo
            if diff_day < -50: diff_day += 60
            if diff_day > 50:  diff_day -= 60

            is_shinsaku = int(teisaku_res.shoyo) >= cls.SHINSAKU_LIMIT
            
            final_points = teisaku_points
            if is_shinsaku:
                final_points += cls.TOHO
            
            final_eto_res = calc_eto(final_points)
            
            base_date = datetime.strptime(keisaku.gregorian_date, "%Y-%m-%d")
            final_date_obj = base_date + timedelta(days=diff_day + (1 if is_shinsaku else 0))
            final_date_str = final_date_obj.strftime("%Y-%m-%d")

            calculated_data.append({
                "final_date_obj": final_date_obj,
                "final_date_str": final_date_str,
                "final_eto_res": final_eto_res,
                "teisaku_res": teisaku_res,
                "keisaku": keisaku,
                "sun_corr": sun_corr,
                "moon_corr": moon_corr,
                "total_corr": total_corr,
                "diff_day": diff_day,
                "month_name": "" # 後で埋める
            })

        # --- Phase 2: 月名の判定（閏月判定） ---
        # 各月の期間（朔日〜翌朔日の前日）に含まれる中気を探す
        
        # 節気名リストの再定義（インデックス参照用）
        SEKKI_NAMES = [
            "冬至", "小寒", "大寒", "立春", "雨水", "啓蟄", "春分", "清明", "穀雨", "立夏", "小満", "芒種",
            "夏至", "小暑", "大暑", "立秋", "処暑", "白露", "秋分", "寒露", "霜降", "立冬", "小雪", "大雪"
        ]

        temp_month_infos = []
        for i in range(len(calculated_data)):
            start_date = calculated_data[i]["final_date_obj"].date()
            # 次の月の朔日が終了点（データがない場合は遠い未来とする）
            if i + 1 < len(calculated_data):
                end_date = calculated_data[i+1]["final_date_obj"].date()
            else:
                end_date = start_date + timedelta(days=30) # 仮

            # この期間内にある中気（Chu-ki）を探す
            found_chukis = []
            for s in sekki_list:
                s_date = datetime.strptime(s.gregorian_date, "%Y-%m-%d").date()
                if start_date <= s_date < end_date:
                    try:
                        idx = SEKKI_NAMES.index(s.name)
                        if idx % 2 == 0: # 偶数インデックスが中気
                            found_chukis.append(idx)
                    except ValueError:
                        pass # 冬至(翌年)などの表記ゆれ対応が必要ならここで
            
            temp_month_infos.append({
                "index": i,
                "chukis": found_chukis
            })

        # 月名の割り当て
        # アルゴリズム:
        # 1. 「冬至」を含む月を探し、それを11月とする（アンカー）。
        # 2. アンカーから順方向に決定。
        # 3. アンカーより前があれば逆方向に決定。

        # アンカー探索
        anchor_idx = -1
        for m in temp_month_infos:
            if 0 in m["chukis"]: # 0 = 冬至
                anchor_idx = m["index"]
                break
        
        # アンカーが見つからない場合のフォールバック（通常発生しないが、リスト先頭以前が冬至の場合など）
        # 今回のデータセットでは必ず前年の冬至付近からデータが始まると仮定
        if anchor_idx == -1:
            # 暫定: 最初の月の中気を見て決定する
            pass

        month_assignments = {} # index -> (number, is_leap)

        if anchor_idx != -1:
            # アンカー月をセット
            month_assignments[anchor_idx] = (11, False)

            # 順方向 (アンカーの次から最後まで)
            prev_num = 11
            for i in range(anchor_idx + 1, len(temp_month_infos)):
                chukis = temp_month_infos[i]["chukis"]
                if chukis:
                    # 中気がある場合、その中気に対応する月
                    # 宣明暦では1ヶ月に複数中気が入ることは稀だが、最初のものを採用
                    first_chuki = chukis[0]
                    num = CHUKI_INDEX_TO_MONTH[first_chuki]
                    month_assignments[i] = (num, False)
                    prev_num = num
                else:
                    # 中気がない場合 -> 閏月（前月と同じ数字）
                    month_assignments[i] = (prev_num, True)
            
            # 逆方向 (アンカーの前から先頭まで)
            next_num = 11
            # アンカーが閏月(冬至なし)である可能性は定義上ない(冬至を含む月が11月)。
            # したがってアンカーの一つ前を計算する際、アンカーは「Base」である。
            
            for i in range(anchor_idx - 1, -1, -1):
                chukis = temp_month_infos[i]["chukis"]
                if chukis:
                    # 中気がある
                    last_chuki = chukis[-1]
                    num = CHUKI_INDEX_TO_MONTH[last_chuki]
                    month_assignments[i] = (num, False)
                    next_num = num
                else:
                    # 中気がない -> 閏月
                    # 逆方向の場合、「次の月」の数字が決まっている。
                    # 次が「Base月 X」なら、ここは「閏(X-1)」
                    # 次が「閏月 X」なら、ここは「Base月 X」
                    # ただし、単純に「中気なし=閏」ルール適用なら、
                    # ここは閏月であり、その月番号は「(次の中気あり月番号) - 1」となるはず。
                    
                    target_num = next_num - 1
                    if target_num == 0: target_num = 12
                    month_assignments[i] = (target_num, True)
                    # next_num は更新しない（この月がターゲットの閏月だから、さらに前はターゲットと同じ数字になるはず…
                    # いや、前：Base(10) -> 今：Leap(L10) -> 次：Base(11)
                    # 次が11だとわかっている。今は中気なし。ゆえにL10。
                    # さらに前は？ 中気あり(10)のはず。
                    # よって next_num (案内役) は L10 の次は 10 を期待するので、更新してはいけない？
                    # 違う、next_num変数は「後ろにある確定したBase月」を保持すべき。
                    pass 

        # 結果をフォーマットして格納
        for i, data in enumerate(calculated_data):
            if i in month_assignments:
                num, is_leap = month_assignments[i]
                if is_leap:
                    month_str = f"L{num:02d}"
                else:
                    month_str = f"{num:03d}"
            else:
                month_str = "???"

            data["month_name"] = month_str

            # --- Phase 3: 行データの作成 ---
            
            # --- 第一部：暦のデータ格納 ---
            calendar_rows.append({
                "グレゴリオ暦": data["final_date_str"],
                "月名": data["month_name"], # 【追加】
                "朔日大余": f"{int(data['final_eto_res'].daiyo):02d}",    
                "定朔小余": f"{int(data['teisaku_res'].shoyo):04d}"
            })

            # --- 第二部：詳細のデータ格納 ---
            detail_rows.append({
                "経朔日付": data["keisaku"].gregorian_date,
                "経朔大余": f"{int(data['keisaku'].eto_info.daiyo):02d}", 
                "経朔小余": f"{int(data['keisaku'].eto_info.shoyo):04d}",
                "太陽補正": f"{int(data['sun_corr']):+05d}",         
                "月補正": f"{int(data['moon_corr']):+05d}",              
                "補正合計": f"{int(data['total_corr']):+05d}",           
                "定朔大余": f"{int(data['teisaku_res'].daiyo):02d}",    
                "定朔小余": f"{int(data['teisaku_res'].shoyo):04d}",
                "進退数": f"{int(data['diff_day']):+1d}"     
            })

        # --- 第三部：節気データの作成 ---
        for s in sekki_list:
            sekki_rows.append({
                "グレゴリオ暦": s.gregorian_date,                
                "節気名": s.name,
                "干支名": s.eto_info.eto_name,
                "節気大余": f"{s.eto_info.daiyo:02d}",              # 0埋め2桁
                "節気小余": f"{s.eto_info.shoyo:08.3f}"             # 0埋め4桁+小数3桁(計8文字)
            })

        # --- CSV書き出し ---
        with open(filename, 'w', encoding='utf-8-sig', newline='') as f:
            writer = csv.writer(f)
            
            # 第一部：暦
            writer.writerow(["【第一部：暦】"])
            writer.writerow(["グレゴリオ暦", "月名", "朔日大余", "定朔小余"])
            for row in calendar_rows:
                writer.writerow(row.values())
            
            writer.writerow([]) # 空行
            
            # 第二部：詳細
            writer.writerow(["【第二部：計算詳細】"])
            writer.writerow(["経朔日付", "経朔大余", "経朔小余", "太陽補正", "月補正", "補正合計", "定朔大余", "定朔小余", "進退数"])
            for row in detail_rows:
                writer.writerow(row.values())

            writer.writerow([]) # 空行

            # 第三部：二十四節気（新規追加）
            writer.writerow(["【第三部：二十四節気】"])
            writer.writerow(["節気名", "グレゴリオ暦", "干支", "節気大余", "節気小余"])
            for row in sekki_rows:
                writer.writerow(row.values())

        print(f"ファイル出力完了: {filename}")

    # --- [追加] ---
    @classmethod
    def batch_export(cls, start_year: int, end_year: int, output_dir="log"):
        """
        指定された範囲の年の宣明暦データを一括出力する
        """
        # 出力先ディレクトリの作成
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
            print(f"ディレクトリ '{output_dir}' を作成しました。")

        print(f"{start_year}年から{end_year}年までのデータ出力を開始します...")

        for year in range(start_year, end_year + 1):
            filename = os.path.join(output_dir, f"{year:04d}.txt")
            
            try:
                # 自身のクラスメソッドを呼び出し
                cls.export_year(year, filename)
                
                # 進捗ログ（10年ごと）
                if year % 10 == 0:
                    print(f"進捗: {year}年まで完了")
                    
            except Exception as e:
                print(f"{year}年の出力中にエラーが発生しました: {e}")

        print("-" * 30)
        print(f"すべての処理が完了しました。出力先: {output_dir}")

if __name__ == "__main__":
    # 862年（貞観4年・宣明暦採用）から2200年までを一括出力
    START_YEAR = 862
    END_YEAR = 2200
    
    # 実行
    SenmyoCsvExporter.batch_export(START_YEAR, END_YEAR)